"""M2.2 심화 학습용 실측 스크립트 (제품 코드가 아니다).

mini_redis를 수정하지 않고 불러와 시간과 메모리를 잰다. 저장소 루트에서 실행한다.

    python docs/evidence/m2.2/bench_store.py

숫자는 PC와 Python 버전에 따라 달라진다. 비교할 때는 절댓값보다
키 개수에 따른 변화와 항목 사이의 비율을 본다.
"""

import gc
import multiprocessing
import os
import platform
import random
import statistics
import subprocess
import sys
import threading
import time
import tracemalloc
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from mini_redis.commands import execute  # noqa: E402
from mini_redis.hashmap import HashMap, fnv1a_64  # noqa: E402
from mini_redis.parser import tokenize  # noqa: E402
from mini_redis.store import Store  # noqa: E402

SIZES = (1000, 10000, 100000)
REPEAT = 3
now = time.perf_counter


class ManualClock:
    """만료를 기다리지 않고 재현하기 위한 수동 시계."""

    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def make_key(i):
    return "user:%06d" % i          # 11바이트


def make_value(i):
    return "value-%014d" % i        # 20바이트


def fill(n, clock=time.monotonic, maxmemory=0):
    store = Store(clock=clock, maxmemory=maxmemory)
    for i in range(n):
        store.set(make_key(i), make_value(i))
    return store


def per_op(function, items):
    """items 각각에 function을 호출하고 1회 평균(us)을 돌려준다."""
    start = now()
    for item in items:
        function(item)
    return (now() - start) / len(items) * 1e6


def section(title):
    print("\n## " + title)


def bench_operations():
    section("1. 명령별 1회 평균 시간 (us, %d회 반복의 중앙값)" % REPEAT)
    names = ("SET 새 키", "GET 있는 키", "GET 없는 키", "SET 덮어쓰기", "EXPIRE", "DEL")
    print("%8s | " % "키 개수" + " | ".join(names))
    for n in SIZES:
        rows = []
        for repeat in range(REPEAT):
            keys = [make_key(i) for i in range(n)]
            missing = ["none:%06d" % i for i in range(n)]
            order = keys[:]
            random.Random(repeat).shuffle(order)
            store = Store()
            rows.append((
                per_op(lambda k: store.set(k, "value-00000000000000"), keys),
                per_op(store.get, order),
                per_op(store.get, missing),
                per_op(lambda k: store.set(k, "VALUE-00000000000000"), order),
                per_op(lambda k: store.expire(k, 100000), order),
                per_op(store.delete, order),
            ))
        medians = [statistics.median(column) for column in zip(*rows)]
        print("%8d | " % n + " | ".join("%6.2f" % value for value in medians))


def bench_set_latency():
    section("2. SET 한 번의 지연 분포와 버킷 확장 (%d개 삽입, 1회 실행)" % SIZES[-1])
    n = SIZES[-1]
    keys = [make_key(i) for i in range(n)]
    store = Store()
    samples = [0.0] * n
    resizes = []
    collected = [0.0, 0.0]          # GC 누적 시간, 시작 시각

    def on_gc(phase, info):
        if phase == "start":
            collected[1] = now()
        else:
            collected[0] += now() - collected[1]

    gc.callbacks.append(on_gc)
    for i, key in enumerate(keys):
        before = store._map.capacity()
        gc_before = collected[0]
        start = now()
        store.set(key, "value-00000000000000")
        samples[i] = (now() - start) * 1e6
        if store._map.capacity() != before:
            resizes.append((i + 1, before, store._map.capacity(), samples[i] / 1000,
                            (collected[0] - gc_before) * 1000))
    gc.callbacks.remove(on_gc)
    ordered = sorted(samples)
    print("p50=%.2fus  p99=%.2fus  max=%.2fms" % (
        ordered[n // 2], ordered[n * 99 // 100], ordered[-1] / 1000))
    print("확장이 일어난 SET (삽입 순번, 버킷 전->후, 그 SET의 시간, 그중 GC)")
    for index, before, after, ms, gc_ms in resizes[-6:]:
        print("  %6d번째  %6d -> %6d  %8.2f ms  (GC %7.2f ms)" % (
            index, before, after, ms, gc_ms))
    print("확장한 SET %d개의 시간 합 = 전체 SET 시간의 %.1f%%" % (
        len(resizes), sum(r[3] for r in resizes) * 1000 / sum(samples) * 100))
    print("GC 시간 합 = 전체 SET 시간의 %.1f%%" % (collected[0] * 1e6 / sum(samples) * 100))


def bench_chains():
    section("3. 해시맵 체인 길이 (FNV-1a)")
    for n in SIZES:
        table = HashMap()
        for i in range(n):
            table.put(make_key(i), i)
        lengths = [len(c) for c in table._buckets if c is not None]
        probes = sum(length * (length + 1) / 2 for length in lengths) / n
        print("n=%6d  버킷=%6d  적재율=%.3f  최장 체인=%d  성공 조회의 평균 비교=%.2f회" % (
            n, table.capacity(), table.load_factor(), max(lengths), probes))
    print("모든 키가 한 버킷에 몰리게 한 경우 (hash_fn=0 고정, 버킷 수와 무관)")
    for n in (250, 500, 1000, 2000):
        table = HashMap(hash_fn=lambda key: 0)
        keys = [make_key(i) for i in range(n)]
        for key in keys:
            table.put(key, 1)
        print("n=%5d  GET 평균 %8.2f us" % (n, per_op(table.get, keys)))


def bench_hash_share():
    section("4. 해시 계산 비용 (키 길이별, 2,000개 키, %d회 중앙값)" % REPEAT)
    for length in (11, 100, 1000):
        keys = [("%06d" % i).rjust(length, "k") for i in range(2000)]
        table = HashMap()
        for key in keys:
            table.put(key, 1)
        hashing = statistics.median(per_op(fnv1a_64, keys) for _ in range(REPEAT))
        total = statistics.median(per_op(table.get, keys) for _ in range(REPEAT))
        print("키 %4d바이트  해시 %7.2f us  해시맵 get 전체 %7.2f us  해시 비중 %3.0f%%" % (
            length, hashing, total, hashing / total * 100))


def bench_eviction():
    section("5. 한도에 도달한 뒤의 SET (새 키 1개마다 LRU 1개 제거)")
    for n in SIZES:
        costs = []
        store = fill(n, maxmemory=n * 31)
        for repeat in range(REPEAT):
            keys = ["nxt%d:%06d" % (repeat, i) for i in range(min(n, 10000))]
            costs.append(per_op(lambda k: store.set(k, "value-00000000000000"), keys))
        print("보관 %6d개  SET 평균 %6.2f us  evicted_keys=%d" % (
            n, statistics.median(costs), store.evicted_keys))


def bench_heap():
    section("6. TTL 힙: 한꺼번에 만료 / 오래된(stale) 레코드")
    print("모든 키가 같은 때 만료된 뒤 첫 명령(DBSIZE) 하나의 시간")
    for n in SIZES:
        costs = []
        for _ in range(3):
            clock = ManualClock()
            store = fill(n, clock)
            for i in range(n):
                store.expire(make_key(i), 10)
            clock.now += 11
            start = now()
            left = store.dbsize()
            costs.append((now() - start) * 1000)
        print("  만료 %6d개  %9.2f ms  (남은 키 %d)" % (n, statistics.median(costs), left))
    print("키 1개에 EXPIRE를 반복할 때 힙 크기")
    for m in SIZES:
        clock = ManualClock()
        store = Store(clock=clock)
        store.set("session", "x")
        for _ in range(m):
            clock.now += 0.001
            store.expire("session", 3600)
        heap_before = store._heap.size()
        live = store.dbsize()
        clock.now += 3600 - 0.0005      # 마지막 기한만 남기고 모두 지난 시각
        start = now()
        store.dbsize()
        cleanup = (now() - start) * 1000
        print("  EXPIRE %6d회  키 %d개  used_memory=%d  힙 레코드=%6d"
              "  기한 뒤 정리 %8.2f ms -> 힙 %d" % (
                  m, live, store.used_memory, heap_before, cleanup, store._heap.size()))


def shard_work(bounds):
    """한 샤드의 SET+GET. 작업자 안에서 잰 시간(초)을 돌려준다."""
    low, high = bounds
    keys = [make_key(i) for i in range(low, high)]
    start = now()
    store = Store()
    for key in keys:
        store.set(key, "value-00000000000000")
    for key in keys:
        store.get(key)
    return now() - start


def bench_parallel():
    n = 30000
    section("7. 나누어 처리하기 (키 %d개 SET+GET, 작업자마다 독립 Store, 3회 중앙값)" % n)
    gil = sys._is_gil_enabled() if hasattr(sys, "_is_gil_enabled") else True
    print("GIL 사용: %s" % gil)
    for workers in (1, 2, 4):
        step = n // workers
        parts = [(i * step, (i + 1) * step) for i in range(workers)]
        threaded = []
        process_wall = []
        process_inner = []
        for _ in range(3):
            threads = [threading.Thread(target=shard_work, args=(p,)) for p in parts]
            start = now()
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
            threaded.append(now() - start)
            start = now()
            with multiprocessing.Pool(workers) as pool:
                inner = pool.map(shard_work, parts)
            process_wall.append(now() - start)
            process_inner.append(max(inner))
        print("작업자 %d  스레드 %.2f s | 프로세스 전체 %.2f s (시작·종료 포함), 가장 느린 작업자 %.2f s"
              % (workers, statistics.median(threaded), statistics.median(process_wall),
                 statistics.median(process_inner)))


def bench_io():
    n = 20000
    section("8. 계층별 비용 (SET %d개, 3회 중앙값)" % n)
    lines = ["SET %s %s" % (make_key(i), make_value(i)) for i in range(n)]
    payload = ("\n".join(lines) + "\nquit\n").encode("utf-8")

    def direct():
        store = Store()
        for i in range(n):
            store.set(make_key(i), make_value(i))

    def with_parser():
        store = Store()
        for line in lines:
            execute(store, tokenize(line))

    def repl_process():
        subprocess.run([sys.executable, "-m", "mini_redis"], input=payload, cwd=str(ROOT),
                       stdout=subprocess.DEVNULL, check=True)

    def repl_pipe():
        subprocess.run([sys.executable, "-m", "mini_redis"], input=payload, cwd=str(ROOT),
                       stdout=subprocess.PIPE, check=True)

    def empty_process():
        subprocess.run([sys.executable, "-m", "mini_redis"], input=b"quit\n", cwd=str(ROOT),
                       stdout=subprocess.DEVNULL, check=True)

    for label, function in (
        ("Store.set 직접 호출", direct),
        ("파서+명령 계층+Store", with_parser),
        ("REPL 자식 프로세스, 출력 버림(NUL)", repl_process),
        ("REPL 자식 프로세스, 출력 파이프로 읽기", repl_pipe),
        ("REPL 시작 후 바로 quit (기준선)", empty_process),
    ):
        costs = []
        for _ in range(3):
            start = now()
            function()
            costs.append(now() - start)
        seconds = statistics.median(costs)
        print("%-36s 전체 %6.3f s  명령당 %6.2f us" % (label, seconds, seconds / n * 1e6))


def private_bytes():
    """이 프로세스의 커밋된 전용 메모리(바이트). Windows 이외에서는 None."""
    if os.name != "nt":
        return None
    import ctypes
    from ctypes import wintypes

    class Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
            (name, ctypes.c_size_t) for name in (
                "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
                "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage",
                "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage",
                "PrivateUsage")]

    counters = Counters()
    counters.cb = ctypes.sizeof(counters)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    query = kernel32.K32GetProcessMemoryInfo
    query.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
    if not query(kernel32.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
        raise ctypes.WinError(ctypes.get_last_error())
    return counters.PrivateUsage


def object_sizes(store):
    """구성 요소별 sys.getsizeof 합계. 겉크기만 더하므로 근사값이다.

    힙 튜플의 키는 build()가 EXPIRE용으로 새로 만든 문자열이어서 따로 더한다.
    CLI에서도 명령마다 새 토큰이 생기므로 같은 상황이다.
    """
    size = sys.getsizeof
    totals = [["키·값 문자열 객체", 0], ["Entry", 0], ["LRU 노드", 0],
              ["해시맵 노드+_Pair", 0], ["버킷별 리스트 객체+센티넬", 0],
              ["버킷 배열", size(store._map._buckets)],
              ["TTL 힙 배열+튜플+실수+키", size(store._heap._items)]]
    for chain in store._map._buckets:
        if chain is None:
            continue
        totals[4][1] += size(chain) + size(chain.head) + size(chain.tail)
        for node in chain.iter_nodes():
            entry = node.data.value
            totals[0][1] += size(entry.key) + size(entry.value)
            totals[1][1] += size(entry)
            totals[2][1] += size(entry.lru_node)
            totals[3][1] += size(node) + size(node.data)
    for index in range(store._heap.size()):
        item = store._heap._items[index]
        totals[6][1] += size(item) + size(item[0]) + size(item[1])
    return totals


def build(n, ttl):
    store = fill(n)
    if ttl:
        for i in range(n):
            store.expire(make_key(i), 100000)
    return store


def memory_child(mode, n, ttl):
    """새 프로세스에서 메모리를 잰다. 측정값이 섞이지 않게 mode마다 따로 실행한다."""
    label = "n=%6d TTL=%s" % (n, "있음" if ttl else "없음")
    if mode == "os":
        before = private_bytes()
        store = build(n, ttl)
        if before is None:
            print(label + "  프로세스 메모리: 이 OS에서는 측정하지 않음")
            return
        grown = private_bytes() - before
        print(label + "  used_memory=%9d  프로세스 증가=%10d (키당 %6.1f)" % (
            store.used_memory, grown, grown / n))
        return
    tracemalloc.start()
    base = tracemalloc.get_traced_memory()[0]
    if mode == "stale":
        clock = ManualClock()
        store = Store(clock=clock)
        store.set("session", "x")
        for _ in range(n):
            clock.now += 0.001
            store.expire("session", 3600)
        grown = tracemalloc.get_traced_memory()[0] - base
        print("키 1개에 EXPIRE %6d회  used_memory=%d  힙 레코드=%6d  Python 할당=%9d" % (
            n, store.used_memory, store._heap.size(), grown))
        return
    store = build(n, ttl)
    pending = tracemalloc.get_traced_memory()[0] - base
    gc.collect()
    live = tracemalloc.get_traced_memory()[0] - base
    tracemalloc.stop()
    used = store.used_memory
    print(label + "  used_memory=%9d (키당 %4.1f)  Python 할당: GC 전 %9d, GC 뒤 %9d"
          " (키당 %6.1f = %4.1f배)" % (used, used / n, pending, live, live / n, live / used))
    if n == SIZES[-1] and ttl:
        parts = object_sizes(store)
        total = sum(value for _, value in parts)
        print("구성 요소별 sys.getsizeof 합계 (위 조건, 키 1개당 바이트)")
        for name, value in parts:
            print("  %-26s %7.1f" % (name, value / n))
        print("  %-26s %7.1f" % ("합계", total / n))
        print("  %-26s %7.1f" % ("GC 뒤 할당과의 차이", (live - total) / n))


def bench_memory():
    section("9. 논리적 크기와 실제 메모리 (바이트, 조건마다 새 프로세스)")
    jobs = [("trace", n, ttl) for n in SIZES for ttl in (0, 1)]
    jobs += [("os", n, ttl) for n in SIZES[1:] for ttl in (0, 1)]
    jobs += [("stale", n, 0) for n in SIZES]

    def run(job):
        command = [sys.executable, "-B", __file__, "--memory"] + [str(part) for part in job]
        return subprocess.run(command, stdout=subprocess.PIPE, check=True).stdout.decode("utf-8")

    # 시간을 재지 않으므로 동시에 실행해도 결과가 달라지지 않는다.
    with ThreadPoolExecutor(5) as pool:
        for text in pool.map(run, jobs):
            print(text.replace("\r\n", "\n"), end="")


def main():
    if len(sys.argv) == 5 and sys.argv[1] == "--memory":
        memory_child(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
        return
    print("# bench_store.py")
    print("Python %s (%s, %s) / %s / 논리 CPU %d개" % (
        platform.python_version(), platform.python_implementation(), platform.machine(),
        platform.platform(), os.cpu_count()))
    print("키 11바이트 + 값 20바이트 = 31바이트/엔트리 (따로 적은 경우 제외)")
    for step in (bench_operations, bench_set_latency, bench_chains, bench_hash_share,
                 bench_eviction, bench_heap, bench_parallel, bench_io, bench_memory):
        step()
        sys.stdout.flush()


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
