from io import StringIO
import unittest
from unittest.mock import patch

from mini_redis.cli import repl
from mini_redis.commands import IntegerError, execute, parse_int
from mini_redis.store import Store
from tests.fakeclock import FakeClock


INTEGER_ERROR = "(error) ERR value is not an integer or out of range"
OOM_ERROR = "(error) OOM command not allowed when used_memory > 'maxmemory'"


class CommandTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.store = Store(clock=self.clock)
        self.addCleanup(self.store._check_invariants)

    def test_unknown_commands_preserve_the_original_spelling(self):
        """T-ERR-01: Unrecognized ASCII names and Unicode lookalikes stay verbatim."""
        for name in ("HELLO", "HeLLo", "exiſts", ""):
            with self.subTest(name=name):
                self.assertEqual(execute(self.store, [name]), f"(error) ERR unknown command '{name}'")

    def test_all_arity_errors(self):
        """T-ERR-02: Check every command's arity before invoking the Store."""
        cases = (
            ("SET", ["set"], ["set", "key"], ["set", "key", "value", "extra"]),
            ("GET", ["get"], ["get", "key", "extra"]),
            ("DEL", ["del"], ["del", "key", "extra"]),
            ("EXISTS", ["exists"], ["exists", "key", "extra"]),
            ("DBSIZE", ["dbsize", "extra"]),
            ("KEYS", ["keys", "*"]),
            ("EXPIRE", ["expire"], ["expire", "key"], ["expire", "key", "5", "extra"]),
            ("TTL", ["ttl"], ["ttl", "key", "extra"]),
            ("INFO", ["info", "memory", "extra"]),
            ("CONFIG", ["config"], ["config", "set"], ["config", "set", "maxmemory"],
             ["config", "set", "maxmemory", "10", "extra"]),
        )
        for name, *bad_commands in cases:
            expected = f"(error) ERR wrong number of arguments for '{name}' command"
            for tokens in bad_commands:
                with self.subTest(tokens=tokens):
                    self.assertEqual(execute(self.store, tokens), expected)
        for name in ("exit", "quit"):
            with self.subTest(command=name):
                stdout = StringIO()
                repl(self.store, StringIO(f"{name} now\nquit\n"), stdout)
                self.assertEqual(
                    stdout.getvalue(),
                    f"mini-redis> (error) ERR wrong number of arguments for '{name.upper()}' command\n"
                    "mini-redis> ",
                )
        self.assertEqual(execute(self.store, []), "")
        self.assertEqual(self.clock.calls, 0)

    def test_invalid_integer_tokens(self):
        """T-ERR-03: Reject non-ASCII digits and other non-decimal text."""
        invalid = ("abc", "1.5", "1e3", "-1", "５", "٥", " ", "0x10", "", "+", "-", "++5",
                   "1_000", "1 2", " 5", "5 ")
        for token in invalid:
            with self.subTest(token=token):
                self.assertEqual(
                    execute(self.store, ["CONFIG", "SET", "maxmemory", token]), INTEGER_ERROR
                )
        for token in ("abc", "1.5", "1e3", "５"):
            with self.subTest(expire=token):
                self.assertEqual(execute(self.store, ["EXPIRE", "key", token]), INTEGER_ERROR)
        self.assertEqual(self.clock.calls, 0)

    def test_signed_and_zero_padded_integers(self):
        """T-ERR-03: A single sign and leading zeros are valid decimal syntax."""
        for token, expected in (("+5", 5), ("007", 7), ("-0", 0), ("0" * 10_000 + "5", 5)):
            with self.subTest(size=len(token), expected=expected):
                self.assertEqual(execute(self.store, ["CONFIG", "SET", "maxmemory", token]), "OK")
                self.assertEqual(self.store.maxmemory, expected)

    def test_maxmemory_integer_bounds(self):
        """T-ERR-03: Maxmemory accepts the inclusive range from zero to 2**63 - 1."""
        high = 2**63 - 1
        self.assertEqual(execute(self.store, ["CONFIG", "SET", "maxmemory", str(high)]), "OK")
        self.assertEqual(self.store.maxmemory, high)
        self.assertEqual(execute(self.store, ["CONFIG", "SET", "maxmemory", str(high + 1)]), INTEGER_ERROR)
        self.assertEqual(self.store.maxmemory, high)

    def test_expire_integer_bounds(self):
        """T-ERR-03, T-TTL-14: EXPIRE allows signed 32-bit seconds only."""
        self.store.set("key", "value")
        low = -(2**31)
        high = 2**31 - 1
        self.assertEqual(execute(self.store, ["EXPIRE", "key", str(high)]), "(integer) 1")
        self.assertEqual(self.store.ttl("key"), high)
        for invalid in (high + 1, low - 1):
            with self.subTest(seconds=invalid):
                self.assertEqual(execute(self.store, ["EXPIRE", "key", str(invalid)]), INTEGER_ERROR)
                self.assertEqual(self.store.ttl("key"), high)
        self.assertEqual(execute(self.store, ["EXPIRE", "key", str(low)]), "(integer) 1")
        self.assertEqual(self.store.ttl("key"), -2)

    def test_overlong_integer_is_rejected_before_int_conversion(self):
        """T-ERR-03: A 10,000-digit integer cannot reach the built-in converter."""
        huge = "9" * 10_000
        with patch("mini_redis.commands.int", create=True) as convert:
            with self.assertRaises(IntegerError):
                parse_int(huge, 0, 2**63 - 1)
            self.assertEqual(execute(self.store, ["CONFIG", "SET", "maxmemory", huge]), INTEGER_ERROR)
            self.assertEqual(execute(self.store, ["EXPIRE", "key", huge]), INTEGER_ERROR)
            convert.assert_not_called()

    def test_config_subcommand_and_parameter_errors(self):
        """T-ERR-04: Preserve the original subcommand or parameter in errors."""
        self.assertEqual(
            execute(self.store, ["CONFIG", "gEt", "maxmemory"]),
            "(error) ERR unknown subcommand 'gEt'",
        )
        self.assertEqual(
            execute(self.store, ["CONFIG", "SET", "TimeOut", "1"]),
            "(error) ERR unsupported CONFIG parameter 'TimeOut'",
        )
        self.assertEqual(self.clock.calls, 0)

    def test_case_insensitivity_keeps_key_case(self):
        """T-ERR-05: Mixed-case commands and CONFIG operands leave keys unchanged."""
        self.assertEqual(execute(self.store, ["cOnFiG", "sEt", "MaXmEmOrY", "20"]), "OK")
        self.assertEqual(execute(self.store, ["set", "Key", "value"]), "OK")
        self.assertEqual(execute(self.store, ["get", "Key"]), '"value"')
        self.assertEqual(execute(self.store, ["get", "key"]), "(nil)")

    def test_info_supports_memory_and_omits_other_sections(self):
        """T-MEM-04, T-CLI-01: INFO defaults to memory and ignores other sections."""
        expected = "used_memory:0\nmaxmemory:0\nevicted_keys:0"
        self.assertEqual(execute(self.store, ["INFO"]), expected)
        self.assertEqual(execute(self.store, ["info", "MeMoRy"]), expected)
        reads = self.clock.calls
        self.assertEqual(execute(self.store, ["INFO", "cpu"]), "")
        self.assertEqual(self.clock.calls, reads)

    def test_failed_commands_preserve_live_values_lru_ttl_and_counters(self):
        """T-ERR-01–04, T-LRU-08, T-PAR-05: Failed inputs leave live state intact."""
        self.store.set_maxmemory(16)
        self.store.set("live", "value")
        self.store.expire("live", 10)
        self.store.set("other", "ok")
        self.store.expire("other", 20)
        cases = (
            ("SeT live\n", "(error) ERR wrong number of arguments for 'SET' command", 0),
            ("EXPIRE live 1.5\n", INTEGER_ERROR, 0),
            ("HeLLo\n", "(error) ERR unknown command 'HeLLo'", 0),
            ("SET live " + "x" * 20 + "\n", OOM_ERROR, 1),
            ('SET live "bad\n', "(error) ERR unbalanced quotes in request", 0),
            ('SET live bad"quote\n', "(error) ERR invalid quoted argument", 0),
        )
        for command, reply, expected_reads in cases:
            with self.subTest(command=command):
                previous_reads = self.clock.calls
                stdout = StringIO()
                self.assertEqual(repl(self.store, StringIO(command + "QUIT\n"), stdout), 0)
                self.assertEqual(stdout.getvalue(), f"mini-redis> {reply}\nmini-redis> ")
                self.assertEqual(self.clock.calls, previous_reads + expected_reads)
                self.assertEqual(list(self.store._lru), ["other", "live"])
                self.assertEqual(self.store._map.get("live").value, "value")
                self.assertEqual(self.store._map.get("other").value, "ok")
                self.assertEqual((self.store.ttl("live"), self.store.ttl("other")), (10, 20))
                info = self.store.info_memory()
                self.assertEqual((info.used_memory, info.maxmemory, info.evicted_keys), (16, 16, 0))
                self.store._check_invariants()
