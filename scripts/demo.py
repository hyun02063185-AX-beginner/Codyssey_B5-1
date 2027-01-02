"""B5-1 Mini Redis 동료평가 자동 시연 프로그램.

실행: python scripts/demo.py          (메뉴 시연, 실제 시간)
      python scripts/demo.py --auto   (입력 없이 전체 점검, 가상 시계)

명령 결과는 mini_redis의 실제 REPL이 만든 출력이다. 내부 구조는 저장소의 상태를
읽기만 하며, 관찰을 위해 Store 명령을 실행하지 않는다.

시연 함수는 앞으로만 진행하면서 출력을 화면 단위로 기록한다. 이전 화면으로 돌아가는
것은 기록한 글자를 다시 보여 주는 일이므로 명령, 저장소, 시계에 영향이 없다.
"""

import argparse
import io
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from mini_redis.cli import repl  # noqa: E402
from mini_redis.hashmap import HashMap, fnv1a_64  # noqa: E402
from mini_redis.store import Store  # noqa: E402

PROMPT = "mini-redis> "
EVIDENCE = ROOT / "docs" / "evidence" / "m2.2"
BENCH = EVIDENCE / "bench-results.txt"
POLICY = EVIDENCE / "policy-results.txt"

REPL_PROCESS = "[실제 REPL · python -m mini_redis 새 프로세스]"
REPL_STORE = "[실제 REPL · 이 화면의 저장소]"
INSIDE = "[내부 관찰 · 읽기 전용]"
EXPERIMENT = "[학습 실험 · 제품의 HashMap만 따로 사용]"
RECORD = "[저장된 기록 · 지금 측정하지 않음]"

# 공개 미션 스토리(기술용어사전 main-M09)의 화면 번호와 제목. 본편 18장면과 사이드 퀘스트 4종이다.
STORY_SITE = "hyun02063185-ax-beginner.github.io/codyssey-mission-tech-glossary/"
SCENES = (
    ("I0", "Redis의 탄생과 자료구조의 선택"),
    ("I1", "Redis와 캐시"),
    ("S01", "키와 값의 저장"),
    ("S02", "입력 한 줄의 처리 과정"),
    ("S03", "키와 버킷 번호"),
    ("S04", "두 가지 충돌과 체이닝"),
    ("S05", "버킷 배열의 확장 조건"),
    ("N1", "삭제 뒤의 버킷 배열"),
    ("N3", "사용 순서와 이중 연결 리스트"),
    ("S06", "조회와 사용 순서"),
    ("S07", "저장 용량과 메모리 한도"),
    ("S08", "한도 초과와 LRU 제거"),
    ("S09", "값의 유효 기간"),
    ("S10", "최소 힙의 트리와 배열"),
    ("S11", "오래된 알림과 실제 만료"),
    ("S12", "삭제 전후의 상태 확인"),
    ("S13", "실행 기록과 나의 실습"),
    ("S14", "세 자료구조의 협력"),
    ("SQ1", "시간 복잡도와 알고리즘 비용"),
    ("SQ2", "해시 함수와 해시맵"),
    ("SQ3", "배열과 연결 리스트"),
    ("SQ4", "트리와 최소 힙"),
)


class BackToMenu(Exception):
    """시연자가 현재 메뉴를 그만두었다."""


class QuitDemo(Exception):
    """시연자가 프로그램을 끝냈거나 입력이 끝났다."""


class VirtualClock:
    """기다리지 않고 직접 앞으로 돌리는 시계."""

    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


# ---------------------------------------------------------------- 화면 폭

def cell_width(text):
    """한글·이모지를 두 칸으로 세어 화면 폭을 구한다."""
    width = 0
    for char in text:
        if unicodedata.combining(char):
            continue
        width += 2 if unicodedata.east_asian_width(char) in ("W", "F") else 1
    return width


def wrap(text, width):
    """화면 폭에 맞게 줄을 나눈다. 이어지는 줄은 원래 들여쓰기나 "- " 뒤에 맞춘다."""
    lines = []
    for source in text.split("\n"):
        body = source.lstrip(" ")
        indent = " " * min(len(source) - len(body), width // 2)
        line = indent
        if body.startswith("- "):
            line, body, indent = indent + "- ", body[2:], indent + "  "
        start = line
        for word in body.split(" "):
            joined = line + ("" if line == start else " ") + word
            if cell_width(joined) <= width:
                line = joined
                continue
            if line != start:
                lines.append(line.rstrip())
                line = start = indent
            for char in word:
                if cell_width(line + char) > width:
                    lines.append(line)
                    line = start = indent
                line += char
        lines.append(line.rstrip())
    return lines


def read_line(prompt):
    """한 줄을 읽어 소문자로 돌려준다. 입력이 끝나면 QuitDemo이다."""
    try:
        return input(prompt).strip().lower()
    except EOFError:
        if sys.stdin.isatty():
            # Windows 콘솔은 Ctrl-C 때 EOF를 먼저 알리고 KeyboardInterrupt가 뒤따른다.
            time.sleep(0.3)
        raise QuitDemo from None


# ------------------------------------------------- 실제 프로그램 실행과 관찰

def run_in_store(store, command):
    """제품의 repl()에 한 줄을 넣고 응답만 돌려준다."""
    output = io.StringIO()
    repl(store, io.StringIO(command + "\n"), output, PROMPT)
    text = output.getvalue()
    ending = PROMPT + "\n"
    if len(text) < len(PROMPT) + len(ending) or not text.endswith(ending):
        raise KeyboardInterrupt  # repl()은 Ctrl-C를 스스로 처리하고 일찍 끝난다.
    return text[len(PROMPT):-len(ending)].rstrip("\n")


def run_in_process(commands):
    """python -m mini_redis를 새로 실행하고 명령별 응답을 돌려준다. 끝은 quit이다."""
    done = subprocess.run(
        [sys.executable, "-m", "mini_redis"], input="\n".join(commands) + "\n",
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8",
        cwd=str(ROOT), timeout=30,
    )
    parts = done.stdout.split(PROMPT)[1:]
    if done.returncode != 0 or len(parts) != len(commands):
        raise RuntimeError("Mini Redis가 정상 종료하지 않았다: " + done.stderr.strip()[-300:])
    return [part.rstrip("\n") for part in parts]


def stored_keys(store):
    """해시맵에 들어 있는 키. 만료 정리나 LRU 이동을 일으키지 않는다."""
    return store._map.keys()


def gone(before, after):
    """앞의 목록에만 있는 키."""
    return [key for key in before if key not in after]


def lru_line(store):
    """LRU 리스트를 최근 사용한 쪽부터 한 줄로 그린다."""
    nodes = ["%s(%dB)" % (key, store._map.get(key).nbytes) for key in store._lru]
    return "최근 | " + (" <-> ".join(nodes) or "비어 있음") + " | 오래됨"


def bucket_lines(hash_map):
    """비어 있지 않은 버킷의 체인과 빈 버킷 번호를 그린다."""
    lines, empty = [], []
    for index, chain in enumerate(hash_map._buckets):
        if chain is None:
            empty.append(str(index))
        else:
            lines.append("버킷 %2d: %s" % (index, " <-> ".join(pair.key for pair in chain)))
    lines.append("빈 버킷: " + (" ".join(empty) or "없음"))
    return lines


def heap_rows(store):
    """힙 배열의 레코드를 (위치, 키, 남은 초, 상태)로 돌려준다."""
    now = store._clock()
    rows = []
    for index in range(store._heap.size()):
        expire_at, key = store._heap._items[index]
        entry = store._map.get(key)
        left = expire_at - now
        valid = entry is not None and entry.expire_at == expire_at
        rows.append(("%d%s" % (index, " (루트)" if index == 0 else ""), key,
                     ("%.1f초 남음" if left > 0 else "%.1f초 지남") % abs(left),
                     "현재 레코드" if valid else "오래된 레코드"))
    return rows


def record_lines(path, heading, *words):
    """기록 파일에서 heading으로 시작하는 묶음 중 words가 들어 있는 줄을 읽는다."""
    lines = path.read_text(encoding="utf-8").splitlines()
    for start, line in enumerate(lines):
        if line.startswith(heading):
            block = [line]
            for item in lines[start + 1:]:
                if not item.strip():
                    break
                if not words or any(word in item for word in words):
                    block.append(item)
            if len(block) > 1:
                return block
    raise RuntimeError("%s에서 '%s' 기록을 찾지 못했다" % (path.name, heading))


# ---------------------------------------------------------------- 시연

class Demo:
    """메뉴, 화면 기록과 탐색, 다섯 가지 시연."""

    def __init__(self, auto=False):
        self.auto = auto
        self.ansi = sys.stdout.isatty() and os.environ.get("TERM") != "dumb"
        self.color = self.ansi and "NO_COLOR" not in os.environ
        if self.ansi and os.name == "nt":
            os.system("")  # 이전 Windows 콘솔에서 색과 화면 지우기를 켠다.
        # (이름, 시연 함수, 전체 화면 수, 스토리 장면, 장면 설명). 화면 수는 시연 함수의
        # 화면 경계 개수와 같아야 하며 test_screen_numbers가 확인한다.
        self.menus = (
            ("기본 데이터 저장·조회·삭제 및 오류 처리", self.basic, 8, ("S01", "S02", "S12", "I0", "I1"), ""),
            ("해시맵·충돌·버킷 확장", self.hashing, 10, ("S03", "S04", "S05", "SQ2"), ""),
            ("메모리 제한과 LRU", self.lru, 11, ("N3", "S06", "S07", "S08", "SQ3"), ""),
            ("TTL과 최소 힙", self.ttl, 10, ("S09", "S10", "S11", "SQ4"), ""),
            ("심화 학습 — LFU·성능 병목·메모리 오버헤드", self.advanced, 11,
             ("S07", "S08", "S14", "SQ1", "SQ3"),
             "심화 주제를 직접 다루는 장면은 없다. 아래는 설명의 출발점이 되는 장면이다."),
        )
        self.begin("", 0)
        self.page = None  # 화면을 만들고 있지 않다.

    # ---- 출력

    @property
    def width(self):
        """설명과 표에 쓸 화면 폭."""
        return max(30, min(shutil.get_terminal_size((80, 24)).columns - 1, 88))

    def paint(self, code, text):
        return "\033[%sm%s\033[0m" % (code, text) if self.color else text

    def put(self, text=""):
        """화면을 만드는 중이면 기록하고, 아니면 바로 출력한다."""
        if self.page is None:
            print(text)
        else:
            self.page.append(text)

    def say(self, *paragraphs):
        for text in paragraphs:
            self.put("\n".join(wrap(text, self.width)))

    def label(self, text, code="36"):
        self.put()
        for line in wrap(text, self.width):
            self.put(self.paint(code, line))

    def rule(self):
        return "=" * min(self.width, 72)

    def title(self, text):
        self.put("\n" + self.rule())
        for line in wrap(text, self.width):
            self.put(self.paint("1", line))
        self.put(self.rule())

    def step(self, text):
        """이 화면부터 쓸 소제목을 정한다."""
        self.heading = text

    def table(self, header, rows):
        """폭에 맞으면 표로, 좁으면 '제목: 값' 묶음으로 출력한다."""
        rows = [[str(cell) for cell in row] for row in rows]
        widths = [max(cell_width(row[i]) for row in [header] + rows)
                  for i in range(len(header))]
        if sum(widths) + 3 * (len(widths) - 1) > self.width:
            for row in rows:
                self.say("- " + " / ".join("%s: %s" % pair for pair in zip(header, row)))
            return
        for number, row in enumerate([header] + rows):
            cells = [cell + " " * (size - cell_width(cell)) for cell, size in zip(row, widths)]
            self.put(" | ".join(cells).rstrip())
            if number == 0:
                self.put("-+-".join("-" * size for size in widths))

    def summary(self, *lines):
        """마지막 화면. 앞 화면을 끝내고 새 화면에 정리한다."""
        self.pause()
        self.step("정리")
        self.label("[핵심 결과]", "33")
        self.say(*("- " + line for line in lines))

    # ---- 화면 기록과 탐색

    def begin(self, name, total):
        """새 화면 묶음(메뉴 하나)을 시작한다."""
        self.name, self.total, self.heading = name, total, ""
        self.pages = []  # 이미 보여 준 화면의 글자. 탐색은 여기서만 읽는다.
        self.page = []  # 만들고 있는 화면의 줄. None이면 put()이 바로 출력한다.

    def clear(self):
        """콘솔이면 화면을 비운다. 자동 점검과 파이프 출력은 이어서 쓴다."""
        if self.ansi and not self.auto:
            print("\033[2J\033[H", end="")
        else:
            print()

    def show(self, position):
        self.clear()
        print(self.pages[position], flush=True)

    def finish_page(self):
        """만들던 화면에 위치와 소제목을 붙여 기록한다."""
        body, self.page = self.page, []
        if body and not body[0]:
            del body[0]  # 소제목 바로 아래의 빈 줄
        where = "화면 %d / %d · " % (len(self.pages) + 1, self.total) if self.total > 1 else ""
        for line in wrap(where + self.name, self.width):
            self.put(self.paint("1", line))
        self.put(self.rule())
        if self.heading:
            for line in wrap(self.heading, self.width):
                self.put(self.paint("1", line))
        self.pages.append("\n".join(self.page + body))
        self.page = None

    def guide(self, position, enter):
        """화면 아래에 항상 보이는 위치와 조작 안내."""
        parts = []
        if self.total > 1:
            past = " (지난 화면)" if position < len(self.pages) - 1 else ""
            parts.append("화면 %d/%d%s" % (position + 1, self.total, past))
        parts.append("[Enter] " + enter)
        if position > 0:
            parts.append("[B] 이전")
        return "   ".join(parts + ["[M] 메뉴", "[Q] 종료"]) + " :"

    def pause(self, enter="다음", *choices):
        """만든 화면을 보여 주고, 시연을 계속할 때 입력("" 또는 choices)을 돌려준다.

        b와 Enter로 지난 화면을 오가는 동안에는 이 함수 안에 머물며 기록만 다시
        출력한다. 가장 최근 화면에서 Enter를 눌러야 다음 명령이 실행된다.
        """
        self.finish_page()
        latest = position = len(self.pages) - 1
        self.show(position)
        while not self.auto:
            print()
            lines = wrap(self.guide(position, enter if position == latest else "다음"),
                         self.width)
            print("".join(line + "\n" for line in lines[:-1]), end="")
            answer = read_line(lines[-1] + " ")
            # 한글 입력 상태에서 같은 자판을 누른 경우도 받는다.
            if answer in ("m", "ㅡ"):
                raise BackToMenu
            if answer in ("q", "ㅂ"):
                raise QuitDemo
            if answer in ("b", "ㅠ"):
                if position == 0:
                    self.say("첫 화면이다. 이전 화면이 없다.")
                else:
                    position -= 1
                    self.show(position)
            elif position < latest and answer == "":
                position += 1
                self.show(position)
            elif position == latest and (answer == "" or answer in choices):
                self.page = []
                return answer
            else:
                self.say("Enter, b, m, q 중에서 입력한다." if position < latest or not choices
                         else "안내에 있는 키를 입력한다.")
        self.page = []
        return ""

    # ---- 명령 실행

    def preview(self, commands):
        self.label("[실행할 명령]", "1")
        for command in commands:
            self.put("  " + command)
        self.pause("명령 실행")

    def show_replies(self, label, commands, replies, split=0):
        """명령과 응답을 보여 준다. split이 있으면 그 개수 뒤에서 화면을 나눈다."""
        self.label(label, "32")
        for number, (command, reply) in enumerate(zip(commands, replies)):
            if split and number == split:
                self.pause()
                self.label(label + " 이어서", "32")
            self.put(self.paint("1", PROMPT + command))
            if reply:
                self.put(reply)

    def process(self, *commands, split=0):
        """명령을 보여 준 뒤 새 Mini Redis 프로세스에서 실행한다."""
        self.preview(commands)
        replies = run_in_process(commands)
        self.show_replies(REPL_PROCESS, commands, replies, split)
        return replies

    def commands(self, store, *commands, split=0):
        """명령을 보여 준 뒤 관찰 중인 저장소의 REPL에서 실행한다."""
        self.preview(commands)
        replies = [run_in_store(store, command) for command in commands]
        self.show_replies(REPL_STORE, commands, replies, split)
        return replies

    def show_lru(self, store):
        self.say(lru_line(store), "used_memory %dB / maxmemory %s / evicted_keys %d" % (
            store.used_memory, "%dB" % store.maxmemory if store.maxmemory else "0 (무제한)",
            store.evicted_keys))

    def show_heap(self, rows):
        if rows:
            self.table(("힙 위치", "키", "기한", "상태"), rows)
        else:
            self.say("힙이 비어 있다.")

    def show_record(self, path, heading, *words):
        self.label("%s %s" % (RECORD, path.relative_to(ROOT).as_posix()), "35")
        self.say(*record_lines(path, heading, *words))

    # ---- 메뉴 1

    def basic(self):
        self.say("목적: 키로 값을 저장하고 찾는 기본 동작과, 잘못된 입력에도 프로그램이 "
                 "멈추지 않는 것을 확인한다.")
        self.step("저장·조회·삭제")
        replies = self.process(
            "DBSIZE", 'SET item "hello world"', "GET item", "EXISTS item",
            "SET 이름 김철수", "GET 이름", "KEYS", "DBSIZE", "DEL item", "GET item",
            "DBSIZE", "quit", split=7)
        self.label("[상태 변화] 저장 전후와 삭제 뒤 비교")
        self.table(("시점", "DBSIZE", "GET item"), (
            ("시작", replies[0], "-"),
            ("키 2개 저장 뒤", replies[7], replies[2]),
            ("item 삭제 뒤", replies[10], replies[9])))
        self.pause()

        self.step("잘못된 입력")
        commands = ("HELLO", "GET", "CONFIG SET maxmemory abc", 'SET broken "oops',
                    "SET ok yes", "GET ok", "quit")
        replies = self.process(*commands)
        errors = [reply for reply in replies if reply.startswith("(error)")]
        self.label("[상태 변화] 위 응답에서 비교")
        self.say("오류 응답 %d개 뒤에도 같은 프로세스에서 GET ok가 %s를 돌려주었다."
                 % (len(errors), replies[5]))
        self.pause()

        self.step("종료한 뒤 다시 실행")
        replies = self.process("GET ok", "DBSIZE", "quit")
        self.summary(
            "SET으로 저장한 값을 GET으로 찾고, DEL 뒤에는 (nil)이 나온다.",
            "명령 이름, 인자 개수, 정수, 따옴표 오류를 구분해 알리고 다음 명령을 받는다.",
            "새 프로세스의 GET ok는 %s이다. 데이터는 실행 중인 메모리에만 있다." % replies[0])

    # ---- 메뉴 2

    def hashing(self):
        self.say("목적: 키 전체를 차례로 뒤지지 않고 저장 위치를 계산하는 방법과, 위치가 "
                 "겹치거나 자리가 부족할 때의 처리를 확인한다.")
        store = Store()
        self.step("같은 키는 같은 위치로 계산된다")
        self.commands(store, "SET user:1 Alice", "GET user:1")
        hashed = []

        def spy(key):
            hashed.append(fnv1a_64(key))
            return hashed[-1]

        lab = HashMap(hash_fn=spy)
        lab.put("user:1", "Alice")
        lab.get("user:1")
        self.label(EXPERIMENT)
        self.say("저장(put)과 조회(get)를 한 번씩 하면서 해시 함수가 돌려준 값을 기록했다.")
        mask = lab.capacity() - 1
        self.table(("동작", "FNV-1a 해시값", "해시값 & %d" % mask), (
            ("저장 put", "0x%016x" % hashed[0], "버킷 %d" % (hashed[0] & mask)),
            ("조회 get", "0x%016x" % hashed[1], "버킷 %d" % (hashed[1] & mask))))
        self.label(INSIDE)
        self.say(*bucket_lines(store._map))
        self.pause()

        self.step("다른 키가 같은 버킷에 모이면 — 충돌과 체이닝")
        self.commands(store, "SET user:3 Charlie", "SET 이름 김철수", "GET user:3", "GET 이름")
        self.label(INSIDE)
        self.table(("키", "버킷"), [(key, store._map._bucket_index(key))
                                  for key in stored_keys(store)])
        self.pause()
        self.label(INSIDE)
        self.say(*bucket_lines(store._map))
        self.say("같은 버킷의 키는 <->로 이어진 체인에 따로 남는다. 찾을 때는 체인에서 키 문자열을 "
                 "비교하므로 두 값이 섞이지 않는다.")
        self.pause()

        self.step("버킷이 늘어나는 순간")
        self.commands(store, "SET user:2 Bob", "SET user:4 Dan", "SET user:5 Eve")
        self.label(INSIDE + " 7번째 키를 넣기 전")
        before = [(key, store._map._bucket_index(key)) for key in stored_keys(store)]
        old = (store._map.size(), store._map.capacity(), store._map.load_factor())
        self.say("키 %d개 / 버킷 %d개 = 적재율 %.4g" % old, *bucket_lines(store._map))
        self.commands(store, "SET user:6 Fay")
        self.label(INSIDE + " 7번째 키를 넣은 뒤")
        new = (store._map.size(), store._map.capacity(), store._map.load_factor())
        self.say("키 %d개 / 버킷 %d개 = 적재율 %.4g" % new, *bucket_lines(store._map))
        self.pause()
        self.label("[상태 변화] 확장 전후의 버킷 번호")
        self.table(("키", "버킷 %d개일 때" % old[1], "버킷 %d개일 때" % new[1]),
                   [(key, index, store._map._bucket_index(key)) for key, index in before])
        self.summary(
            "같은 키는 항상 같은 해시값이 되므로 저장한 버킷에서 바로 찾는다.",
            "충돌한 키는 덮어쓰지 않고 같은 버킷의 체인에 이어서 보관한다.",
            "적재율이 0.75를 넘으면 버킷을 %d개에서 %d개로 늘리고 모든 키의 위치를 다시 "
            "계산한다. 체인이 길어지는 것을 막기 위해서이다." % (old[1], new[1]))

    # ---- 메뉴 3

    def lru_case(self, with_get):
        """GET user:1 유무만 다른 두 저장소 중 하나를 시연하고 비교 행을 돌려준다."""
        store = Store()
        setup = ["CONFIG SET maxmemory 30", "SET user:1 Alice", "SET user:2 Bob"]
        self.commands(store, *(setup + (["GET user:1"] if with_get else [])))
        self.label(INSIDE + " 세 번째 키를 넣기 전")
        self.show_lru(store)
        before, before_bytes = stored_keys(store), store.used_memory
        self.commands(store, "SET user:3 Charlie", "INFO memory")
        self.label(INSIDE + " 세 번째 키를 넣은 뒤")
        self.show_lru(store)
        removed = gone(before, stored_keys(store))
        added = store._map.get("user:3").nbytes
        self.say("%d + %d = %dB로 한도 %dB를 넘었다. 제거된 키(가장 오래 쓰지 않음): %s" % (
            before_bytes, added, before_bytes + added, store.maxmemory, ", ".join(removed)))
        return store, ("함" if with_get else "안 함", ", ".join(removed),
                       ", ".join(stored_keys(store)), "%dB" % store.used_memory,
                       store.evicted_keys)

    def lru(self):
        self.say("목적: 메모리 한도를 넘었을 때 어떤 키가 제거되는지, 조회 한 번이 그 결과를 "
                 "어떻게 바꾸는지 비교한다.",
                 "크기는 키와 값의 UTF-8 바이트 합이다. 관찰에는 GET을 쓰지 않으므로 순서가 "
                 "바뀌지 않는다.")
        self.step("A — user:1을 조회하지 않은 경우 (새 저장소)")
        _, row_a = self.lru_case(False)
        self.pause()
        self.step("B — user:1을 조회한 경우 (새 저장소)")
        store, row_b = self.lru_case(True)
        self.pause()
        self.step("A와 B 비교")
        self.table(("GET user:1", "제거된 키", "남은 키", "사용량", "evicted_keys"),
                   (row_a, row_b))
        self.say("달라진 것은 GET 한 번이다. 조회한 키는 리스트의 맨 앞(최근)으로 옮겨져 제거 "
                 "대상에서 멀어진다.")
        self.pause()

        self.step("한도 축소와 OOM (B의 저장소에서 계속)")
        before = stored_keys(store)
        self.commands(store, "CONFIG SET maxmemory 13", "INFO memory")
        self.label(INSIDE)
        self.show_lru(store)
        self.say("한도를 낮추자 바로 제거된 키: %s. 즉시 제거는 공식 요구가 아닌 설계 선택"
                 "(D-11)이다." % ", ".join(gone(before, stored_keys(store))))
        replies = self.commands(store, "SET user:3 12345678", "GET user:3", "INFO memory")
        size = len("user:3".encode("utf-8")) + len("12345678".encode("utf-8"))
        self.label(INSIDE)
        self.show_lru(store)
        self.say("새 엔트리 하나가 %dB로 한도 %dB보다 크다. 다른 키를 지워도 넣을 수 없으므로 "
                 "거부하고 기존 값 %s를 지킨다." % (size, store.maxmemory, replies[1]))
        self.summary(
            "한도를 넘으면 가장 오래 사용하지 않은 키부터 제거한다(LRU).",
            "GET 유무에 따라 제거 대상이 %s / %s로, 사용량이 %s / %s로 달라졌다."
            % (row_a[1], row_b[1], row_a[3], row_b[3]),
            "해시맵으로 찾은 Entry가 LRU 노드를 가리키므로, 리스트를 뒤지지 않고 노드를 옮긴다.",
            "엔트리 하나가 한도보다 크면 제거가 아니라 OOM 오류이다.")

    # ---- 메뉴 4

    def wait_until(self, clock, sleep, deadline):
        """기한이 지날 때까지 기다린다. 남은 시간은 기록하지 않고 바로 출력한다."""
        if clock() >= deadline:
            self.say("설명하는 동안 기한이 이미 지났다.")
        while clock() < deadline:
            remaining = deadline - clock()
            print("  기한까지 %.1f초" % remaining, flush=True)
            sleep(min(remaining + 0.01, 1.0))

    def ttl(self):
        self.say("목적: 만료 시간이 지난 값이 사라지는 과정과, 최소 힙이 가장 이른 기한을 "
                 "먼저 찾는 방법을 확인한다.")
        self.step("시계 선택")
        self.say("", "만료를 기다릴 시계를 고른다.",
                 "- Enter: 실제 시간. 약 3초를 기다린다.",
                 "- V: 가상 시계. 기다리지 않고 시각만 앞으로 돌린다.")
        answer = self.pause("실제 시간   [V] 가상 시계", "v", "ㅍ")
        virtual = self.auto or answer != ""
        if virtual:
            clock = VirtualClock()
            sleep = clock.sleep
            self.label("[가상 시계] 실제로 기다리지 않고 시각만 앞으로 돌린다. "
                       "실제 시간 측정이 아니다.", "31")
        else:
            clock, sleep = time.monotonic, time.sleep
            self.label("[실제 시간] 컴퓨터의 시계로 만료를 기다린다.", "31")
        store = Store(clock=clock)

        self.step("만료 시간 설정과 오래된 레코드")
        first = ("SET temp x", "EXPIRE temp 3", "SET keep old", "EXPIRE keep 2")
        second = ("SET keep new", "TTL keep", "TTL temp")
        self.preview(first + second)
        # 화면을 읽는 동안에도 실제 시간은 흐른다. 결과가 달라지지 않도록 모두 이어서
        # 실행하고, 그때 관찰한 값을 두 화면에 나누어 보여 준다.
        first_replies = [run_in_store(store, command) for command in first]
        first_heap = heap_rows(store)
        second_replies = [run_in_store(store, command) for command in second]
        second_heap = heap_rows(store)
        self.show_replies(REPL_STORE, first, first_replies)
        self.label(INSIDE + " EXPIRE 두 번 뒤")
        self.show_heap(first_heap)
        self.say("", "나중에 넣은 keep의 기한이 더 이르므로 루트로 올라갔다.")
        self.pause()
        self.show_replies(REPL_STORE, second, second_replies)
        self.label(INSIDE + " SET keep new 뒤")
        self.show_heap(second_heap)
        self.say("TTL temp는 남은 시간을 초 단위로 내린 값이다.",
                 "SET으로 덮어쓰면 keep의 만료 시간은 없어진다(TTL -1). 힙의 중간에서 찾아 지우지 "
                 "않고 오래된 레코드로 남겨 둔다.")
        self.pause("만료 기다리기")

        self.step("기한이 지난 뒤")
        self.wait_until(clock, sleep, store._map.get("temp").expire_at)
        self.label(INSIDE + " 기한은 지났고 아직 명령은 없음")
        before = stored_keys(store)
        self.say("해시맵의 키: " + ", ".join(before))
        self.show_heap(heap_rows(store))
        self.say("", "저절로 지워지지 않는다. 다음 명령이 실행될 때 정리한다.")
        self.commands(store, "GET temp", "TTL temp", "GET keep", "INFO memory")
        self.label(INSIDE + " 명령을 실행한 뒤")
        expired = ", ".join(gone(before, stored_keys(store)))
        self.say("해시맵의 키: " + ", ".join(stored_keys(store)))
        self.show_heap(heap_rows(store))
        self.say("", "루트부터 꺼내어 Entry의 만료 시각과 같으면 키를 지우고, 다르면 오래된 "
                 "레코드로 보고 버린다. 사라진 키: %s" % expired)
        self.pause()

        self.step("만료 삭제와 LRU 제거의 차이 (새 저장소)")
        other = Store(clock=clock)
        self.commands(other, "CONFIG SET maxmemory 4", "SET a 1", "SET b 1")
        before = stored_keys(other)
        self.commands(other, "SET c 1", "INFO memory")
        self.label("[비교] 앞의 만료와 방금의 LRU 제거")
        self.table(("구분", "사라진 이유", "사라진 키", "evicted_keys"), (
            ("만료 삭제", "기한이 지남", expired, store.evicted_keys),
            ("LRU 제거", "한도를 넘음", ", ".join(gone(before, stored_keys(other))),
             other.evicted_keys)))
        self.summary(
            "힙의 루트가 가장 이른 기한이므로, 루트가 기한 전이면 나머지는 볼 필요가 없다.",
            "덮어쓴 값은 이전 기한이 지나도 남는다.",
            "만료 삭제는 evicted_keys에 세지 않는다. 메모리 한도로 제거한 키만 센다.",
            "이번 시연에 사용한 시계: %s." % ("가상 시계" if virtual else "실제 시간"))

    # ---- 메뉴 5

    def advanced(self):
        self.say("목적: 구현한 LRU와 공식 메모리 계산을 바꾼다면 무엇이 달라지는지 설명한다.",
                 "LFU, 샤딩, 다른 메모리 모델은 이 제품에 구현하지 않았다. 직접 실행한 결과와 "
                 "2026-12-25에 저장한 기록을 구분해서 본다.")
        self.step("LRU와 LFU — 많이 쓴 키가 지워질 수 있다")
        store = Store()
        self.commands(store, "CONFIG SET maxmemory 6", "SET a 1", "SET b 1", "SET c 1",
                      "GET a", "GET a", "GET a", "GET b", "GET c", split=4)
        self.label(INSIDE + " 한도에 도달한 상태")
        self.show_lru(store)
        before = stored_keys(store)
        self.commands(store, "SET d 1")
        self.label(INSIDE)
        self.show_lru(store)
        self.say("가장 많이 조회한 a의 순서가 가장 오래되어, 이번에 제거된 키는 %s이다."
                 % ", ".join(gone(before, stored_keys(store))))
        self.pause()
        self.show_record(POLICY, "이력 1:")
        self.say("", "LRU는 마지막에 쓴 순서를, LFU는 쓴 횟수를 본다. LFU로 바꾸려면 같은 횟수의 "
                 "키를 묶는 빈도 버킷이 필요하다.")
        self.pause()

        self.step("키가 10만 개일 때의 병목")
        self.say("시연 중에는 다시 측정하지 않는다. 시간은 컴퓨터와 실행마다 달라진다.")
        self.show_record(BENCH, "## 1.")
        self.show_record(BENCH, "## 2.", "p50", "98305번째")
        self.pause()
        self.show_record(BENCH, "## 6.", "만료 ")
        self.show_record(BENCH, "## 7.")
        self.say("", "평균 GET 시간은 키 수에 비해 조금만 늘었다. 느려지는 순간은 버킷을 확장한 SET "
                 "하나, 한꺼번에 만료된 키를 정리하는 명령 하나이다. 이 측정에서 스레드는 "
                 "GIL 때문에 빨라지지 않았고, 프로세스로 나눈 경우에는 빨라졌다.")
        self.pause()

        self.step("used_memory에 보이지 않는 메모리")
        store = Store()
        self.commands(store, "SET session x", "INFO memory", "EXPIRE session 3600",
                      "EXPIRE session 3500", "EXPIRE session 3400", "INFO memory")
        self.pause()
        self.label(INSIDE)
        self.show_heap(heap_rows(store))
        self.say("힙 레코드가 %d개로 늘었지만 used_memory는 %dB 그대로이다."
                 % (store._heap.size(), store.used_memory))
        self.show_record(BENCH, "## 9.", "n=100000 TTL=없음  used_memory=  3100000 (키당")
        self.summary(
            "LRU와 LFU는 기준이 달라 같은 사용 이력에서도 다른 키를 제거한다.",
            "평균이 빨라도 확장과 대량 만료처럼 한 명령에 일이 몰리는 순간이 병목이 된다.",
            "공식 used_memory는 키와 값의 바이트만 센다. Python 객체와 노드의 실제 메모리는 "
            "더 크다.",
            "자세한 설명은 docs/advanced-topics.md에 있다.")

    # ---- 진행

    def intro(self):
        self.begin("B5-1 Mini Redis 동료평가 시연", 1)
        self.say("Mini Redis는 값을 메모리에 저장하고 키로 빠르게 찾아오는 명령줄 프로그램이다. "
                 "해시맵, 이중 연결 리스트, 최소 힙을 직접 구현하고 하나의 저장소로 연결했다.")
        self.label("[환경]")
        self.say("%s %s / Python %s / 표준 라이브러리만 사용" % (
            platform.system(), platform.release(), platform.python_version()))
        self.label("[프로그램 구조]")
        self.say("명령 입력 -> cli.py -> parser.py -> commands.py -> store.py -> resp.py -> 출력")
        self.table(("store.py가 쓰는 구조", "맡은 일"), (
            ("해시맵 hashmap.py", "키로 값을 찾는다"),
            ("이중 연결 리스트 dlinkedlist.py", "사용한 순서를 기억한다"),
            ("최소 힙 minheap.py", "가장 이른 만료 시각을 찾는다")))
        self.label("[화면 표시]")
        self.say("[실제 REPL] 제품이 명령을 처리한 출력",
                 "[내부 관찰] 같은 저장소의 구조를 읽기만 한 그림",
                 "[학습 실험] 제품의 자료구조만 따로 실행한 결과",
                 "[저장된 기록] 전에 측정해 둔 결과")
        self.pause("메뉴로")
        self.page = None

    def story(self, scenes, note):
        self.label("[관련 미션 스토리 장면]", "33")
        if note:
            self.say(note)
        # 화면에서 바로 확인한 장면 다음에, 배경(I)과 더 깊은 학습(SQ)을 안내한다.
        more = [item for item in SCENES if item[0] in scenes and item[0][:2] in ("I0", "I1", "SQ")]
        for number, name in SCENES:
            if number in scenes and (number, name) not in more:
                self.say("%s. %s" % (number, name))
        if more:
            self.say("더 알아보기: " + ", ".join("%s %s" % item for item in more))
        self.say("보는 곳: 기술용어사전 → B5-1 미션 스토리", STORY_SITE)

    def run_menu(self, index):
        """메뉴 하나를 실행한다. 정상적으로 끝나면 True이다."""
        name, action, total, scenes, note = self.menus[index]
        self.begin("%d. %s" % (index + 1, name), total)
        try:
            action()
            self.story(scenes, note)
            self.pause("메뉴로")
            self.page = None
            self.clear()
            return True
        except BackToMenu:
            self.page = None
            self.clear()
            self.say("메뉴로 돌아간다.")
        except KeyboardInterrupt:
            self.page = None
            self.clear()
            self.say("중단했다. 메뉴로 돌아간다.")
        except QuitDemo:
            raise
        except Exception as error:  # 한 시연의 실패로 전체 시연을 끝내지 않는다.
            self.page = None
            self.clear()
            self.label("[시연 오류] %s: %s" % (type(error).__name__, error), "31")
            self.say("이 시연의 결과는 사용하지 않는다. 메뉴로 돌아간다.")
        return False

    def choose(self):
        """메뉴를 보여 주고 고른 번호를 돌려준다."""
        self.title("시연 메뉴")
        for number, menu in enumerate(self.menus, 1):
            self.say("%d. %s" % (number, menu[0]))
        self.say("%d. 종료" % (len(self.menus) + 1),
                 "", "시연 중에는 Enter로 다음 화면, B로 이전 화면을 본다. 이전 화면은 기록을 다시 "
                 "보여 줄 뿐 명령을 다시 실행하지 않는다.",
                 "M이나 Ctrl-C는 메뉴로, Q는 종료이다.")
        return read_line("번호를 선택한다: ")

    def run(self):
        """시연 전체를 진행하고 종료 코드를 돌려준다."""
        if self.auto:
            self.intro()
            results = [self.run_menu(index) for index in range(len(self.menus))]
            self.title("자동 점검: %d개 중 %d개 메뉴 완료 (가상 시계)"
                       % (len(results), results.count(True)))
            return 0 if all(results) else 1
        try:
            try:
                self.intro()
            except BackToMenu:
                self.page = None
            self.clear()
            while True:
                choice = self.choose()
                if choice in ("6", "q", "ㅂ"):
                    break
                if choice in ("1", "2", "3", "4", "5"):
                    self.run_menu(int(choice) - 1)
                else:
                    self.say("1부터 6까지의 번호를 입력한다.")
        except (QuitDemo, KeyboardInterrupt):
            self.page = None
            print()
        self.say("시연을 종료한다. 저장한 데이터는 메모리에만 있었으므로 남는 파일이 없다.")
        return 0


def main(argv=None):
    """콘솔을 UTF-8로 맞추고 시연을 시작한다."""
    parser = argparse.ArgumentParser(description="B5-1 Mini Redis 동료평가 시연")
    parser.add_argument("--auto", action="store_true",
                        help="입력 없이 모든 메뉴를 가상 시계로 점검한다")
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    return Demo(auto=parser.parse_args(argv).auto).run()


if __name__ == "__main__":
    raise SystemExit(main())
