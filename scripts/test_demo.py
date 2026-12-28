"""시연 프로그램 테스트. 실행: python -m unittest discover -s scripts -v

제품 테스트(tests/, 121개)와 따로 실행한다.
"""

import ast
import contextlib
import io
import os
from pathlib import Path
import subprocess
import sys
import time
import unittest
from unittest.mock import patch

import demo
from mini_redis.store import Store

SCRIPT = Path(demo.__file__).resolve()
SIZE = os.terminal_size


def play(*answers, columns=80, auto=False):
    """미리 정한 입력으로 시연하고 (종료 코드, 화면)을 돌려준다. 입력이 끝나면 EOF이다."""
    script = iter(answers)

    def answer(prompt=""):
        print(prompt)
        value = next(script, EOFError)
        if isinstance(value, type):
            raise value
        return value

    screen = io.StringIO()
    with patch("builtins.input", answer), contextlib.redirect_stdout(screen), \
            patch.object(demo.shutil, "get_terminal_size", return_value=SIZE((columns, 24))):
        code = demo.Demo(auto=auto).run()
    return code, screen.getvalue()


def menu(number, *first, **options):
    """첫 화면을 넘기고 메뉴 하나를 끝까지 진행한 뒤 종료한다."""
    return play("", str(number), *(first + ("",) * 30 + ("6",)), **options)[1]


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
        self.assertIn("Enter, m, q 중에서 입력한다.", screen)

    def test_back_and_interrupt_return_to_menu(self):
        for stop in ("m", KeyboardInterrupt):
            with self.subTest(stop=stop):
                code, screen = play("", "2", stop, "3", "", stop, "6")
                self.assertEqual(code, 0)
                self.assertEqual(screen.count("\n시연 메뉴\n"), 3)
                self.assertEqual(screen.count("메뉴로 돌아간다."), 2)

    def test_interrupt_while_waiting_for_expiry(self):
        with patch.object(demo.time, "sleep", side_effect=KeyboardInterrupt):
            code, screen = play("", "4", "", "", "", "6")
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
            code, screen = play("", "5", *([""] * 4 + ["2", "m", "6"]))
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
