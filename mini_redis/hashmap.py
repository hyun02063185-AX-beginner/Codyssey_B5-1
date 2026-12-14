"""A string-keyed hash map with doubly linked bucket chains."""

from typing import Any, Callable, List, Optional, cast

from .dlinkedlist import DoublyLinkedList, Node


def fnv1a_64(key: str) -> int:
    """Hash a string in O(b) time for b UTF-8 bytes."""
    if not isinstance(key, str):
        raise TypeError("Hash keys must be strings")
    data = key.encode("utf-8")
    h = 0xCBF29CE484222325
    for byte in data:
        h ^= byte
        h = (h * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h


class _Pair:
    """A bucket entry with O(1) access to its key and value."""

    __slots__ = ("key", "value")

    def __init__(self, key: str, value: Any) -> None:
        """Store a key and value in O(1)."""
        self.key = key
        self.value = value


class HashMap:
    """A hash map with average O(1) put, get, remove, and contains.

    With constant-time hashing and comparison, all keys colliding yields O(n)
    worst-case lookups and updates. A resize costs O(n) at the growth threshold
    and adds O(1) amortized work per insertion.
    """

    def __init__(
        self, capacity: int = 8, hash_fn: Optional[Callable[[str], int]] = None
    ) -> None:
        """Allocate the bucket array in O(capacity) time."""
        if (
            not isinstance(capacity, int)
            or isinstance(capacity, bool)
            or capacity < 1
            or capacity & (capacity - 1)
        ):
            raise ValueError("Capacity must be a positive power of two")
        self._buckets: List[Optional[DoublyLinkedList]] = [None] * capacity
        self._hash_fn = fnv1a_64 if hash_fn is None else hash_fn
        self._size = 0

    def _bucket_index(self, key: str) -> int:
        """Compute the bucket index with one hash call."""
        return self._hash_fn(key) & (self.capacity() - 1)

    @staticmethod
    def _find_node(chain: Optional[DoublyLinkedList], key: str) -> Optional[Node]:
        """Find a matching node in O(chain length + 1) time."""
        if chain is not None:
            for node in chain.iter_nodes():
                if node.data.key == key:
                    return node
        return None

    def put(self, key: str, value: Any) -> None:
        """Store a value in O(1) average amortized time for fixed-size keys."""
        index = self._bucket_index(key)
        chain = self._buckets[index]
        node = self._find_node(chain, key)
        if node is not None:
            node.data.value = value
            return

        if chain is None:
            chain = DoublyLinkedList()
            self._buckets[index] = chain
        chain.insert_back(_Pair(key, value))
        self._size += 1
        if self.load_factor() > 0.75:
            self._resize(self.capacity() * 2)

    def get(self, key: str, default: Any = None) -> Any:
        """Return the value or default in O(1) average time for fixed-size keys."""
        node = self._find_node(self._buckets[self._bucket_index(key)], key)
        if node is None:
            return default
        return node.data.value

    def contains(self, key: str) -> bool:
        """Check key membership in O(1) average time for fixed-size keys."""
        return self._find_node(self._buckets[self._bucket_index(key)], key) is not None

    def remove(self, key: str) -> bool:
        """Remove a key if present in O(1) average time for fixed-size keys."""
        index = self._bucket_index(key)
        chain = self._buckets[index]
        node = self._find_node(chain, key)
        if node is None:
            return False
        assert chain is not None
        chain.remove_node(node)
        self._size -= 1
        if not chain:
            self._buckets[index] = None
        return True

    def keys(self) -> List[str]:
        """Return a snapshot of keys in O(capacity + size) time."""
        keys: List[Optional[str]] = [None] * self._size
        index = 0
        for chain in self._buckets:
            if chain is not None:
                for pair in chain:
                    keys[index] = pair.key
                    index += 1
        return cast(List[str], keys)

    def size(self) -> int:
        """Return the number of entries in O(1)."""
        return self._size

    def capacity(self) -> int:
        """Return the number of buckets in O(1)."""
        return len(self._buckets)

    def load_factor(self) -> float:
        """Return the ratio of entries to buckets in O(1)."""
        return self._size / self.capacity()

    def __len__(self) -> int:
        """Return the number of entries in O(1)."""
        return self.size()

    def __contains__(self, key: str) -> bool:
        """Support `in` in O(1) average time for fixed-size keys."""
        return self.contains(key)

    def _resize(self, new_capacity: int) -> None:
        """Rehash all entries into twice as many buckets in O(n) at the threshold."""
        buckets: List[Optional[DoublyLinkedList]] = [None] * new_capacity
        mask = new_capacity - 1
        for chain in self._buckets:
            if chain is not None:
                for pair in chain:
                    index = self._hash_fn(pair.key) & mask
                    target = buckets[index]
                    if target is None:
                        target = DoublyLinkedList()
                        buckets[index] = target
                    target.insert_back(pair)
        self._buckets = buckets
