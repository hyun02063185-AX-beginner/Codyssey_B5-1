"""A binary min-heap backed by a fixed-length array."""

from typing import Any, List


class MinHeap:
    """A min-heap with O(1) peek and amortized O(log n) push and pop."""

    def __init__(self, capacity: int = 8) -> None:
        """Allocate an empty heap array in O(capacity) time."""
        if not isinstance(capacity, int) or isinstance(capacity, bool) or capacity < 1:
            raise ValueError("Capacity must be a positive integer")
        self._items: List[Any] = [None] * capacity
        self._size = 0

    def push(self, item: Any) -> None:
        """Insert a comparable item in amortized O(log n) time."""
        if self._size == self.capacity():
            self._grow()
        index = self._size
        self._items[index] = item
        self._size += 1
        self._heapify_up(index)

    def pop(self) -> Any:
        """Remove and return the minimum in O(log n), or None if empty."""
        if self._size == 0:
            return None
        minimum = self._items[0]
        last = self._size - 1
        self._items[0] = self._items[last]
        self._items[last] = None
        self._size -= 1
        self._heapify_down(0)
        return minimum

    def peek(self) -> Any:
        """Return the minimum, or None if empty, in O(1)."""
        return self._items[0] if self._size else None

    def size(self) -> int:
        """Return the number of items in O(1)."""
        return self._size

    def capacity(self) -> int:
        """Return the number of array slots in O(1)."""
        return len(self._items)

    def __len__(self) -> int:
        """Return the number of items in O(1)."""
        return self.size()

    def _grow(self) -> None:
        """Double the full array's capacity and copy its items in O(n)."""
        items: List[Any] = [None] * (2 * self.capacity())
        for index in range(self._size):
            items[index] = self._items[index]
        self._items = items

    def _heapify_up(self, index: int) -> None:
        """Restore heap order toward the root in O(log n)."""
        items = self._items
        while index > 0:
            parent = (index - 1) // 2
            if not items[index] < items[parent]:
                break
            items[index], items[parent] = items[parent], items[index]
            index = parent

    def _heapify_down(self, index: int) -> None:
        """Restore heap order toward the leaves in O(log n)."""
        items = self._items
        left = 2 * index + 1
        while left < self._size:
            right = left + 1
            smaller = left
            if right < self._size and items[right] < items[left]:
                smaller = right
            if not items[smaller] < items[index]:
                break
            items[index], items[smaller] = items[smaller], items[index]
            index = smaller
            left = 2 * index + 1
