"""M2.2 심화 학습용 비교 스크립트 (제품 코드가 아니다).

1. 같은 접근 이력을 LRU(제품 Store)와 LFU(이 파일의 LFUStore)에 넣어 제거 대상을 비교한다.
2. 메모리 계산식을 바꾸면 LRU 제거와 OOM 판정이 어떻게 달라지는지 비교한다.
3. 샤드를 고르는 해시 비트에 따라 샤드 안의 버킷 분포가 어떻게 달라지는지 비교한다.

LFUStore와 OverheadStore는 "가상 확장 설계"를 확인하기 위한 예시이며
mini_redis에는 들어 있지 않다. 저장소 루트에서 실행한다.

    python docs/evidence/m2.2/policy_compare.py

입력과 난수 시드가 고정되어 있어 다시 실행해도 같은 결과가 나온다.
"""

import itertools
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from mini_redis.dlinkedlist import DoublyLinkedList  # noqa: E402
from mini_redis.hashmap import HashMap, fnv1a_64  # noqa: E402
from mini_redis.store import Entry, OOMError, Store  # noqa: E402


# --- 가상 확장 1: LFU ---------------------------------------------------------

class BucketList(DoublyLinkedList):
    """빈도 버킷을 오름차순으로 잇는 리스트. 제품 리스트에 없는 연산 하나를 더한다."""

    def insert_after(self, node, data):
        """node 바로 뒤에 새 노드를 O(1)에 넣는다."""
        new_node = type(node)(data)
        self._link_after(node, new_node)
        self._size += 1
        return new_node


class FreqBucket:
    """사용 횟수가 같은 키들. keys의 앞이 최근, 뒤가 오래된 쪽이다."""

    __slots__ = ("freq", "keys")

    def __init__(self, freq):
        self.freq = freq
        self.keys = DoublyLinkedList()


class LFUEntry(Entry):
    """Entry에 '어느 빈도 버킷에 있는가'를 더한다. 빈도는 bucket_node.data.freq이다."""

    __slots__ = ("bucket_node",)


class LFUStore(Store):
    """LRU 리스트 대신 빈도 버킷으로 제거 대상을 고르는 Store.

    DEL과 만료는 부모의 코드가 _remove_entry를 부르므로 그대로 동작한다.
    """

    def __init__(self, clock=lambda: 0.0, maxmemory=0):
        super().__init__(clock, maxmemory)
        self._buckets = BucketList()

    def set(self, key, value):
        now = self._clock()
        self._purge_expired(now)
        entry = self._expire_if_needed(key, now)
        nbytes = self._entry_nbytes(key, value)
        if self._maxmemory > 0 and nbytes > self._maxmemory:
            raise OOMError("Entry exceeds maxmemory")
        # LRU와 달리 자리를 먼저 비운다. 새 키는 빈도가 1이라서 먼저 넣으면
        # 방금 넣은 키가 곧바로 제거 대상이 될 수 있다.
        growth = nbytes - (entry.nbytes if entry is not None else 0)
        self._make_room(growth, entry)
        if entry is None:
            entry = LFUEntry(key, value, nbytes)
            self._place(entry, self._buckets.head, 1)
            self._map.put(key, entry)
        else:
            entry.value = value
            entry.nbytes = nbytes
            entry.expire_at = None
            self._touch(entry)
        self._used_memory += growth

    def get(self, key):
        now = self._clock()
        self._purge_expired(now)
        entry = self._expire_if_needed(key, now)
        if entry is None:
            return None
        self._touch(entry)
        return entry.value

    def _place(self, entry, after, freq):
        """after 다음에 있어야 할 freq 버킷(없으면 생성)의 맨 앞에 넣는다. O(1)."""
        node = after.next
        if node is self._buckets.tail or node.data.freq != freq:
            node = self._buckets.insert_after(after, FreqBucket(freq))
        entry.bucket_node = node
        entry.lru_node = node.data.keys.insert_front(entry.key)

    def _detach(self, entry):
        """현재 버킷에서 빼고, 버킷이 비면 버킷도 없앤다. O(1)."""
        node = entry.bucket_node
        node.data.keys.remove_node(entry.lru_node)
        if len(node.data.keys) == 0:
            self._buckets.remove_node(node)

    def _touch(self, entry):
        """빈도 f 버킷에서 f+1 버킷으로 옮긴다. O(1)."""
        node = entry.bucket_node
        old = entry.lru_node
        self._place(entry, node, node.data.freq + 1)
        node.data.keys.remove_node(old)
        if len(node.data.keys) == 0:
            self._buckets.remove_node(node)

    def _remove_entry(self, entry):
        self._map.remove(entry.key)
        self._detach(entry)
        self._used_memory -= entry.nbytes
        entry.lru_node = entry.bucket_node = None

    def _victim(self, protected):
        """빈도가 가장 낮고, 같으면 가장 오래된 키. protected는 건너뛴다. O(1)."""
        bucket_node = self._buckets.head.next
        key_node = bucket_node.data.keys.tail.prev
        if protected is not None and key_node.data == protected.key:
            key_node = key_node.prev
            if key_node is bucket_node.data.keys.head:
                key_node = bucket_node.next.data.keys.tail.prev
        return self._map.get(key_node.data)

    def _make_room(self, growth, protected):
        while self._maxmemory > 0 and self._used_memory + growth > self._maxmemory:
            self._remove_entry(self._victim(protected))
            self._evicted_keys += 1

    def _evict_until_fit(self):
        """CONFIG SET으로 한도를 낮췄을 때 부모가 호출한다."""
        self._make_room(0, None)

    def frequencies(self):
        """(빈도, [최근 -> 오래된 키]) 목록. 설명용."""
        return [(b.freq, list(b.keys)) for b in self._buckets]


class SlowLFU:
    """검산용 LFU. 전체를 훑어 고르므로 느리지만 규칙이 단순하다."""

    def __init__(self, limit):
        self.limit, self.data, self.tick, self.evicted = limit, {}, 0, 0

    def used(self):
        return sum(len(k.encode()) + len(v[0].encode()) for k, v in self.data.items())

    def _shrink(self, extra, keep=None):
        while self.limit and self.used() + extra > self.limit:
            victim = min((k for k in self.data if k != keep),
                         key=lambda k: (self.data[k][1], self.data[k][2]))
            del self.data[victim]
            self.evicted += 1

    def set(self, key, value):
        self.tick += 1
        size = len(key.encode()) + len(value.encode())
        if self.limit and size > self.limit:
            return "OOM"
        old = self.data.get(key)
        old_size = len(key.encode()) + len(old[0].encode()) if old else 0
        self._shrink(size - old_size, key if old else None)
        self.data[key] = (value, (old[1] if old else 0) + 1, self.tick)

    def get(self, key):
        self.tick += 1
        if key not in self.data:
            return None
        value, freq, _ = self.data[key]
        self.data[key] = (value, freq + 1, self.tick)
        return value


def check_lfu(rounds=30, steps=400):
    """무작위 명령을 LFUStore와 SlowLFU에 똑같이 넣어 결과를 비교한다."""
    compared = 0
    for seed in range(rounds):
        rng = random.Random(seed)
        fast, slow = LFUStore(maxmemory=40), SlowLFU(40)
        for _ in range(steps):
            key = rng.choice("abcdefghijkl")
            action = rng.random()
            if action < 0.45:
                value = "x" * rng.randrange(0, 12)
                fast.set(key, value)
                slow.set(key, value)
            elif action < 0.85:
                assert fast.get(key) == slow.get(key)
            elif action < 0.95:
                assert fast.delete(key) == int(slow.data.pop(key, None) is not None)
            else:
                limit = rng.choice((20, 30, 40))
                fast.set_maxmemory(limit)
                slow.limit = limit
                slow._shrink(0)
            assert sorted(fast.keys()) == sorted(slow.data)
            assert fast.used_memory == slow.used()
            assert fast.evicted_keys == slow.evicted
            assert sum(len(k) for _, k in fast.frequencies()) == fast.dbsize()
            compared += 1
    return compared


def check_lfu_ttl():
    """TTL 코드를 고치지 않아도 LFUStore에서 만료·덮어쓰기·재삽입이 맞는지 확인한다."""
    time_now = [0.0]
    store = LFUStore(clock=lambda: time_now[0])
    for key in "abc":
        store.set(key, "1")
        store.get(key)
    store.expire("a", 10)               # 만료될 키
    store.expire("b", 10)
    store.set("b", "2")                 # 덮어쓰기로 TTL이 지워질 키
    store.expire("c", 10)
    store.delete("c")
    store.set("c", "3")                 # 삭제 후 다시 넣은 키
    time_now[0] = 11.0
    assert (store.get("a"), store.ttl("b"), store.get("b"), store.get("c")) == (None, -1, "2", "3")
    assert store.frequencies() == [(2, ["c"]), (4, ["b"])] and store.used_memory == 4
    assert store.evicted_keys == 0
    return "만료, 덮어쓰기, 삭제 후 재삽입"


def replay(store, history):
    """'SET k v' / 'GET k' 목록을 실행하고 남은 키를 돌려준다."""
    for line in history:
        parts = line.split()
        if parts[0] == "SET":
            store.set(parts[1], parts[2])
        else:
            store.get(parts[1])
    return " ".join(sorted(store.keys()))


def compare_histories():
    print("\n## 1. 같은 접근 이력, 다른 제거 대상 (한도 6바이트 = 2바이트짜리 키 3개)")
    cases = (
        ("이력 1: a를 많이 썼지만 최근에는 b, c를 썼다",
         ["SET a 1", "SET b 1", "SET c 1", "GET a", "GET a", "GET a", "GET b", "GET c"],
         "SET d 1"),
        ("이력 2: a는 예전에만 많이 썼고 이후 새 키만 들어온다",
         ["SET a 1", "GET a", "GET a", "GET a", "GET a", "SET b 1", "SET c 1", "SET d 1",
          "SET e 1"],
         "SET f 1"),
        ("이력 3: 빈도가 모두 같다 (동률)",
         ["SET a 1", "SET b 1", "SET c 1", "GET b", "GET a", "GET c"],
         "SET d 1"),
    )
    for title, history, last in cases:
        lru, lfu = Store(clock=lambda: 0.0, maxmemory=6), LFUStore(maxmemory=6)
        print("\n" + title)
        print("  이력: " + ", ".join(history) + "  ->  " + last)
        replay(lru, history)
        replay(lfu, history)
        print("  마지막 SET 직전 LRU 순서(최근->오래됨): " + " ".join(lru._lru))
        print("  마지막 SET 직전 LFU 버킷: " + ", ".join(
            "빈도 %d=[%s]" % (freq, " ".join(keys)) for freq, keys in lfu.frequencies()))
        for name, store in (("LRU", lru), ("LFU", lfu)):
            before = store.keys()
            replay(store, [last])
            gone = [key for key in before if key not in store.keys()]
            print("  %s 제거: %-3s 남은 키: %s" % (name, " ".join(gone), " ".join(sorted(store.keys()))))


def hit_rate(store, requests):
    """캐시처럼 쓴다. GET이 실패하면 SET으로 채우고 성공 비율을 돌려준다."""
    hits = 0
    for key in requests:
        if store.get(key) is None:
            store.set(key, "x")
        else:
            hits += 1
    return hits / len(requests) * 100


def compare_hit_rates(universe=2000, cached=200, count=20000, seeds=3):
    print("\n## 2. 적중률 비교 (키 %d종, %d개만 보관, 요청 %d회, 시드 %d개 평균)" % (
        universe, cached, count, seeds))
    names = ["k%05d" % i for i in range(universe)]     # 키 6 + 값 1 = 7바이트
    weights = list(itertools.accumulate(1.0 / (i + 1) for i in range(universe)))

    def steady(rng):
        return rng.choices(names, cum_weights=weights, k=count)

    def with_scan(rng):
        requests = steady(rng)
        result = []
        for start in range(0, count, 1000):
            result += requests[start:start + 700]
            result += ["s%05d" % (start + i) for i in range(300)]   # 한 번만 쓰는 키
        return result

    def shifting(rng):
        result = []
        for _ in range(5):                              # 인기 있는 키가 5번 바뀐다
            order = names[:]
            rng.shuffle(order)
            result += rng.choices(order, cum_weights=weights, k=count // 5)
        return result

    for title, maker in (("인기 키가 고정", steady), ("고정 + 한 번만 쓰는 키 30%", with_scan),
                         ("인기 키가 5번 바뀜", shifting)):
        rates = {"LRU": 0.0, "LFU": 0.0}
        for seed in range(seeds):
            requests = maker(random.Random(seed))
            rates["LRU"] += hit_rate(Store(clock=lambda: 0.0, maxmemory=cached * 7), requests)
            rates["LFU"] += hit_rate(LFUStore(maxmemory=cached * 7), requests)
        print("  %-24s LRU %5.1f%%  LFU %5.1f%%" % (
            title, rates["LRU"] / seeds, rates["LFU"] / seeds))


# --- 가상 확장 2: 메모리 모델 ---------------------------------------------------

class OverheadStore(Store):
    """엔트리마다 고정 오버헤드를 더해 계산하는 Store. 공식 계산식이 아니다."""

    def __init__(self, overhead, maxmemory):
        self._overhead = overhead       # 부모의 staticmethod를 아래에서 대신한다
        super().__init__(lambda: 0.0, maxmemory)

    def _entry_nbytes(self, key, value):
        return Store._entry_nbytes(key, value) + self._overhead


def run_official_example(overhead, limit):
    store = OverheadStore(overhead, limit)
    replies = []
    for key, value in (("user:1", "Alice"), ("user:2", "Bob"), ("user:3", "Charlie")):
        try:
            store.set(key, value)
            replies.append("OK")
        except OOMError:
            replies.append("OOM")
    return replies, store


def compare_models(overhead=100):
    print("\n## 3. 공식 예시(user:1~3)에 메모리 모델만 바꾸기 (오버헤드 %d은 설명용 가정값)" % overhead)
    for title, extra, limit in (
        ("공식 모델, 한도 30", 0, 30),
        ("오버헤드 모델, 한도 30", overhead, 30),
        ("오버헤드 모델, 한도 30 + 2x%d" % overhead, overhead, 30 + 2 * overhead),
    ):
        replies, store = run_official_example(extra, limit)
        print("  %-28s SET 결과 %-12s 남은 키 %-14s used_memory:%d evicted_keys:%d" % (
            title, "/".join(replies), ",".join(sorted(store.keys())) or "-",
            store.used_memory, store.evicted_keys))


def compare_shapes(overhead, limit=100000, count=10000):
    print("\n## 4. 같은 한도 %d에서 엔트리 크기에 따라 남는 키 수 (오버헤드 %d바이트/키)" % (
        limit, overhead))
    for title, value_size in (("작은 엔트리 (키 10 + 값 10)", 10), ("큰 엔트리 (키 10 + 값 990)", 990)):
        kept = []
        for extra in (0, overhead):
            store = OverheadStore(extra, limit)
            for i in range(count):
                store.set("key:%06d" % i, "v" * value_size)
            kept.append(store.dbsize())
        print("  %-26s 공식 %5d개 / 오버헤드 포함 %4d개 (%.1f배 차이)" % (
            title, kept[0], kept[1], kept[0] / kept[1]))
        print("  %-26s 공식 모델에서 남은 키의 추정 실제 크기 = %d바이트" % (
            "", kept[0] * (10 + value_size + overhead)))


def compare_fair_limits(overhead, keys=1000, count=5000):
    print("\n## 5. 공정 비교: 같은 요청을 '같은 키 수를 담는 한도'로 맞추기")
    rng = random.Random(7)
    names = ["key:%06d" % i for i in range(4 * keys)]
    weights = list(itertools.accumulate(1.0 / (i + 1) for i in range(len(names))))
    requests = rng.choices(names, cum_weights=weights, k=count)
    payload = 11                                        # 키 10 + 값 1
    for title, extra, limit in (
        ("공식 모델", 0, keys * payload),
        ("오버헤드 모델, 한도 보정 없음", overhead, keys * payload),
        ("오버헤드 모델, 한도 보정", overhead, keys * (payload + overhead)),
    ):
        store = OverheadStore(extra, limit)
        rate = hit_rate(store, requests)
        print("  %-24s 한도 %7d  남은 키 %4d  evicted %4d  적중률 %.1f%%" % (
            title, limit, store.dbsize(), store.evicted_keys, rate))


def compare_shard_bits(count=10000):
    print("\n## 6. 샤드 4개 중 하나에 들어온 키 %d개의 버킷 분포" % count)
    for title, belongs in (
        ("샤딩 없음", lambda h: True),
        ("해시의 아래 2비트로 샤드 선택", lambda h: h & 3 == 0),
        ("해시의 위 2비트로 샤드 선택", lambda h: h >> 62 == 0),
    ):
        table, i = HashMap(), 0
        while table.size() < count:
            key = "user:%06d" % i
            i += 1
            if belongs(fnv1a_64(key)):
                table.put(key, 1)
        lengths = [len(chain) for chain in table._buckets if chain is not None]
        probes = sum(length * (length + 1) / 2 for length in lengths) / count
        print("  %-22s 버킷 %d칸 중 %4d칸 사용  최장 체인 %2d  평균 비교 %.2f회" % (
            title, table.capacity(), len(lengths), max(lengths), probes))


def main():
    overhead = int(sys.argv[1]) if len(sys.argv) > 1 else 500
    print("# policy_compare.py (Python %s)" % sys.version.split()[0])
    print("LFU 검산: 무작위 명령 %d개에서 느린 참조 구현과 일치" % check_lfu())
    print("LFU에서 TTL 확인: %s 통과" % check_lfu_ttl())
    compare_histories()
    compare_hit_rates()
    compare_models()
    compare_shapes(overhead)
    compare_fair_limits(overhead)
    compare_shard_bits()


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
