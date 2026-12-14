import unittest

from mini_redis.store import MemoryInfo, OOMError, Store
from tests.fakeclock import FakeClock


class StoreMemoryTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.store = Store(clock=self.clock)
        self.addCleanup(self.store._check_invariants)

    def test_set_maxmemory_updates_limit(self):
        """T-MEM-01: The configured limit appears in the memory snapshot."""
        self.assertIsNone(self.store.set_maxmemory(30))
        self.assertEqual(self.store.maxmemory, 30)
        self.assertEqual(self.store.info_memory().maxmemory, 30)

    def test_zero_maxmemory_is_unlimited(self):
        """T-MEM-02: Setting maxmemory to zero allows arbitrarily larger values."""
        self.store.set_maxmemory(3)
        self.store.set("a", "x")
        self.store.set_maxmemory(0)
        self.store.set("b", "x" * 1_000)
        self.assertEqual(self.store.dbsize(), 2)
        self.assertEqual(self.store.used_memory, 1_003)
        self.assertEqual(self.store.evicted_keys, 0)

    def test_lowering_maxmemory_evicts_immediately(self):
        """T-MEM-03: Lowering the limit evicts from the LRU end before returning."""
        for key in ("a", "b", "c"):
            self.store.set(key, "x")
        self.store.set_maxmemory(2)
        self.assertEqual(list(self.store._lru), ["c"])
        self.assertEqual(self.store.used_memory, 2)
        self.assertEqual(self.store.evicted_keys, 2)

    def test_maxmemory_validation_at_construction_and_update(self):
        """T-MEM-01: Maxmemory rejects negative integers and non-integer inputs."""
        self.store.set_maxmemory(9)
        self.store.set("a", "value")
        for invalid, error in (
            (-1, ValueError), ("9", TypeError), (9.0, TypeError),
            (True, TypeError), (False, TypeError), (None, TypeError),
        ):
            with self.subTest(maxmemory=invalid):
                with self.assertRaises(error):
                    Store(clock=self.clock, maxmemory=invalid)
                with self.assertRaises(error):
                    self.store.set_maxmemory(invalid)
                self.assertEqual(self.store.maxmemory, 9)
        self.assertEqual(self.store.get("a"), "value")
        self.assertEqual(self.store.evicted_keys, 0)

    def test_info_memory_returns_independent_snapshots_and_read_only_properties(self):
        """T-MEM-04: Snapshots expose all three counters without aliasing the store."""
        self.store.set_maxmemory(2)
        self.store.set("a", "x")
        self.store.set("b", "y")
        before = self.store.info_memory()
        self.assertIsInstance(before, MemoryInfo)
        self.assertEqual((before.used_memory, before.maxmemory, before.evicted_keys), (2, 2, 1))
        self.store.delete("b")
        after = self.store.info_memory()
        self.assertEqual((after.used_memory, after.maxmemory, after.evicted_keys), (0, 2, 1))
        self.assertEqual(before.used_memory, 2)
        for name in ("used_memory", "maxmemory", "evicted_keys"):
            with self.subTest(attribute=name):
                with self.assertRaises(AttributeError):
                    setattr(self.store, name, 42)

    def test_ascii_memory_is_sum_of_key_and_value_bytes(self):
        """T-MEM-05: Memory counts payload bytes across all entries."""
        self.store.set("id", "123")
        self.store.set("other", "v")
        self.assertEqual(self.store.info_memory().used_memory, 11)

    def test_utf8_memory_accounts_for_hangul_and_emoji(self):
        """T-MEM-06: Hangul key and value take 15 bytes and emoji adds 4."""
        self.store.set("이름", "김철수")
        self.assertEqual(self.store.used_memory, 15)
        self.store.set("🙂", "")
        self.assertEqual(self.store.used_memory, 19)

    def test_overwrite_adjusts_only_the_byte_delta(self):
        """T-MEM-07: Adjust memory for long, short, and long values, then DEL."""
        self.store.set("k", "abcdef")
        self.assertEqual(self.store.used_memory, 7)
        self.store.set("k", "x")
        self.assertEqual(self.store.used_memory, 2)
        self.store.set("k", "abcdefgh")
        self.assertEqual(self.store.used_memory, 9)
        self.store.delete("k")
        self.assertEqual(self.store.used_memory, 0)

    def test_lru_order_after_insertion_and_overwrite(self):
        """T-LRU-01, T-LRU-02: New and overwritten keys become MRU."""
        for key in ("a", "b", "c"):
            self.store.set(key, "x")
        self.assertEqual(list(self.store._lru), ["c", "b", "a"])
        self.store.set("a", "y")
        self.assertEqual(list(self.store._lru), ["a", "c", "b"])

    def test_get_hit_changes_eviction_victim(self):
        """T-LRU-03: A GET hit makes the previously oldest key survive eviction."""
        self.store.set_maxmemory(4)
        self.store.set("a", "x")
        self.store.set("b", "x")
        self.assertEqual(self.store.get("a"), "x")
        self.assertEqual(list(self.store._lru), ["a", "b"])
        self.store.set("c", "x")
        self.assertEqual(sorted(self.store.keys()), ["a", "c"])
        self.assertEqual(self.store.evicted_keys, 1)

    def test_get_miss_and_expired_get_preserve_other_keys_order(self):
        """T-LRU-04: GET misses never promote a key, and expired GET removes it."""
        for key in ("a", "expired", "b"):
            self.store.set(key, "x")
        self.store.expire("expired", 1)
        self.assertIsNone(self.store.get("missing"))
        self.assertEqual(list(self.store._lru), ["b", "expired", "a"])
        self.clock.advance(1)
        self.assertIsNone(self.store.get("expired"))
        self.assertEqual(list(self.store._lru), ["b", "a"])
        self.store.set_maxmemory(4)
        self.store.set("c", "x")
        self.assertEqual(sorted(self.store.keys()), ["b", "c"])

    def test_exists_expire_and_ttl_do_not_promote(self):
        """T-LRU-04, D-13: EXISTS, EXPIRE, and TTL leave live-key order unchanged."""
        self.store.set("a", "x")
        self.store.set("b", "y")
        self.assertEqual(self.store.exists("a"), 1)
        self.assertEqual(list(self.store._lru), ["b", "a"])
        self.assertEqual(self.store.expire("a", 3), 1)
        self.assertEqual(list(self.store._lru), ["b", "a"])
        self.assertEqual(self.store.ttl("a"), 3)
        self.assertEqual(list(self.store._lru), ["b", "a"])

    def test_maxmemory_thirty_example(self):
        """T-LRU-05: The Alice, Bob, Charlie example evicts Alice and leaves 22 bytes."""
        self.store.set_maxmemory(30)
        self.store.set("user:1", "Alice")
        self.store.set("user:2", "Bob")
        self.store.set("user:3", "Charlie")
        info = self.store.info_memory()
        self.assertEqual((info.used_memory, info.maxmemory, info.evicted_keys), (22, 30, 1))
        self.assertIsNone(self.store.get("user:1"))
        self.assertEqual(self.store.get("user:2"), "Bob")
        self.assertEqual(self.store.get("user:3"), "Charlie")

    def test_one_set_can_evict_multiple_lru_entries(self):
        """T-LRU-06: A single insertion evicts as many old entries as necessary."""
        self.store.set_maxmemory(9)
        for key in ("a", "b", "c"):
            self.store.set(key, "xx")
        self.store.set("d", "xxxxx")
        self.assertEqual(list(self.store._lru), ["d", "c"])
        self.assertEqual(self.store.used_memory, 9)
        self.assertEqual(self.store.evicted_keys, 2)

    def test_eviction_count_is_cumulative_and_excludes_delete_and_expiry(self):
        """T-LRU-07: Only LRU removals contribute to evicted_keys."""
        self.store.set_maxmemory(4)
        self.store.set("a", "x")
        self.store.set("b", "x")
        self.store.set("c", "x")
        self.assertEqual(self.store.evicted_keys, 1)
        self.store.set("d", "x")
        self.assertEqual(self.store.evicted_keys, 2)
        self.assertEqual(self.store.delete("c"), 1)
        self.assertEqual(self.store.evicted_keys, 2)
        self.store.expire("d", 1)
        self.clock.advance(1)
        self.assertEqual(self.store.dbsize(), 0)
        self.assertEqual(self.store.evicted_keys, 2)

    def test_oversized_new_entry_does_not_evict_or_create_entries(self):
        """T-LRU-08: A new entry that exceeds the limit raises OOMError."""
        self.store.set_maxmemory(4)
        self.store.set("a", "x")
        with self.assertRaises(OOMError):
            self.store.set("too-large", "x")
        self.assertEqual(self.store.keys(), ["a"])
        self.assertEqual(self.store.get("a"), "x")
        self.assertEqual(self.store.used_memory, 2)
        self.assertEqual(self.store.evicted_keys, 0)

    def test_oom_overwrite_preserves_live_entry_and_metadata(self):
        """T-LRU-08: Oversized overwrites preserve contents, TTL, LRU, and counters."""
        self.store.set_maxmemory(8)
        self.store.set("a", "old")
        self.store.set("b", "x")
        self.store.expire("a", 10)
        before = self.store.info_memory()
        order = list(self.store._lru)
        before_ttl = self.store.ttl("a")
        with self.assertRaises(OOMError):
            self.store.set("a", "x" * 8)
        self.assertEqual(self.store.ttl("a"), before_ttl)
        self.assertEqual(list(self.store._lru), order)
        self.assertEqual(self.store.used_memory, before.used_memory)
        self.assertEqual(self.store.evicted_keys, before.evicted_keys)
        self.assertEqual(self.store.get("a"), "old")
        self.assertEqual(self.store.get("b"), "x")

    def test_entry_exactly_at_limit_keeps_only_that_entry(self):
        """T-LRU-09: A payload equal to maxmemory is accepted and can evict all others."""
        self.store.set_maxmemory(6)
        self.store.set("a", "x")
        self.store.set("b", "y")
        self.store.set("c", "12345")
        self.assertEqual(self.store.keys(), ["c"])
        self.assertEqual(self.store.get("c"), "12345")
        self.assertEqual(self.store.used_memory, 6)
        self.assertEqual(self.store.evicted_keys, 2)
