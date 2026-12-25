import unittest

from mini_redis.store import Store
from tests.fakeclock import FakeClock


class StoreStringTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.store = Store(clock=self.clock)
        self.addCleanup(self.store._check_invariants)

    def test_set_and_get_string(self):
        """T-ST-01: SET accepts strings and GET returns the value."""
        self.assertIsNone(self.store.set("key", "value"))
        self.assertEqual(self.store.get("key"), "value")

    def test_missing_commands_return_domain_values(self):
        """T-ST-02, T-ST-04, T-ST-06: Missing GET, DEL, and EXISTS return None or 0."""
        self.assertIsNone(self.store.get("missing"))
        self.assertEqual(self.store.delete("missing"), 0)
        self.assertEqual(self.store.exists("missing"), 0)

    def test_get_returns_raw_value(self):
        """T-ST-03: Quotes and backslashes are preserved in the domain value."""
        value = 'a "quote" and a \\ slash'
        self.store.set("key", value)
        self.assertEqual(self.store.get("key"), value)

    def test_delete_removes_data_lru_node_and_accounted_bytes(self):
        """T-ST-04, T-ST-05: DEL removes a live entry once across all structures."""
        self.store.set("keep", "ok")
        self.store.set("gone", "value")
        removed = self.store._map.get("gone")
        node = removed.lru_node
        self.assertEqual(self.store.delete("gone"), 1)
        self.assertEqual(self.store.delete("gone"), 0)
        self.assertIsNone(self.store.get("gone"))
        self.assertIsNone(removed.lru_node)
        self.assertIsNone(node.prev)
        self.assertIsNone(node.next)
        self.assertEqual(list(self.store._lru), ["keep"])
        self.assertEqual(self.store.used_memory, 6)

    def test_exists_checks_presence_without_promoting(self):
        """T-ST-06: EXISTS leaves the order of live keys unchanged."""
        self.store.set("a", "a")
        self.store.set("b", "b")
        self.assertEqual(self.store.exists("a"), 1)
        self.assertEqual(self.store.exists("missing"), 0)
        self.assertEqual(list(self.store._lru), ["b", "a"])

    def test_dbsize_tracks_insert_update_and_delete(self):
        """T-ST-07: Overwriting a key leaves the entry count unchanged."""
        self.assertEqual(self.store.dbsize(), 0)
        self.store.set("one", "1")
        self.store.set("two", "2")
        self.assertEqual(self.store.dbsize(), 2)
        self.store.set("one", "updated")
        self.assertEqual(self.store.dbsize(), 2)
        self.assertEqual(self.store.get("one"), "updated")
        self.store.delete("two")
        self.assertEqual(self.store.dbsize(), 1)

    def test_keys_returns_live_keys_in_any_order(self):
        """T-ST-08: KEYS returns the complete list of stored keys."""
        self.store.set("z", "last")
        self.store.set("a", "first")
        self.store.set("middle", "middle")
        self.assertEqual(sorted(self.store.keys()), ["a", "middle", "z"])

    def test_empty_store_returns_an_empty_key_list(self):
        """T-ST-09: A fresh or cleared store returns an empty list."""
        self.assertEqual(self.store.keys(), [])
        self.store.set("key", "value")
        self.store.delete("key")
        self.assertEqual(self.store.keys(), [])

    def test_empty_and_korean_keys_and_values(self):
        """T-ST-01, T-ST-07, T-ST-08: Empty strings and multibyte strings round trip."""
        self.store.set("", "")
        self.store.set("이름", "김철수")
        self.assertEqual(self.store.get(""), "")
        self.assertEqual(self.store.get("이름"), "김철수")
        self.assertEqual(self.store.dbsize(), 2)
        self.assertEqual(sorted(self.store.keys()), ["", "이름"])

    def test_key_and_value_types_are_enforced(self):
        """T-ST-01–06: Store commands raise TypeError for non-string keys or values."""
        key_methods = (
            (self.store.set, ("value",)), (self.store.get, ()),
            (self.store.delete, ()), (self.store.exists, ()),
            (self.store.expire, (1,)), (self.store.ttl, ()),
        )
        for invalid in (None, 1, True, b"bytes"):
            for method, args in key_methods:
                with self.subTest(method=method.__name__, invalid=invalid):
                    with self.assertRaises(TypeError):
                        method(invalid, *args)
            with self.subTest(method="set value", invalid=invalid):
                with self.assertRaises(TypeError):
                    self.store.set("key", invalid)
        self.assertEqual(self.store.dbsize(), 0)

    def test_each_command_reads_the_clock_once(self):
        """T-TTL-02, T-TTL-07: All commands take one shared time sample per call."""
        self.store.set("due", "soon")
        self.store.expire("due", 1)
        self.clock.advance(1)
        commands = (
            (self.store.set, ("live", "value")),
            (self.store.get, ("live",)),
            (self.store.exists, ("live",)),
            (self.store.dbsize, ()),
            (self.store.keys, ()),
            (self.store.expire, ("live", 10)),
            (self.store.ttl, ("live",)),
            (self.store.set_maxmemory, (50,)),
            (self.store.info_memory, ()),
            (self.store.delete, ("live",)),
        )
        for method, args in commands:
            with self.subTest(method=method.__name__):
                reads_before = self.clock.calls
                method(*args)
                self.assertEqual(self.clock.calls, reads_before + 1)
        self.assertEqual(self.store.dbsize(), 0)
