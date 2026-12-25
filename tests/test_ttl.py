import unittest

from mini_redis.store import OOMError, Store
from tests.fakeclock import FakeClock


class StoreTTLTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.store = Store(clock=self.clock)
        self.addCleanup(self.store._check_invariants)

    def test_expire_returns_zero_for_missing_key(self):
        """T-TTL-01: EXPIRE on an absent key returns zero."""
        self.assertEqual(self.store.expire("missing", 4), 0)
        self.assertEqual(self.store.ttl("missing"), -2)

    def test_expire_sets_deadline_and_reports_remaining_seconds(self):
        """T-TTL-02: A successful EXPIRE schedules the requested TTL."""
        self.store.set("key", "value")
        self.assertEqual(self.store.expire("key", 4), 1)
        self.assertEqual(self.store.ttl("key"), 4)
        self.clock.advance(2)
        self.assertEqual(self.store.ttl("key"), 2)

    def test_nonpositive_expire_removes_only_live_keys(self):
        """T-TTL-03: Zero and negative seconds immediately remove existing keys."""
        for seconds in (0, -3):
            with self.subTest(seconds=seconds):
                self.store.set("key", "value")
                self.store.expire("key", 10)
                self.assertEqual(self.store.expire("key", seconds), 1)
                self.assertEqual(self.store.expire("key", seconds), 0)
                self.assertEqual(self.store.ttl("key"), -2)
                self.assertEqual(self.store.used_memory, 0)
                self.assertEqual(self.store.evicted_keys, 0)
                self.store._check_invariants()

    def test_ttl_sentinels_and_floor(self):
        """T-TTL-04: TTL returns -2, -1, or the remaining seconds rounded down."""
        self.assertEqual(self.store.ttl("key"), -2)
        self.store.set("key", "value")
        self.assertEqual(self.store.ttl("key"), -1)
        self.store.expire("key", 3)
        self.clock.advance(0.1)
        self.assertEqual(self.store.ttl("key"), 2)
        self.clock.advance(2.5)
        self.assertEqual(self.store.ttl("key"), 0)
        self.assertEqual(self.store.get("key"), "value")

    def test_get_removes_expired_entry_and_reports_missing(self):
        """T-TTL-05: GET purges an expired value from memory and from the LRU list."""
        self.store.set("key", "value")
        self.store.expire("key", 1)
        self.clock.advance(2)
        self.assertIsNone(self.store.get("key"))
        self.assertEqual(self.store._map.size(), 0)
        self.assertEqual(list(self.store._lru), [])
        self.assertEqual(self.store.used_memory, 0)

    def test_exists_ttl_and_delete_each_treat_expired_key_as_missing(self):
        """T-TTL-06: EXISTS and DEL return zero and TTL returns -2 after expiry."""
        for method, expected in ((self.store.exists, 0), (self.store.ttl, -2),
                                 (self.store.delete, 0)):
            with self.subTest(method=method.__name__):
                self.store.set("key", "value")
                self.store.expire("key", 1)
                self.clock.advance(1)
                self.assertEqual(method("key"), expected)
                self.assertEqual(self.store._map.size(), 0)
                self.assertEqual(self.store.used_memory, 0)
                self.store._check_invariants()

    def test_dbsize_keys_and_info_each_purge_expired_keys(self):
        """T-TTL-07: Each aggregate command independently removes due entries."""
        for command in ("dbsize", "keys", "info_memory"):
            with self.subTest(command=command):
                clock = FakeClock()
                store = Store(clock=clock)
                store.set("keep", "ok")
                store.set("due", "value")
                store.expire("due", 1)
                clock.advance(1)
                result = getattr(store, command)()
                if command == "dbsize":
                    self.assertEqual(result, 1)
                elif command == "keys":
                    self.assertEqual(result, ["keep"])
                else:
                    self.assertEqual(result.used_memory, 6)
                self.assertEqual(store.used_memory, 6)
                self.assertEqual(list(store._lru), ["keep"])
                store._check_invariants()

    def test_deadline_is_inclusive(self):
        """T-TTL-08: An entry remains live before its deadline and expires at it."""
        self.store.set("key", "value")
        self.store.expire("key", 1)
        self.clock.advance(0.75)
        self.assertEqual(self.store.exists("key"), 1)
        self.clock.advance(0.25)
        self.assertEqual(self.store.exists("key"), 0)

    def test_overwrite_clears_ttl_and_survives_old_deadline(self):
        """T-TTL-09: SET replaces an expiring value with a persistent value."""
        self.store.set("key", "old")
        self.store.expire("key", 2)
        self.store.set("key", "new")
        self.assertEqual(self.store.ttl("key"), -1)
        self.clock.advance(2)
        self.assertEqual(self.store.get("key"), "new")
        self.assertEqual(self.store.ttl("key"), -1)

    def test_delete_then_reinsert_survives_stale_deadline(self):
        """T-TTL-10: A deadline from a deleted entry cannot remove its replacement."""
        self.store.set("key", "old")
        self.store.expire("key", 2)
        self.assertEqual(self.store.delete("key"), 1)
        self.store.set("key", "new")
        self.clock.advance(2)
        self.assertEqual(self.store.get("key"), "new")
        self.assertEqual(self.store.ttl("key"), -1)

    def test_eviction_then_reinsert_survives_stale_deadline(self):
        """T-TTL-10, T-LRU-07: A deadline from an evicted key cannot remove its replacement."""
        self.store.set_maxmemory(4)
        self.store.set("a", "old")
        self.store.expire("a", 2)
        self.store.set("b", "new")
        self.assertEqual(self.store.exists("a"), 0)
        self.assertEqual(self.store.evicted_keys, 1)
        self.store.set("a", "new")
        self.assertEqual(self.store.evicted_keys, 2)
        self.clock.advance(2)
        self.assertEqual(self.store.get("a"), "new")
        self.assertEqual(self.store.ttl("a"), -1)
        self.assertEqual(self.store.evicted_keys, 2)

    def test_lengthening_ttl_ignores_the_old_earlier_deadline(self):
        """T-TTL-11: Shorter-to-longer EXPIRE keeps the key until the new deadline."""
        self.store.set("key", "value")
        self.store.expire("key", 2)
        self.clock.advance(1)
        self.store.expire("key", 4)
        self.clock.advance(1)
        self.assertEqual(self.store.get("key"), "value")
        self.assertEqual(self.store.ttl("key"), 3)
        self.clock.advance(3)
        self.assertIsNone(self.store.get("key"))

    def test_shortening_ttl_expires_at_the_new_earlier_deadline(self):
        """T-TTL-11: Longer-to-shorter EXPIRE removes the key at the new deadline."""
        self.store.set("key", "value")
        self.store.expire("key", 10)
        self.store.expire("key", 2)
        self.clock.advance(2)
        self.assertIsNone(self.store.get("key"))
        self.store.set("key", "replacement")
        self.clock.advance(8)
        self.assertEqual(self.store.get("key"), "replacement")

    def test_same_deadline_for_one_key_and_multiple_keys(self):
        """T-TTL-12, T-TTL-13: Duplicate deadlines and time ties expire each key once."""
        self.store.set("a", "one")
        self.store.set("b", "two")
        self.store.set("c", "three")
        self.store.expire("a", 3)
        self.store.expire("a", 3)
        self.store.expire("b", 3)
        self.store.expire("c", 5)
        self.clock.advance(3)
        self.assertEqual(self.store.keys(), ["c"])
        self.assertEqual(self.store.used_memory, 6)
        self.assertEqual(self.store.evicted_keys, 0)
        self.store._check_invariants()
        self.clock.advance(2)
        self.assertEqual(self.store.keys(), [])
        self.assertEqual(self.store.used_memory, 0)

    def test_expire_type_errors_at_domain_boundary(self):
        """T-TTL-14: Domain TypeError is covered here; integer parsing belongs to M1.3."""
        self.store.set("key", "value")
        for invalid in ("3", 3.0, True, False, None):
            with self.subTest(seconds=invalid):
                with self.assertRaises(TypeError):
                    self.store.expire("key", invalid)
        self.assertEqual(self.store.ttl("key"), -1)

    def test_set_purges_expired_keys_before_considering_eviction(self):
        """T-TTL-07, T-LRU-07: A due MRU entry frees space without evicting an older key."""
        self.store.set_maxmemory(4)
        self.store.set("a", "x")
        self.store.set("b", "y")
        self.store.expire("b", 1)
        self.clock.advance(1)
        self.store.set("c", "z")
        self.assertEqual(list(self.store._lru), ["c", "a"])
        self.assertEqual(self.store.used_memory, 4)
        self.assertEqual(self.store.evicted_keys, 0)

    def test_lowering_limit_purges_expired_entries_before_considering_eviction(self):
        """T-TTL-07, T-MEM-03: CONFIG can fit after expiry without counting evictions."""
        self.store.set("a", "x")
        self.store.set("b", "y")
        self.store.expire("b", 1)
        self.clock.advance(1)
        self.store.set_maxmemory(2)
        self.assertEqual(list(self.store._lru), ["a"])
        self.assertEqual(self.store.used_memory, 2)
        self.assertEqual(self.store.evicted_keys, 0)

    def test_oom_overwrite_still_removes_already_expired_entry(self):
        """T-TTL-07, T-LRU-08: OOM is reported after the due entry has been purged."""
        self.store.set_maxmemory(2)
        self.store.set("a", "x")
        self.store.expire("a", 1)
        self.clock.advance(1)
        with self.assertRaises(OOMError):
            self.store.set("a", "oversized")
        self.assertEqual(self.store._map.size(), 0)
        self.assertIsNone(self.store.get("a"))
        self.assertEqual(self.store.used_memory, 0)
        self.assertEqual(self.store.evicted_keys, 0)

    def test_many_stale_heap_items_leave_the_current_deadline_intact(self):
        """T-TTL-11, T-TTL-13: Repeated EXPIRE may grow the heap while deadlines stay correct."""
        self.store.set("key", "value")
        for seconds in range(1, 101):
            self.assertEqual(self.store.expire("key", seconds), 1)
        self.store._check_invariants()
        self.clock.advance(99)
        self.assertEqual(self.store.get("key"), "value")
        self.assertEqual(self.store.ttl("key"), 1)
        self.store._check_invariants()
        self.clock.advance(1)
        self.assertEqual(self.store.ttl("key"), -2)
