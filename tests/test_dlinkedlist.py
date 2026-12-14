import ast
from pathlib import Path
import unittest
from unittest.mock import patch

from mini_redis.dlinkedlist import DoublyLinkedList, Node


class DoublyLinkedListTests(unittest.TestCase):
    def setUp(self):
        self.linked = DoublyLinkedList()

    def test_node_fields(self):
        """T-DL-01: Nodes have three slots and start detached."""
        data = object()
        node = Node(data)
        self.assertEqual(set(Node.__slots__), {"prev", "next", "data"})
        self.assertIsNone(node.prev)
        self.assertIsNone(node.next)
        self.assertIs(node.data, data)

    def test_insert_front(self):
        """T-DL-02: Front insertion returns the new node and updates order."""
        first = self.linked.insert_front("first")
        newest = self.linked.insert_front("newest")
        self.assertIsInstance(newest, Node)
        self.assertIs(self.linked.head.next, newest)
        self.assertIs(newest.next, first)
        self.assertEqual(list(self.linked), ["newest", "first"])
        self.assertEqual(self.linked.peek_front(), "newest")
        self.assertEqual(len(self.linked), 2)

    def test_insert_back(self):
        """T-DL-03: Back insertion returns the new node and updates order."""
        first = self.linked.insert_back("first")
        newest = self.linked.insert_back("newest")
        self.assertIsInstance(newest, Node)
        self.assertIs(self.linked.tail.prev, newest)
        self.assertIs(newest.prev, first)
        self.assertEqual(list(self.linked), ["first", "newest"])
        self.assertEqual(self.linked.peek_back(), "newest")
        self.assertEqual(len(self.linked), 2)

    def test_remove_front_and_back(self):
        """T-DL-04: Remove from both ends, including singleton and empty lists."""
        for remove_only in (self.linked.remove_front, self.linked.remove_back):
            with self.subTest(remove_only=remove_only.__name__):
                front = self.linked.insert_back("front")
                middle = self.linked.insert_back("middle")
                back = self.linked.insert_back("back")
                self.assertEqual(self.linked.remove_front(), "front")
                self.assertEqual(len(self.linked), 2)
                self.assertEqual(self.linked.remove_back(), "back")
                self.assertEqual(len(self.linked), 1)
                self.assertEqual(remove_only(), "middle")
                for node in (front, middle, back):
                    self.assertIsNone(node.prev)
                    self.assertIsNone(node.next)
                self.assertIsNone(self.linked.remove_front())
                self.assertIsNone(self.linked.remove_back())
                self.assertIsNone(self.linked.peek_front())
                self.assertIsNone(self.linked.peek_back())
                self.assertEqual(len(self.linked), 0)

    def test_remove_node_at_every_position(self):
        """T-DL-05: Remove middle, first, last, and only nodes by reference."""
        first, middle, penultimate, last = [self.linked.insert_back(i) for i in range(4)]
        for node, expected in (
            (middle, [0, 2, 3]),
            (first, [2, 3]),
            (last, [2]),
            (penultimate, []),
        ):
            with self.subTest(node=node.data):
                self.assertEqual(self.linked.remove_node(node), node.data)
                self.assertIsNone(node.prev)
                self.assertIsNone(node.next)
                self.assertEqual(list(self.linked), expected)
                self.assertEqual(len(self.linked), len(expected))
        self.assertIs(self.linked.head.next, self.linked.tail)
        self.assertIs(self.linked.tail.prev, self.linked.head)

    def test_reject_detached_nodes_and_sentinels(self):
        """T-DL-06: Removal and movement reject detached nodes and sentinels."""
        removed = self.linked.insert_back("removed")
        self.linked.remove_node(removed)
        for size in (0, 1):
            if size:
                self.linked.insert_back("kept")
            for node in (removed, Node("new"), self.linked.head, self.linked.tail):
                for operation in (self.linked.remove_node, self.linked.move_to_front):
                    with self.subTest(size=size, node=node, operation=operation.__name__):
                        with self.assertRaises(ValueError):
                            operation(node)
            self.assertEqual(len(self.linked), size)
            self.assertEqual(list(self.linked), ["kept"] if size else [])

    def test_move_middle_last_and_first_to_front(self):
        """T-DL-07: Movement preserves node identity and list size."""
        first, middle, last = [self.linked.insert_back(i) for i in range(3)]
        for node, expected in (
            (middle, [middle, first, last]),
            (last, [last, middle, first]),
            (last, [last, middle, first]),
        ):
            with self.subTest(node=node.data):
                self.assertIsNone(self.linked.move_to_front(node))
                self.assertEqual(list(self.linked.iter_nodes()), expected)
                self.assertEqual(len(self.linked), 3)

    def test_forward_and_backward_links(self):
        """T-DL-08: Backward traversal reverses forward traversal after edits."""
        front = self.linked.insert_front("front")
        self.linked.insert_back("back")
        recent = self.linked.insert_front("recent")
        self.linked.move_to_front(front)
        self.linked.remove_node(recent)

        forward = list(self.linked.iter_nodes())
        backward = []
        node = self.linked.tail.prev
        for _ in range(len(forward)):
            backward.append(node)
            node = node.prev
        self.assertIs(node, self.linked.head)
        self.assertEqual(backward, forward[::-1])
        self.assertEqual([node.data for node in forward], ["front", "back"])

    def test_required_methods_have_no_loops(self):
        """T-DL-09: The six mutators contain no loops or traversal calls."""
        source = Path(__file__).resolve().parents[1] / "mini_redis" / "dlinkedlist.py"
        tree = ast.parse(source.read_text(encoding="utf-8"))
        linked_class = next(
            node for node in tree.body
            if isinstance(node, ast.ClassDef) and node.name == "DoublyLinkedList"
        )
        methods = {
            node.name: node for node in linked_class.body if isinstance(node, ast.FunctionDef)
        }
        for name in (
            "insert_front", "insert_back", "remove_front", "remove_back",
            "remove_node", "move_to_front",
        ):
            with self.subTest(method=name):
                for node in ast.walk(methods[name]):
                    self.assertNotIsInstance(node, (ast.For, ast.While, ast.comprehension))
                    if isinstance(node, ast.Call):
                        self.assertNotIn(
                            getattr(node.func, "attr", None), ("__iter__", "iter_nodes")
                        )

    def test_required_methods_succeed_with_traversal_disabled(self):
        """T-DL-09: All six mutators work on 10,000 nodes with traversal disabled."""
        for value in range(10_000):
            self.linked.insert_back(value)

        blocked = AssertionError("A constant-time operation attempted traversal")
        with patch.object(DoublyLinkedList, "__iter__", side_effect=blocked), \
                patch.object(self.linked, "iter_nodes", side_effect=blocked):
            front = self.linked.insert_front("front")
            back = self.linked.insert_back("back")
            self.linked.move_to_front(back)
            self.assertEqual(self.linked.remove_front(), "back")
            self.assertEqual(self.linked.remove_back(), 9_999)
            self.assertEqual(self.linked.remove_node(front), "front")

        self.assertEqual(len(self.linked), 9_999)
