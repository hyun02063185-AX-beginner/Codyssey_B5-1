import random
import unittest

from mini_redis.minheap import MinHeap


class MinHeapTests(unittest.TestCase):
    def setUp(self):
        self.heap = MinHeap()

    def test_push_updates_the_minimum(self):
        """T-HP-01: Push inserts each item and maintains the minimum."""
        for item, expected in ((5, 5), (7, 5), (1, 1), (3, 1)):
            self.assertIsNone(self.heap.push(item))
            self.assertEqual(self.heap.peek(), expected)

    def test_pop_removes_the_minimum_and_returns_none_when_empty(self):
        """T-HP-02: Pop returns the minimum until the heap is empty."""
        self.assertIsNone(self.heap.pop())
        for item in (2, 1, 3):
            self.heap.push(item)
        self.assertEqual([self.heap.pop() for _ in range(3)], [1, 2, 3])
        self.assertIsNone(self.heap.pop())

    def test_peek_keeps_the_item_in_the_heap(self):
        """T-HP-03: Repeated peeks leave the minimum and size unchanged."""
        self.assertIsNone(self.heap.peek())
        self.heap.push(2)
        self.heap.push(1)
        self.assertEqual(self.heap.peek(), 1)
        self.assertEqual(self.heap.peek(), 1)
        self.assertEqual(len(self.heap), 2)
        self.assertEqual(self.heap.pop(), 1)
        self.assertEqual(self.heap.peek(), 2)

    def test_size_tracks_push_and_pop(self):
        """T-HP-04: Both size APIs track the occupied slots."""
        self.assertEqual(self.heap.size(), 0)
        self.assertEqual(len(self.heap), 0)
        self.heap.push(3)
        self.heap.push(3)
        self.assertEqual(self.heap.size(), 2)
        self.assertEqual(len(self.heap), 2)
        self.heap.pop()
        self.assertEqual(self.heap.size(), 1)
        self.heap.pop()
        self.heap.pop()
        self.assertEqual(self.heap.size(), 0)
        self.assertEqual(len(self.heap), 0)

    def test_pop_matches_sorted_order_for_seeded_integers(self):
        """T-HP-05: Pop 1,000 seeded integers in ascending order."""
        rng = random.Random(715)
        items = [rng.randint(-500, 500) for _ in range(1_000)]
        for item in items:
            self.heap.push(item)
        self.assertEqual([self.heap.pop() for _ in items], sorted(items))
        self.assertIsNone(self.heap.peek())

    def test_expiry_tuples_order_by_time_then_key_with_duplicates(self):
        """T-HP-06: Expiry tuples break time ties by key and keep duplicates."""
        items = [(3, "a"), (1, "z"), (2, "b"), (2, "a"), (2, "a"), (1, "a")]
        for item in items:
            self.heap.push(item)
        expected = [(1, "a"), (1, "z"), (2, "a"), (2, "a"), (2, "b"), (3, "a")]
        self.assertEqual([self.heap.pop() for _ in items], expected)

    def test_heap_items_only_need_less_than(self):
        """T-HP-06: Heap operations work for items supporting only `<`."""
        class Item:
            def __init__(self, priority):
                self.priority = priority

            def __lt__(self, other):
                return self.priority < other.priority

        for priority in (2, 4, 1, 1, 3):
            self.heap.push(Item(priority))
        self.assertEqual([self.heap.pop().priority for _ in range(5)], [1, 1, 2, 3, 4])

    def test_full_heap_doubles_capacity_and_never_shrinks(self):
        """T-HP-07: The third push doubles capacity from two to four."""
        heap = MinHeap(capacity=2)
        self.assertEqual(heap.capacity(), 2)
        heap.push(4)
        heap.push(3)
        self.assertEqual(heap.capacity(), 2)
        heap.push(1)
        self.assertEqual(heap.capacity(), 4)
        self.assertEqual([heap.pop() for _ in range(3)], [1, 3, 4])
        self.assertEqual(heap.capacity(), 4)
        self.assertEqual(heap._items, [None] * 4)

    def test_interleaved_operations_keep_heap_order_and_clear_free_slots(self):
        """T-HP-08: Check heap order and cleared slots after every step."""
        rng = random.Random(823)
        heap = MinHeap(capacity=2)
        expected = []
        for step in range(500):
            with self.subTest(step=step):
                if not expected or rng.random() < 0.56:
                    value = rng.randint(-100, 100)
                    heap.push(value)
                    expected.append(value)
                else:
                    value = min(expected)
                    self.assertEqual(heap.pop(), value)
                    expected.remove(value)

                self.assertEqual(heap._size, len(expected))
                self.assertEqual(heap.peek(), min(expected) if expected else None)
                for child in range(1, heap._size):
                    parent = (child - 1) // 2
                    self.assertLessEqual(heap._items[parent], heap._items[child])
                for item in heap._items[heap._size:]:
                    self.assertIsNone(item)

        self.assertEqual([heap.pop() for _ in expected], sorted(expected))
        self.assertIsNone(heap.pop())

    def test_capacity_must_be_a_positive_integer(self):
        """T-HP-07: The minimum capacity is one and need not be a power of two."""
        for invalid in (0, -1, 2.0, "2", True):
            with self.subTest(capacity=invalid):
                with self.assertRaises(ValueError):
                    MinHeap(capacity=invalid)
        self.assertEqual(MinHeap(capacity=3).capacity(), 3)
        heap = MinHeap(capacity=1)
        heap.push(5)
        self.assertEqual(heap.pop(), 5)
        self.assertEqual(heap.capacity(), 1)
