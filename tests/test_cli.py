from io import StringIO
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from mini_redis.cli import main, repl
from mini_redis.commands import execute
from mini_redis.parser import tokenize
from mini_redis.store import Store
from tests.fakeclock import FakeClock


PROMPT = "mini-redis> "
ROOT = Path(__file__).resolve().parents[1]


class TimedInput(StringIO):
    """Advance a fake clock just before returning a selected command line."""

    def __init__(self, text, clock, advances):
        super().__init__(text)
        self.clock = clock
        self.advances = advances.copy()

    def readline(self, size=-1):
        line = super().readline(size)
        self.clock.advance(self.advances.pop(line, 0))
        return line


class CliTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.store = Store(clock=self.clock)
        self.addCleanup(self.store._check_invariants)

    def test_execute_formats_all_reply_shapes(self):
        """T-CLI-01: Execute returns the requested Redis-style strings."""
        cases = (
            ("GET absent", "(nil)"),
            ("KEYS", "(empty array)"),
            ('SET key ""', "OK"),
            ("GET key", '""'),
            ("EXISTS key", "(integer) 1"),
            ("DBSIZE", "(integer) 1"),
            ("KEYS", '1. "key"'),
            ("INFO memory", "used_memory:3\nmaxmemory:0\nevicted_keys:0"),
            ("INFO cpu", ""),
            ("TTL key", "(integer) -1"),
            ("EXPIRE missing 3", "(integer) 0"),
            ("DEL key", "(integer) 1"),
            ("DEL key", "(integer) 0"),
            ("GET", "(error) ERR wrong number of arguments for 'GET' command"),
        )
        for command, reply in cases:
            with self.subTest(command=command):
                self.assertEqual(execute(self.store, tokenize(command)), reply)

    def test_prompt_is_written_and_flushed_before_each_read(self):
        """T-CLI-02: Every input is prompted for, including silent commands and EOF."""
        stdout = StringIO()
        stdin = StringIO(" \t\r\nINFO cpu\nSET key value\nGET key\n")
        source = StringIO()
        prompts = []

        def read():
            self.assertTrue(stdout.getvalue().endswith("prompt> "))
            prompts.append(stdout.getvalue())
            self.assertEqual(flush.call_count, len(prompts))
            return stdin.readline()

        with patch.object(stdout, "flush", wraps=stdout.flush) as flush:
            with patch.object(source, "readline", side_effect=read):
                self.assertEqual(repl(self.store, source, stdout, "prompt> "), 0)
        self.assertEqual(len(prompts), 5)
        self.assertEqual(
            stdout.getvalue(),
            'prompt> prompt> prompt> OK\nprompt> "value"\nprompt> \n',
        )

    def test_exit_quit_and_eof(self):
        """T-CLI-03: EXIT, QUIT, and EOF return zero with the specified output."""
        for command in ("exit", "quit", "QUIT", "ExIt"):
            with self.subTest(command=command):
                output = StringIO()
                self.assertEqual(repl(self.store, StringIO(command + "\nSET after no\n"), output), 0)
                self.assertEqual(output.getvalue(), PROMPT)
                self.assertEqual(self.store.exists("after"), 0)
        output = StringIO()
        self.assertEqual(repl(self.store, StringIO(""), output), 0)
        self.assertEqual(output.getvalue(), PROMPT + "\n")

    def test_keyboard_interrupt_finishes_the_prompt_and_exits(self):
        """T-CLI-03: An interrupted read produces a newline and exits cleanly."""
        stdin = StringIO()
        output = StringIO()
        with patch.object(stdin, "readline", side_effect=KeyboardInterrupt):
            self.assertEqual(repl(self.store, stdin, output), 0)
        self.assertEqual(output.getvalue(), PROMPT + "\n")

    def test_repl_recovers_after_every_error_kind(self):
        """T-CLI-02, T-CLI-03, T-ERR-01–04: A valid command follows each error."""
        cases = (
            ("Hello", "(error) ERR unknown command 'Hello'"),
            ("GET", "(error) ERR wrong number of arguments for 'GET' command"),
            ("EXPIRE k 1.5", "(error) ERR value is not an integer or out of range"),
            ("CONFIG gEt", "(error) ERR unknown subcommand 'gEt'"),
            ("CONFIG SET other 4", "(error) ERR unsupported CONFIG parameter 'other'"),
            ('SET k "bad', "(error) ERR unbalanced quotes in request"),
            ('SET k "a"b', "(error) ERR invalid quoted argument"),
            ("SET k too-long", "(error) OOM command not allowed when used_memory > 'maxmemory'"),
            ("exit now", "(error) ERR wrong number of arguments for 'EXIT' command"),
            ("quit now", "(error) ERR wrong number of arguments for 'QUIT' command"),
        )
        commands = ["CONFIG SET maxmemory 2", "SET k v"]
        replies = ["OK\n", "OK\n"]
        for command, error in cases:
            commands.extend([command, "GET k"])
            replies.extend([error + "\n", '"v"\n'])
        commands.append("EXIT")
        replies.append("")
        output = StringIO()
        self.assertEqual(repl(self.store, StringIO("\n".join(commands) + "\n"), output), 0)
        self.assertEqual(output.getvalue(), "".join(PROMPT + reply for reply in replies))

    def test_reference_scenario_through_repl(self):
        """T-E2E-01: Reproduce the memory, LRU, TTL, and error reference transcript."""
        commands = (
            "CONFIG SET maxmemory 30",
            'SET user:1 "Alice"',
            'SET user:2 "Bob"',
            'SET user:3 "Charlie"',
            "GET user:1",
            "INFO memory",
            "KEYS",
            "EXPIRE user:2 3",
            "TTL user:2",
            "GET user:2",
            "TTL user:2",
            "CONFIG SET maxmemory abc",
            "GET",
            "HELLO",
            "QUIT",
        )
        # At 2.5 seconds remaining the displayed TTL floors to 2; the next read is due.
        advances = {"TTL user:2\n": 0.5, "GET user:2\n": 3}
        stdin = TimedInput("\n".join(commands) + "\n", self.clock, advances)
        output = StringIO()
        self.assertEqual(repl(self.store, stdin, output), 0)
        transcript = output.getvalue()
        array_reply = transcript.split(PROMPT)[7]
        rows = array_reply.splitlines()
        self.assertEqual(len(rows), 2)
        self.assertTrue(rows[0].startswith("1. "))
        self.assertTrue(rows[1].startswith("2. "))
        self.assertEqual(sorted(row[3:] for row in rows), ['"user:2"', '"user:3"'])
        expected = (
            "OK\n", "OK\n", "OK\n", "OK\n", "(nil)\n",
            "used_memory:22\nmaxmemory:30\nevicted_keys:1\n",
            "\n".join(rows) + "\n",
            "(integer) 1\n", "(integer) 2\n", "(nil)\n", "(integer) -2\n",
            "(error) ERR value is not an integer or out of range\n",
            "(error) ERR wrong number of arguments for 'GET' command\n",
            "(error) ERR unknown command 'HELLO'\n",
            "",
        )
        self.assertEqual(transcript, "".join(PROMPT + reply for reply in expected))
        self.assertEqual(self.store.keys(), ["user:3"])

    def test_repl_counts_korean_text_and_emoji_as_utf8(self):
        """T-E2E-02, T-MEM-06: Korean payload is 15 bytes and emoji adds four bytes."""
        stdin = StringIO('SET 이름 "김철수"\nINFO memory\nSET 이름 "김철수🙂"\nGET 이름\nINFO\nquit\n')
        output = StringIO()
        self.assertEqual(repl(self.store, stdin, output), 0)
        expected = (
            "OK\n",
            "used_memory:15\nmaxmemory:0\nevicted_keys:0\n",
            "OK\n",
            '"김철수🙂"\n',
            "used_memory:19\nmaxmemory:0\nevicted_keys:0\n",
            "",
        )
        self.assertEqual(output.getvalue(), "".join(PROMPT + reply for reply in expected))

    def test_main_works_with_streams_without_reconfigure(self):
        """T-CLI-03: In-memory streams work without a reconfigure method."""
        stdout = StringIO()
        with patch("sys.stdin", StringIO("quit\n")), patch("sys.stdout", stdout):
            self.assertEqual(main(), 0)
        self.assertEqual(stdout.getvalue(), PROMPT)


class ModuleEntryPointTests(unittest.TestCase):
    def run_module(self, payload):
        """Run the module with real byte streams and platform-default Python encoding."""
        env = os.environ.copy()
        env.pop("PYTHONIOENCODING", None)
        env["PYTHONUTF8"] = "0"
        process = subprocess.run(
            [sys.executable, "-m", "mini_redis"],
            input=payload,
            cwd=ROOT,
            env=env,
            capture_output=True,
            timeout=30,
        )
        self.assertEqual(process.returncode, 0, process.stderr.decode("utf-8", errors="replace"))
        self.assertEqual(process.stderr, b"")
        return process.stdout.decode("utf-8").replace("\r\n", "\n")

    def test_utf8_pipe_with_quit(self):
        """T-E2E-02: The module round trips Korean and emoji through UTF-8 pipes."""
        commands = 'SET 이름 "김철수🙂"\nGET 이름\nINFO memory\nquit\n'
        output = self.run_module(commands.encode("utf-8"))
        expected = ("OK\n", '"김철수🙂"\n', "used_memory:19\nmaxmemory:0\nevicted_keys:0\n", "")
        self.assertEqual(output, "".join(PROMPT + reply for reply in expected))

    def test_utf8_pipe_with_eof(self):
        """T-E2E-02: EOF also exits successfully, including after a final partial line."""
        output = self.run_module('SET 이름 "김철수"\nGET 이름'.encode("utf-8"))
        self.assertEqual(output, PROMPT + "OK\n" + PROMPT + '"김철수"\n' + PROMPT + "\n")

    def test_invalid_stdin_bytes_are_replaced_and_processing_continues(self):
        """T-E2E-02: Decode invalid stdin bytes with the configured replacement policy."""
        output = self.run_module(b"SET key \xff\nGET key\nexit\n")
        self.assertEqual(output, PROMPT + "OK\n" + PROMPT + '"\ufffd"\n' + PROMPT)
