"""Tokenize Mini Redis command lines and quoted arguments."""

from typing import List, Optional, Tuple, cast


_SEPARATORS = " \t"


class ParseError(Exception):
    """A quoted argument is malformed or unterminated."""


def tokenize(line: str) -> List[str]:
    """Split a line into tokens, decoding escapes inside quoted tokens."""
    line = line.rstrip("\r\n")
    length = len(line)
    tokens: List[Optional[str]] = [None] * length
    quoted: List[str] = [""] * length
    count = 0
    index = 0
    while index < length:
        if line[index] in _SEPARATORS:
            index += 1
            continue

        if line[index] == '"':
            token, index = _read_quoted(line, index + 1, quoted)
            if index < length and line[index] not in _SEPARATORS:
                raise ParseError("invalid quoted argument")
        else:
            start = index
            while index < length and line[index] not in _SEPARATORS:
                if line[index] == '"':
                    raise ParseError("invalid quoted argument")
                index += 1
            token = line[start:index]
        tokens[count] = token
        count += 1
    return cast(List[str], tokens[:count])


def _read_quoted(line: str, index: int, buffer: List[str]) -> Tuple[str, int]:
    """Read a quoted token into a reusable buffer and return the next index."""
    length = len(line)
    count = 0
    while index < length:
        char = line[index]
        if char == '"':
            return "".join(buffer[:count]), index + 1
        if char == "\\" and index + 1 < length and line[index + 1] in ('"', "\\"):
            index += 1
            char = line[index]
        buffer[count] = char
        count += 1
        index += 1
    raise ParseError("unbalanced quotes in request")
