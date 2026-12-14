import unittest

from mini_redis import resp
from mini_redis.store import MemoryInfo


class RespTests(unittest.TestCase):
    def test_simple_formatters(self):
        """T-CLI-01: Format success, missing values, integers, and errors."""
        self.assertEqual(resp.ok(), "OK")
        self.assertEqual(resp.nil(), "(nil)")
        self.assertEqual(resp.integer(0), "(integer) 0")
        self.assertEqual(resp.integer(-2), "(integer) -2")
        self.assertEqual(resp.error("ERR message"), "(error) ERR message")
        self.assertEqual(resp.empty(), "")

    def test_bulk_escapes_backslashes_quotes_and_line_controls(self):
        """T-CLI-01, T-ST-03: Bulk output escapes display controls and retains Unicode."""
        value = 'a\\b"c\n\r\t김철수🙂'
        self.assertEqual(resp.bulk(value), r'"a\\b\"c\n\r\t김철수🙂"')
        self.assertEqual(resp.bulk(""), '""')

    def test_numbered_and_empty_arrays(self):
        """T-CLI-01, T-ST-08, T-ST-09: Render zero or more numbered bulk strings."""
        self.assertEqual(resp.array([]), "(empty array)")
        self.assertEqual(resp.array(["one", "", 'two\n"']), '1. "one"\n2. ""\n3. "two\\n\\""')

    def test_memory_info(self):
        """T-CLI-01, T-MEM-04: Render all three memory counters in order."""
        self.assertEqual(
            resp.info_memory(MemoryInfo(22, 30, 1)),
            "used_memory:22\nmaxmemory:30\nevicted_keys:1",
        )
