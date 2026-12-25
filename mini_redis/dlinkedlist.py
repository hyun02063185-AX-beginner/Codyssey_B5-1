"""A doubly linked list with constant-time node operations."""

from typing import Any, Iterator, Optional


class Node:
    """A data item with O(1) access to its neighbors."""

    __slots__ = ("prev", "next", "data")

    def __init__(self, data: Any) -> None:
        """Create a detached node in O(1)."""
        self.prev: Optional[Node] = None
        self.next: Optional[Node] = None
        self.data = data


class DoublyLinkedList:
    """A sentinel-based list with O(1) insertion, removal, and movement.

    Pass only this list's nodes to its node operations. Membership in another
    list is undetected because nodes carry only prev, next, and data.
    """

    def __init__(self) -> None:
        """Create an empty list with head and tail sentinels in O(1)."""
        self.head = Node(None)
        self.tail = Node(None)
        self.head.next = self.tail
        self.tail.prev = self.head
        self._size = 0

    def _link_after(self, prev_node: Node, node: Node) -> None:
        """Link a detached node immediately after prev_node in O(1)."""
        next_node = prev_node.next
        assert next_node is not None
        node.prev = prev_node
        node.next = next_node
        prev_node.next = node
        next_node.prev = node

    def _unlink(self, node: Node) -> None:
        """Detach a linked data node in O(1)."""
        prev_node = node.prev
        next_node = node.next
        if prev_node is None or next_node is None:
            raise ValueError("Cannot unlink a detached or sentinel node")
        prev_node.next = next_node
        next_node.prev = prev_node
        node.prev = node.next = None

    def insert_front(self, data: Any) -> Node:
        """Insert and return a new front node in O(1)."""
        node = Node(data)
        self._link_after(self.head, node)
        self._size += 1
        return node

    def insert_back(self, data: Any) -> Node:
        """Insert and return a new back node in O(1)."""
        node = Node(data)
        last = self.tail.prev
        assert last is not None
        self._link_after(last, node)
        self._size += 1
        return node

    def remove_front(self) -> Any:
        """Remove and return the front value, or None if empty, in O(1)."""
        first = self.head.next
        assert first is not None
        if first is self.tail:
            return None
        return self.remove_node(first)

    def remove_back(self) -> Any:
        """Remove and return the back value, or None if empty, in O(1)."""
        last = self.tail.prev
        assert last is not None
        if last is self.head:
            return None
        return self.remove_node(last)

    def remove_node(self, node: Node) -> Any:
        """Detach a data node and return its value in O(1).

        Raise ValueError for detached and sentinel nodes.
        """
        self._unlink(node)
        self._size -= 1
        return node.data

    def move_to_front(self, node: Node) -> None:
        """Move a linked data node to the front in O(1).

        Raise ValueError for detached and sentinel nodes.
        """
        if (
            node is self.head.next
            and node.prev is self.head
            and node.next is not None
        ):
            return
        self._unlink(node)
        self._link_after(self.head, node)

    def __len__(self) -> int:
        """Return the number of data nodes in O(1)."""
        return self._size

    def __iter__(self) -> Iterator[Any]:
        """Yield data from front to back in O(n) total time."""
        for node in self.iter_nodes():
            yield node.data

    def iter_nodes(self) -> Iterator[Node]:
        """Yield data nodes from front to back in O(n) total time."""
        node = self.head.next
        while node is not self.tail:
            assert node is not None
            yield node
            node = node.next

    def peek_front(self) -> Any:
        """Return the front value, or None if empty, in O(1)."""
        first = self.head.next
        assert first is not None
        return first.data

    def peek_back(self) -> Any:
        """Return the back value, or None if empty, in O(1)."""
        last = self.tail.prev
        assert last is not None
        return last.data
