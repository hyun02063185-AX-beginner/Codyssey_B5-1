import os
from pathlib import Path
import subprocess
import sys
import unittest

from mini_redis.hashmap import HashMap, fnv1a_64


class HashMapTests(unittest.TestCase):
    def setUp(self):
        self.table = HashMap()

    def test_put_overwrites_without_adding_an_entry(self):
        """T-HM-01: Put inserts new keys and updates existing values."""
        self.assertIsNone(self.table.put("key", 1))
        self.assertEqual(self.table.get("key"), 1)
        self.assertIsNone(self.table.put("key", 2))
        self.assertEqual(self.table.get("key"), 2)
        self.assertEqual(self.table.size(), 1)

    def test_get_defaults_and_none_values(self):
        """T-HM-02: Missing keys return the default and None values are retained."""
        self.table.put("stored", None)
        fallback = object()
        self.assertIsNone(self.table.get("stored", fallback))
        self.assertIsNone(self.table.get("missing"))
        self.assertIs(self.table.get("missing", fallback), fallback)

    def test_remove_reports_whether_an_entry_existed(self):
        """T-HM-03: Removal reports success once and leaves the key absent."""
        self.assertFalse(self.table.remove("key"))
        self.table.put("key", 1)
        self.assertTrue(self.table.remove("key"))
        self.assertFalse(self.table.remove("key"))
        self.assertIsNone(self.table.get("key"))

    def test_membership_distinguishes_none_from_missing(self):
        """T-HM-04: contains and in agree even for stored None values."""
        self.table.put("stored", None)
        self.assertTrue(self.table.contains("stored"))
        self.assertIn("stored", self.table)
        self.assertFalse(self.table.contains("missing"))
        self.assertNotIn("missing", self.table)

    def test_keys_returns_a_snapshot(self):
        """T-HM-05: Keys are returned once each and independent of later updates."""
        self.assertEqual(self.table.keys(), [])
        self.table.put("first", 1)
        self.table.put("second", 2)
        keys = self.table.keys()
        self.table.remove("first")
        self.assertCountEqual(keys, ["first", "second"])
        self.assertEqual(self.table.keys(), ["second"])

    def test_size_tracks_entries(self):
        """T-HM-06: Both size APIs track insertion, update, and removal."""
        self.assertEqual(self.table.size(), 0)
        self.assertEqual(len(self.table), 0)
        self.table.put("first", 1)
        self.table.put("second", 2)
        self.table.put("first", 3)
        self.assertEqual(self.table.size(), 2)
        self.assertEqual(len(self.table), 2)
        self.table.remove("second")
        self.assertEqual(self.table.size(), 1)
        self.assertEqual(len(self.table), 1)

    def test_fnv1a_vectors_utf8_and_type_check(self):
        """T-HM-07: Check reference vectors and manual hashing of UTF-8 bytes."""
        self.assertEqual(fnv1a_64(""), 0xCBF29CE484222325)
        self.assertEqual(fnv1a_64("a"), 0xAF63DC4C8601EC8C)
        key = "이름"
        expected = 14695981039346656037
        for byte in key.encode("utf-8"):
            expected = ((expected ^ byte) * 1099511628211) % (2 ** 64)
        self.assertEqual(fnv1a_64(key), expected)
        for invalid in (None, 1, b"a"):
            with self.subTest(key=invalid):
                with self.assertRaises(TypeError):
                    fnv1a_64(invalid)

    def test_fnv1a_is_deterministic_across_processes(self):
        """T-HM-07: Changing Python's hash seed leaves our hash unchanged."""
        script = "from mini_redis.hashmap import fnv1a_64; print(fnv1a_64('key'))"
        expected = str(fnv1a_64("key"))
        for seed in ("1", "2"):
            with self.subTest(seed=seed):
                env = os.environ.copy()
                env["PYTHONHASHSEED"] = seed
                actual = subprocess.check_output(
                    [sys.executable, "-c", script],
                    cwd=Path(__file__).resolve().parents[1],
                    env=env,
                    text=True,
                    timeout=10,
                )
                self.assertEqual(actual.strip(), expected)

    def test_forced_collisions_keep_all_keys_distinct(self):
        """T-HM-08: Insert, update, and remove 100 keys in the same chain."""
        table = HashMap(hash_fn=lambda key: 0)
        keys = [str(i) for i in range(100)]
        for index, key in enumerate(keys):
            table.put(key, index)
        for index, key in enumerate(keys):
            self.assertEqual(table.get(key), index)
            table.put(key, -index)
        self.assertEqual(len(table), 100)

        middle = keys[50]
        self.assertTrue(table.remove(middle))
        self.assertFalse(table.contains(middle))
        for index, key in enumerate(keys):
            if key != middle:
                self.assertEqual(table.get(key), -index)
        self.assertEqual(len(table), 99)
        for key in keys:
            self.assertEqual(table.remove(key), key != middle)
        self.assertEqual(len(table), 0)
        self.assertEqual(table.keys(), [])

    def test_natural_collision_at_default_capacity(self):
        """T-HM-08: Two FNV-1a keys sharing a bucket remain distinct."""
        first_keys = {}
        for index in range(9):
            key = str(index)
            bucket = fnv1a_64(key) & 7
            if bucket in first_keys:
                other = first_keys[bucket]
                break
            first_keys[bucket] = key
        else:
            self.fail("Nine distinct keys must share one of eight buckets")

        self.table.put(key, "one")
        self.table.put(other, "two")
        self.assertEqual(self.table.get(key), "one")
        self.assertEqual(self.table.get(other), "two")
        self.assertTrue(self.table.remove(key))
        self.assertEqual(self.table.get(other), "two")

    def test_resize_requires_crossing_three_quarters(self):
        """T-HM-09: Six entries fit in eight buckets and the seventh doubles it."""
        for index in range(6):
            self.table.put(str(index), index)
        self.assertEqual(self.table.capacity(), 8)
        self.assertEqual(self.table.load_factor(), 0.75)
        self.table.put("0", "updated")
        self.assertEqual(self.table.capacity(), 8)
        self.assertEqual(self.table.size(), 6)
        self.table.put("6", 6)
        self.assertEqual(self.table.capacity(), 16)
        self.assertEqual(self.table.load_factor(), 7 / 16)
        self.assertEqual(self.table.get("0"), "updated")

    def test_rehash_preserves_all_entries_and_removal_never_shrinks(self):
        """T-HM-10: All 1,000 entries survive growth and can then be removed."""
        keys = [f"key:{index}" for index in range(1_000)]
        for index, key in enumerate(keys):
            self.table.put(key, index)
            self.assertLessEqual(self.table.load_factor(), 0.75)
        capacity = self.table.capacity()
        self.assertGreater(capacity, 8)
        self.assertEqual(capacity & (capacity - 1), 0)
        self.assertEqual(self.table.size(), 1_000)
        self.assertCountEqual(self.table.keys(), keys)
        for index, key in enumerate(keys):
            self.assertEqual(self.table.get(key), index)
        for key in keys:
            self.assertTrue(self.table.remove(key))
            self.assertEqual(self.table.capacity(), capacity)
        self.assertEqual(self.table.size(), 0)

    def test_multibyte_keys_round_trip(self):
        """T-HM-01–05: Korean strings and emoji work as ordinary keys."""
        keys = ["이름", "사용자:김철수", "🙂"]
        for index, key in enumerate(keys):
            self.table.put(key, index)
        self.assertCountEqual(self.table.keys(), keys)
        for index, key in enumerate(keys):
            self.assertEqual(self.table.get(key), index)
            self.assertTrue(self.table.remove(key))
            self.assertNotIn(key, self.table)

    def test_capacity_must_be_a_positive_integer_power_of_two(self):
        """T-HM-09: Capacity one is valid and grows on its first insert."""
        for invalid in (0, -2, 3, 8.0, "8", True):
            with self.subTest(capacity=invalid):
                with self.assertRaises(ValueError):
                    HashMap(capacity=invalid)
        table = HashMap(capacity=1)
        self.assertEqual(table.capacity(), 1)
        table.put("first", 1)
        self.assertEqual(table.capacity(), 2)
        self.assertEqual(table.get("first"), 1)
