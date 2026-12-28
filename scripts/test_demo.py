"""시연 프로그램 테스트. 실행: python -m unittest discover -s scripts -v

제품 테스트(tests/, 121개)와 따로 실행한다.
"""

import ast
import contextlib
import io
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import unittest
from unittest.mock import patch

import demo
from mini_redis.store import Store

SCRIPT = Path(demo.__file__).resolve()
SIZE = os.terminal_size


class Console(io.StringIO):
    """화면 지우기를 지원하는 콘솔인 척하는 출력."""

    def isatty(self):
        return True


def play(*answers, columns=80, auto=False, screen=None):
    """미리 정한 입력으로 시연하고 (종료 코드, 화면)을 돌려준다. 입력이 끝나면 EOF이다."""
    return perform(iter(answers), columns, auto, screen or io.StringIO())


def perform(script, columns, auto, screen):
    """script에서 입력을 하나씩 꺼내어 시연한다."""
    def answer(prompt=""):
        print(prompt)
        value = next(script, EOFError)
        if isinstance(value, type):
            raise value
        return value

    with patch("builtins.input", answer), contextlib.redirect_stdout(screen), \
            patch.object(demo.shutil, "get_terminal_size", return_value=SIZE((columns, 24))):
        code = demo.Demo(auto=auto).run()
    return code, screen.getvalue()


def menu(number, *first, **options):
    """첫 화면을 넘기고 메뉴 하나를 끝까지 진행한 뒤 종료한다."""
    screen = play("", str(number), *(first + ("",) * 30 + ("6",)), **options)[1]
    assert "[시연 오류]" not in screen, screen[-1500:]
    return screen


class Tour:
    """메뉴 하나를 끝까지 진행하며 실행한 명령, 저장소 상태, 화면을 기록한다.

    browse이면 새 화면이 나올 때마다 첫 화면까지 돌아갔다가 다시 앞으로 온다.
    """

    def __init__(self, number, first="", browse=False, on_input=None):
        self.total = demo.Demo().menus[number - 1][2]
        self.calls, self.stores, self.visits = [], [], []
        self.executed = []  # 화면이 나온 순간까지 실행한 명령 수
        self.changed = []  # 탐색으로 상태가 바뀐 화면. 항상 비어 있어야 한다.
        self.number, self.first, self.browse = number, first, browse
        self.on_input = on_input
        self.output, self.read = io.StringIO(), 0
        tour, in_store, in_process = self, demo.run_in_store, demo.run_in_process

        class WatchedStore(Store):
            def __init__(self, *args, **options):
                super().__init__(*args, **options)
                tour.stores.append(self)

        def count_store(store, command):
            reply = in_store(store, command)
            tour.calls.append((tour.stores.index(store), command, reply))
            return reply

        def count_process(commands):
            replies = in_process(commands)
            tour.calls.append(("process", tuple(commands), tuple(replies)))
            return replies

        with patch.object(demo, "Store", WatchedStore), \
                patch.object(demo, "run_in_store", count_store), \
                patch.object(demo, "run_in_process", count_process):
            self.code, self.screen = perform(self.script(), 80, False, self.output)
        # 시연 중 예외는 메뉴 복귀로 처리되어 종료 코드에 나타나지 않는다.
        assert "[시연 오류]" not in self.screen, self.screen[-1500:]

    def state(self):
        """실행 횟수와 모든 저장소의 LRU, 해시맵, 힙, 메모리, 가상 시계."""
        return len(self.calls), [
            (list(store._lru), store._map.keys(), store._heap._items[:], store._heap.size(),
             store.used_memory, store.evicted_keys, store._last_now,
             None if self.on_input else getattr(store._clock, "now", None))
            for store in self.stores]

    def commands(self):
        """지금까지 실행한 명령. 새 프로세스에 한꺼번에 넣은 명령도 하나씩 센다."""
        return [command for _, commands, _ in self.calls
                for command in ([commands] if isinstance(commands, str) else commands)]

    def look(self):
        """방금 나온 출력에서 (화면 번호, 내용)을 기록한다."""
        if self.on_input:
            self.on_input()
        text = self.output.getvalue()
        new, self.read = text[self.read:], len(text)
        found = re.search(r"화면 (\d+) / %d · .*?(?=\n\n화면 \d+/)" % self.total, new, re.S)
        self.executed.append(len(self.commands()))
        self.visits.append((int(found.group(1)), found.group(0)) if found else None)

    def script(self):
        yield ""
        yield str(self.number)
        for page in range(1, self.total + 1):
            self.look()
            if self.browse:
                before = self.state()
                for answer in ["b"] * page + [""] * (page - 1):
                    yield answer
                    self.look()
                    if self.state() != before:
                        self.changed.append(page)
            yield self.first if page == 1 else ""
        yield "6"


class ObservationTests(unittest.TestCase):
    def test_observation_does_not_change_store(self):
        """관찰은 LRU 순서, 힙, 만료된 키를 그대로 둔다."""
        clock = demo.VirtualClock()
        store = Store(clock=clock)
        for command in ("SET a 1", "SET b 1", "SET c 1", "EXPIRE a 1", "EXPIRE b 5"):
            demo.run_in_store(store, command)
        clock.sleep(2)

        def state():
            return list(store._lru), store._heap._items[:], store._map.size(), store._last_now

        before = state()
        with patch.object(Store, "get", side_effect=AssertionError("GET 호출")), \
                patch.object(Store, "_purge_expired", side_effect=AssertionError("정리 호출")):
            demo.lru_line(store)
            demo.bucket_lines(store._map)
            demo.heap_rows(store)
            demo.stored_keys(store)
        self.assertEqual(state(), before)
        self.assertEqual(before[0], ["c", "b", "a"])

    def test_replies_come_from_the_product(self):
        """제품 동작이 달라지면 화면도 달라진다. 정상 결과를 적어 두지 않았다."""
        with patch.object(Store, "get", return_value="changed"):
            self.assertEqual(demo.run_in_store(Store(), "GET a"), '"changed"')
        with patch.object(Store, "_evict_until_fit"):
            screen = menu(3)
        self.assertIn("used_memory:33", screen)
        self.assertNotIn("used_memory:22", screen)

    def test_process_matches_in_store_replies(self):
        """새 프로세스와 같은 저장소 방식의 응답이 같다."""
        commands = ["SET 이름 김철수", "GET 이름", "INFO memory", "BAD", "", "GET 😀"]
        store = Store()
        self.assertEqual(demo.run_in_process(commands + ["quit"])[:-1],
                         [demo.run_in_store(store, command) for command in commands])


class MenuTests(unittest.TestCase):
    def test_basic_and_errors(self):
        screen = menu(1)
        for text in ('"hello world"', '"김철수"', "unknown command 'HELLO'",
                     "wrong number of arguments", "not an integer", "unbalanced quotes",
                     '"yes"', "S01. ", "S12. "):
            self.assertIn(text, screen)

    def test_hash_collision_and_growth(self):
        screen = menu(2)
        self.assertEqual(screen.count("0xf7fd9aaa75081ceb | 버킷 3"), 2)
        self.assertIn("버킷  1: user:3 <-> 이름", screen)
        self.assertIn("키 6개 / 버킷 8개 = 적재율 0.75", screen)
        self.assertIn("키 7개 / 버킷 16개 = 적재율 0.4375", screen)

    def test_lru_comparison_and_oom(self):
        screen = menu(3)
        self.assertRegex(screen, r"안 함 +\| user:1 +\| .*\| 22B +\| 1")
        self.assertRegex(screen, r"함 +\| user:2 +\| .*\| 24B +\| 1")
        self.assertIn("(error) OOM command not allowed", screen)

    def check_ttl(self, screen):
        self.assertRegex(screen, r"0 \(루트\) \| keep \| .* 남음 +\| 현재 레코드")
        self.assertRegex(screen, r"0 \(루트\) \| keep \| .* 남음 +\| 오래된 레코드")
        self.assertRegex(screen, r"1 +\| temp \| .* 지남 +\| 현재 레코드")
        self.assertIn("mini-redis> GET temp\n(nil)\nmini-redis> TTL temp\n(integer) -2\n"
                      'mini-redis> GET keep\n"new"', screen)
        self.assertRegex(screen, r"만료 삭제 .*\| temp +\| 0")
        self.assertRegex(screen, r"LRU 제거 .*\| a +\| 1")

    def test_ttl_real_time(self):
        """가상 시계 없이 실제로 약 3초를 기다린다."""
        start = time.monotonic()
        screen = menu(4)
        self.assertGreaterEqual(time.monotonic() - start, 3)
        self.assertIn("[실제 시간]", screen)
        self.assertNotIn("[가상 시계]", screen)
        self.check_ttl(screen)

    def test_ttl_virtual_time_is_labelled(self):
        with patch.object(demo.time, "sleep", side_effect=AssertionError("실제 대기")):
            screen = menu(4, "v")
        self.assertIn("[가상 시계] 실제로 기다리지 않고", screen)
        self.assertNotIn("[실제 시간]", screen)
        self.check_ttl(screen)

    def test_advanced_uses_saved_records(self):
        screen = menu(5)
        self.assertGreaterEqual(screen.count(demo.RECORD), 6)
        self.assertIn("LFU 제거: b", screen)
        self.assertIn("655.51 ms", screen)
        self.assertIn("힙 레코드가 3개로 늘었지만 used_memory는 8B", screen)

    def test_each_run_starts_with_a_new_store(self):
        code, screen = play("", "3", *([""] * 11 + ["3"] + [""] * 11 + ["6"]))
        self.assertEqual(code, 0)
        self.assertEqual(screen.count("20 + 13 = 33B"), 4)
        self.assertEqual(screen.count("evicted_keys:1"), 4)


class FlowTests(unittest.TestCase):
    def test_quit_menu_eof_and_wrong_input(self):
        for answers in (("", "6"), ("", "q"), ("q",), (), ("",), ("", "1"), ("", "1", "q"),
                        (KeyboardInterrupt,), ("", KeyboardInterrupt)):
            with self.subTest(answers=answers):
                code, screen = play(*answers)
                self.assertEqual(code, 0)
                self.assertIn("시연을 종료한다", screen)
        _, screen = play("", "9", "", "abc", "6")
        self.assertEqual(screen.count("1부터 6까지의 번호를 입력한다."), 3)
        _, screen = play("", "1", "x", "ㅡ", "6")
        self.assertIn("Enter, b, m, q 중에서 입력한다.", screen)

    def test_back_and_interrupt_return_to_menu(self):
        for stop in ("m", KeyboardInterrupt):
            with self.subTest(stop=stop):
                code, screen = play("", "2", stop, "3", "", stop, "6")
                self.assertEqual(code, 0)
                self.assertEqual(screen.count("\n시연 메뉴\n"), 3)
                self.assertEqual(screen.count("메뉴로 돌아간다."), 2)

    def test_interrupt_while_waiting_for_expiry(self):
        with patch.object(demo.time, "sleep", side_effect=KeyboardInterrupt):
            code, screen = play("", "4", "", "", "", "", "6")
        self.assertEqual(code, 0)
        self.assertIn("중단했다. 메뉴로 돌아간다.", screen)
        self.assertNotIn("mini-redis> GET temp", screen)

    def test_interrupt_inside_repl_is_not_lost(self):
        """제품 REPL이 삼킨 Ctrl-C도 시연 중단으로 이어진다."""
        with patch.object(Store, "get", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                demo.run_in_store(Store(), "GET a")

    def test_windows_ctrl_c_reported_as_eof_first(self):
        """콘솔이 EOF를 먼저 알려도 늦게 도착한 Ctrl-C를 종료가 아닌 중단으로 다룬다."""
        with patch.object(sys.stdin, "isatty", return_value=True, create=True), \
                patch.object(demo.time, "sleep", side_effect=[KeyboardInterrupt, None]):
            _, screen = play("", "1", EOFError, EOFError)
        self.assertIn("중단했다. 메뉴로 돌아간다.", screen)
        self.assertEqual(screen.count("\n시연 메뉴\n"), 2)

    def test_failure_returns_to_menu(self):
        with patch.object(demo, "BENCH", demo.ROOT / "missing.txt"):
            code, screen = play("", "5", *([""] * 5 + ["2", "m", "6"]))
            self.assertEqual(code, 0)
            self.assertIn("[시연 오류] FileNotFoundError", screen)
            self.assertIn("2. 해시맵·충돌·버킷 확장\n====", screen)
            self.assertEqual(play(auto=True)[0], 1)

    def test_screen_width(self):
        """영문 제품 출력과 명령 표시를 뺀 모든 줄이 화면 폭 안에 있다."""
        for columns in (48, 80, 120):
            with self.subTest(columns=columns):
                code, screen = play(columns=columns, auto=True)
                self.assertEqual(code, 0)
                for line in screen.splitlines():
                    if not line.startswith("(error)"):
                        self.assertLess(demo.cell_width(line), columns, line)
        self.assertEqual(demo.cell_width("가a😀"), 5)


class NavigationTests(unittest.TestCase):
    def test_screen_numbers(self):
        """화면 번호가 1부터 전체 수까지 빠짐없이 이어진다. menus의 화면 수도 확인한다."""
        _, screen = play(auto=True)
        shown = re.findall(r"^화면 (\d+) / (\d+) · (\d)\. ", screen, re.M)
        expected = [(str(page), str(menu[2]), str(number))
                    for number, menu in enumerate(demo.Demo().menus, 1)
                    for page in range(1, menu[2] + 1)]
        self.assertEqual(shown, expected)

    def test_enter_and_back_move_one_screen(self):
        tour = Tour(2, browse=True)
        self.assertEqual(tour.code, 0)
        self.assertEqual([visit and visit[0] for visit in tour.visits[:9]],
                         [1, None, 2, 1, None, 2, 3, 2, 1])  # None: 첫 화면에서 b
        self.assertIn("화면 2/10 (지난 화면)   [Enter] 다음   [B] 이전", tour.screen)
        self.assertEqual(tour.screen.count("첫 화면이다. 이전 화면이 없다."), 10)
        self.assertEqual(tour.screen.count("\n시연 메뉴\n"), 2)

    def test_browsing_never_executes_again(self):
        """모든 화면에서 처음까지 되돌아가도 명령, 상태, 화면 내용이 그대로이다."""
        for number, first in ((1, ""), (2, ""), (3, ""), (4, "v"), (5, "")):
            with self.subTest(menu=number):
                straight, browsed = Tour(number, first), Tour(number, first, browse=True)
                self.assertGreater(len(browsed.visits), len(straight.visits) * 3)
                self.assertTrue(straight.calls)
                self.assertEqual(browsed.changed, [])
                self.assertEqual(browsed.calls, straight.calls)
                self.assertEqual([(list(store._lru), store.used_memory, store.evicted_keys)
                                  for store in browsed.stores],
                                 [(list(store._lru), store.used_memory, store.evicted_keys)
                                  for store in straight.stores])
                pages = [set() for _ in range(browsed.total)]
                for visit in filter(None, browsed.visits):
                    pages[visit[0] - 1].add(visit[1])
                self.assertEqual([len(page) for page in pages], [1] * browsed.total)

    def test_listed_commands_run_once_after_enter(self):
        """[실행할 명령]에 적힌 명령만, 그 화면에서 Enter를 누른 뒤 한 번씩 실행한다."""
        for number, first in ((1, ""), (2, ""), (3, ""), (4, "v"), (5, "")):
            with self.subTest(menu=number):
                tour, listed = Tour(number, first), []
                for (_, text), executed in zip(tour.visits, tour.executed):
                    self.assertEqual(executed, len(listed), text)
                    if "[실행할 명령]" in text:
                        block = text.split("[실행할 명령]\n")[1]
                        listed += [line[2:] for line in block.splitlines()]
                self.assertTrue(listed)
                self.assertEqual(tour.commands(), listed)

    def ttl_tour(self, seconds):
        """실제 시간 시연을 하되, 입력마다 seconds초가 걸리는 시계로 바꾼다."""
        clock, slept = demo.VirtualClock(), []

        def sleep(length):
            slept.append(length)
            clock.sleep(length)

        with patch.object(demo.time, "monotonic", clock), patch.object(demo.time, "sleep", sleep):
            tour = Tour(4, browse=True, on_input=lambda: clock.sleep(seconds))
        self.assertEqual(tour.changed, [])
        self.assertIn("[실제 시간]", tour.screen)
        MenuTests.check_ttl(self, tour.screen)
        return tour, slept

    def test_real_time_waits_only_once(self):
        tour, slept = self.ttl_tour(0)
        self.assertAlmostEqual(sum(slept), 3, delta=0.1)
        self.assertEqual(tour.screen.count("기한까지 3.0초"), 1)

    def test_slow_reader_gets_the_same_ttl_result(self):
        """화면마다 10초씩 읽어 기한이 먼저 지나도 관찰 내용은 같다."""
        tour, slept = self.ttl_tour(10)
        self.assertEqual(slept, [])
        self.assertIn("설명하는 동안 기한이 이미 지났다.", tour.screen)
        self.assertIn("mini-redis> TTL temp\n(integer) 3", tour.screen)

    def test_clock_cannot_be_chosen_again(self):
        _, screen = play("", "4", "v", "b", "v", "", "m", "6")
        self.assertIn("Enter, b, m, q 중에서 입력한다.", screen)
        self.assertEqual(screen.count("[가상 시계] 실제로 기다리지 않고"), 2)

    def test_keys_on_a_past_screen(self):
        """지난 화면에서도 메뉴, 종료, Ctrl-C가 같고 한글 자판을 받는다."""
        for back in ("b", "B", "ㅠ"):
            for key in ("m", "M", "ㅡ", KeyboardInterrupt):
                with self.subTest(back=back, key=key):
                    code, screen = play("", "3", "", back, key, "6")
                    self.assertEqual(code, 0)
                    self.assertIn("화면 1/11 (지난 화면)", screen)
                    self.assertIn("메뉴로 돌아간다.", screen)
                    self.assertEqual(screen.count("\n시연 메뉴\n"), 2)
            for key in ("q", "Q", "ㅂ"):
                with self.subTest(back=back, key=key):
                    code, screen = play("", "3", "", back, key, AssertionError)
                    self.assertEqual(code, 0)
                    self.assertEqual(screen.count("\n시연 메뉴\n"), 1)
                    self.assertIn("시연을 종료한다", screen)

    def test_last_screen_returns_to_menu(self):
        _, screen = play("", "2", *[""] * 9, "b", "", "", "6")
        self.assertEqual(screen.count("화면 10/10   [Enter] 메뉴로   [B] 이전"), 2)
        self.assertEqual(screen.count("\n시연 메뉴\n"), 2)

    def test_console_shows_one_screen_at_a_time(self):
        """콘솔에서는 화면을 비우고 처음부터 그리며, 80x24 창에 안내까지 들어간다."""
        with patch.dict(os.environ, {"NO_COLOR": "1", "TERM": "xterm"}), \
                patch.object(demo.os, "system"):
            for number, menu_ in enumerate(demo.Demo().menus, 1):
                answers = ["", str(number), "v" if number == 4 else ""] + [""] * (menu_[2] - 1)
                _, screen = play(*answers, "6", screen=Console())
                drawn = screen.split("\033[2J\033[H")[1:]
                # 소개, 메뉴, 시연 화면, 메뉴
                self.assertEqual(len(drawn), menu_[2] + 3)
                for page, text in enumerate(drawn[2:-1], 1):
                    with self.subTest(menu=number, page=page):
                        self.assertTrue(text.startswith("화면 %d / %d · " % (page, menu_[2])))
                        self.assertLessEqual(text.rstrip("\n").count("\n") + 1, 24)

    def test_console_is_cleared_after_interrupt_and_error(self):
        """중단하거나 실패해도 지난 화면 아래에 메뉴가 이어 붙지 않는다."""
        with patch.dict(os.environ, {"TERM": "xterm"}), patch.object(demo.os, "system"):
            _, stopped = play("", "3", "", "b", KeyboardInterrupt, "6", screen=Console())
            with patch.object(demo, "run_in_store", side_effect=RuntimeError("고장")):
                _, failed = play("", "3", "", "6", screen=Console())
        for screen, message in ((stopped, "중단했다."), (failed, "[시연 오류]")):
            last = screen.split("\033[2J\033[H")[-1]
            self.assertIn(message, last)
            self.assertIn("시연 메뉴", last)
            self.assertNotIn("화면 1", last)

    def test_narrow_console(self):
        """좁은 창에서 이전 화면을 오가도 안내를 포함한 모든 줄이 폭 안에 있다."""
        for columns in (40, 48):
            for number in range(1, 6):
                with self.subTest(columns=columns, menu=number):
                    first = "v" if number == 4 else ""
                    screen = play("", str(number), first, *["", "b", "b", "", ""] * 12, "q",
                                  columns=columns)[1]
                    self.assertNotIn("[시연 오류]", screen)
                    self.assertIn("[Enter] 메뉴로", screen)
                    for line in screen.splitlines():
                        if not line.startswith("(error)"):
                            self.assertLessEqual(demo.cell_width(line.rstrip()), columns - 1, line)


class ScriptTests(unittest.TestCase):
    def test_auto_run_from_another_directory_is_utf8(self):
        """다른 폴더와 다른 기본 인코딩에서도 한글이 UTF-8로 나온다."""
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "cp949"
        done = subprocess.run([sys.executable, str(SCRIPT), "--auto"], env=env,
                              cwd=str(SCRIPT.parents[2]), stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, timeout=60)
        self.assertEqual((done.returncode, done.stderr), (0, b""))
        self.assertIn("5개 중 5개 메뉴 완료 (가상 시계)", done.stdout.decode("utf-8"))

    def test_standard_library_and_python_38_syntax(self):
        tree = ast.parse(SCRIPT.read_text(encoding="utf-8"), feature_version=(3, 8))
        names = [alias.name for node in ast.walk(tree) if isinstance(node, ast.Import)
                 for alias in node.names]
        names += [node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)]
        known = getattr(sys, "stdlib_module_names", names)
        for name in names:
            self.assertTrue(name.startswith("mini_redis.") or name in known, name)


if __name__ == "__main__":
    unittest.main()
