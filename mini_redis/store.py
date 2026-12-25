"""In-memory string storage with LRU eviction and lazy TTL cleanup."""

import math
import time
from typing import Callable, List, Optional

from .dlinkedlist import DoublyLinkedList, Node
from .hashmap import HashMap
from .minheap import MinHeap


class OOMError(Exception):
    """A single entry exceeds maxmemory, leaving live data unchanged."""


class MemoryInfo:
    """A snapshot of the store's byte usage, limit, and eviction count."""

    __slots__ = ("used_memory", "maxmemory", "evicted_keys")

    def __init__(self, used_memory: int, maxmemory: int, evicted_keys: int) -> None:
        """Capture the three memory counters."""
        self.used_memory = used_memory
        self.maxmemory = maxmemory
        self.evicted_keys = evicted_keys


class Entry:
    """A value and its links to the store's memory, LRU, and TTL state."""

    __slots__ = ("key", "value", "nbytes", "expire_at", "lru_node")

    def __init__(self, key: str, value: str, nbytes: int) -> None:
        """Create an entry with no expiration or LRU node yet."""
        self.key = key
        self.value = value
        self.nbytes = nbytes
        self.expire_at: Optional[float] = None
        self.lru_node: Optional[Node] = None


class Store:
    """Store string values, tracking payload bytes and recent use."""

    def __init__(
        self, clock: Callable[[], float] = time.monotonic, maxmemory: int = 0
    ) -> None:
        """Create an empty store with an injectable clock and byte limit."""
        self._validate_maxmemory(maxmemory)
        self._map = HashMap()
        self._lru = DoublyLinkedList()
        self._heap = MinHeap()
        self._used_memory = 0
        self._maxmemory = maxmemory
        self._evicted_keys = 0
        self._clock = clock
        self._last_now: Optional[float] = None

    @property
    def used_memory(self) -> int:
        """Return the currently accounted UTF-8 payload bytes."""
        return self._used_memory

    @property
    def maxmemory(self) -> int:
        """Return the byte limit, with zero representing unlimited storage."""
        return self._maxmemory

    @property
    def evicted_keys(self) -> int:
        """Return the cumulative number of entries evicted by the byte limit."""
        return self._evicted_keys

    def set(self, key: str, value: str) -> None:
        """Store a value, clearing any previous TTL and marking the key MRU."""
        now = self._clock()
        self._purge_expired(now)
        entry = self._expire_if_needed(key, now)
        if not isinstance(value, str):
            raise TypeError("Value must be a string")
        nbytes = self._entry_nbytes(key, value)
        if self._maxmemory > 0 and nbytes > self._maxmemory:
            raise OOMError("Entry exceeds maxmemory")

        if entry is None:
            entry = Entry(key, value, nbytes)
            entry.lru_node = self._lru.insert_front(key)
            self._map.put(key, entry)
            self._used_memory += nbytes
        else:
            self._used_memory += nbytes - entry.nbytes
            entry.value = value
            entry.nbytes = nbytes
            entry.expire_at = None
            assert entry.lru_node is not None
            self._lru.move_to_front(entry.lru_node)
        self._evict_until_fit()

    def get(self, key: str) -> Optional[str]:
        """Return a live value and mark it MRU, or return None for a missing key."""
        now = self._clock()
        self._purge_expired(now)
        entry = self._expire_if_needed(key, now)
        if entry is None:
            return None
        assert entry.lru_node is not None
        self._lru.move_to_front(entry.lru_node)
        return entry.value

    def delete(self, key: str) -> int:
        """Remove a live key and return 1, or return 0 when it is missing."""
        now = self._clock()
        self._purge_expired(now)
        entry = self._expire_if_needed(key, now)
        if entry is None:
            return 0
        self._remove_entry(entry)
        return 1

    def exists(self, key: str) -> int:
        """Return 1 for a live key or 0 for a missing key."""
        now = self._clock()
        self._purge_expired(now)
        return int(self._expire_if_needed(key, now) is not None)

    def dbsize(self) -> int:
        """Return the number of live entries."""
        now = self._clock()
        self._purge_expired(now)
        return self._map.size()

    def keys(self) -> List[str]:
        """Return a list of live keys in unspecified order."""
        now = self._clock()
        self._purge_expired(now)
        return self._map.keys()

    def expire(self, key: str, seconds: int) -> int:
        """Set a live key's TTL or remove it immediately when seconds is nonpositive."""
        now = self._clock()
        self._purge_expired(now)
        if not isinstance(seconds, int) or isinstance(seconds, bool):
            raise TypeError("Seconds must be an integer")
        entry = self._expire_if_needed(key, now)
        if entry is None:
            return 0
        if seconds <= 0:
            self._remove_entry(entry)
        else:
            expire_at = now + seconds
            self._heap.push((expire_at, key))
            entry.expire_at = expire_at
        return 1

    def ttl(self, key: str) -> int:
        """Return remaining whole seconds, -1 for no TTL, or -2 for no key."""
        now = self._clock()
        self._purge_expired(now)
        entry = self._expire_if_needed(key, now)
        if entry is None:
            return -2
        if entry.expire_at is None:
            return -1
        return max(0, math.floor(entry.expire_at - now))

    def set_maxmemory(self, maxmemory: int) -> None:
        """Set the byte limit and evict least recently used entries until it fits."""
        now = self._clock()
        self._validate_maxmemory(maxmemory)
        self._purge_expired(now)
        self._maxmemory = maxmemory
        self._evict_until_fit()

    def info_memory(self) -> MemoryInfo:
        """Return a snapshot of the counters after cleaning up expired keys."""
        now = self._clock()
        self._purge_expired(now)
        return MemoryInfo(self._used_memory, self._maxmemory, self._evicted_keys)

    @staticmethod
    def _validate_maxmemory(maxmemory: int) -> None:
        """Require a nonnegative integer byte limit, excluding booleans."""
        if not isinstance(maxmemory, int) or isinstance(maxmemory, bool):
            raise TypeError("Maxmemory must be an integer")
        if maxmemory < 0:
            raise ValueError("Maxmemory must be nonnegative")

    @staticmethod
    def _entry_nbytes(key: str, value: str) -> int:
        """Count the UTF-8 payload bytes of one key and value."""
        return len(key.encode("utf-8")) + len(value.encode("utf-8"))

    def _remove_entry(self, entry: Entry) -> None:
        """Remove an entry's map record, LRU node, and accounted bytes."""
        node = entry.lru_node
        assert node is not None
        self._map.remove(entry.key)
        self._lru.remove_node(node)
        self._used_memory -= entry.nbytes
        entry.lru_node = None

    @staticmethod
    def _is_expired(entry: Entry, now: float) -> bool:
        """Return whether the entry's deadline has been reached."""
        return entry.expire_at is not None and entry.expire_at <= now

    def _expire_if_needed(self, key: str, now: float) -> Optional[Entry]:
        """Return a live entry, removing it first if its deadline has passed."""
        entry = self._map.get(key)
        if entry is not None and self._is_expired(entry, now):
            self._remove_entry(entry)
            return None
        return entry

    def _purge_expired(self, now: float) -> None:
        """Pop due heap items, removing entries whose deadlines still match."""
        next_item = self._heap.peek()
        while next_item is not None and next_item[0] <= now:
            expire_at, key = self._heap.pop()
            entry = self._map.get(key)
            if entry is not None and entry.expire_at == expire_at:
                self._remove_entry(entry)
            next_item = self._heap.peek()
        self._last_now = now

    def _evict_until_fit(self) -> None:
        """Evict from the LRU end while a positive byte limit is exceeded."""
        while self._maxmemory > 0 and self._used_memory > self._maxmemory and len(self._lru) > 0:
            entry = self._map.get(self._lru.peek_back())
            assert entry is not None
            self._remove_entry(entry)
            self._evicted_keys += 1

    def _check_invariants(self) -> None:
        """Assert map, LRU, byte accounting, and TTL consistency in a test-only scan."""
        assert self._map.size() == len(self._lru), "Map and LRU sizes differ"
        total_nbytes = 0
        node_count = 0
        for node in self._lru.iter_nodes():
            key = node.data
            entry = self._map.get(key)
            assert entry is not None and entry.key == key, "LRU key missing from map"
            # A unique node for each mapped entry plus equal counts covers both sides.
            assert entry.lru_node is node, "Entry points at a different LRU node"
            assert entry.nbytes == self._entry_nbytes(key, entry.value), "Incorrect entry size"
            node_count += 1
            total_nbytes += entry.nbytes
            if entry.expire_at is not None:
                assert any(
                    self._heap._items[index] == (entry.expire_at, key)
                    for index in range(self._heap.size())
                ), "Live deadline missing from heap"
            if self._last_now is not None:
                assert not self._is_expired(entry, self._last_now), "Expired entry still live"
        assert node_count == self._map.size(), "Map key missing from LRU"
        assert self._used_memory == total_nbytes, "Incorrect used_memory"
        assert self._maxmemory == 0 or self._used_memory <= self._maxmemory, "Maxmemory exceeded"
