import unittest

from mini_redis.parser import ParseError, tokenize


class ParserTests(unittest.TestCase):
    def test_bare_tokens_and_whitespace(self):
        """T-PAR-01: Split on runs of spaces and tabs and drop trailing CRLF."""
        self.assertEqual(tokenize("  SET\t key   value \t\r\n"), ["SET", "key", "value"])
        for line in ("", "\n", "\r\n", " \t  \r\n"):
            with self.subTest(line=line):
                self.assertEqual(tokenize(line), [])

    def test_quoted_token(self):
        """T-PAR-02: Strip the outer double quotes."""
        self.assertEqual(tokenize('SET key "Alice"'), ["SET", "key", "Alice"])

    def test_quoted_spaces_tabs_and_unicode(self):
        """T-PAR-03: Keep separators and Unicode inside a quoted argument."""
        self.assertEqual(
            tokenize('SET "사용자 이름"\t"  김철수\t🙂 "'), ["SET", "사용자 이름", "  김철수\t🙂 "]
        )

    def test_supported_and_literal_backslash_sequences(self):
        """T-PAR-04: Decode quote and backslash escapes, keeping other slashes."""
        self.assertEqual(tokenize(r'CMD "a\"b" "a\\b" "a\qb"'), ["CMD", 'a"b', "a\\b", r"a\qb"])
        self.assertEqual(tokenize(r'CMD "a\\"'), ["CMD", "a\\"])
        self.assertEqual(tokenize(r"CMD a\b"), ["CMD", r"a\b"])

    def test_unclosed_quotes(self):
        """T-PAR-05: An opening quote requires a matching unescaped quote."""
        for line in ('SET key "Alice', 'SET key "', r'SET key "value\"'):
            with self.subTest(line=line):
                with self.assertRaisesRegex(ParseError, "^unbalanced quotes in request$"):
                    tokenize(line)

    def test_empty_quoted_token(self):
        """T-PAR-06: Quoted empty strings still count as tokens."""
        self.assertEqual(tokenize('SET "" ""'), ["SET", "", ""])
        self.assertEqual(tokenize('""\r\n'), [""])

    def test_misplaced_double_quotes(self):
        """T-PAR-02, T-PAR-05: Reject quotes within or directly after a token."""
        for line in ('SET key ab"c', 'SET key "a"b', 'SET key "a""b"'):
            with self.subTest(line=line):
                with self.assertRaisesRegex(ParseError, "^invalid quoted argument$"):
                    tokenize(line)

    def test_single_quotes_have_no_special_meaning(self):
        """T-PAR-01: Single quotes stay with the bare tokens they touch."""
        self.assertEqual(tokenize("SET key 'two words'"), ["SET", "key", "'two", "words'"])
