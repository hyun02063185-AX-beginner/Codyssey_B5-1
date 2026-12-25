"""Format domain values as Redis-style console responses."""

from typing import Sequence

from .store import MemoryInfo


def ok() -> str:
    """Return the success response."""
    return "OK"


def nil() -> str:
    """Return the missing-value response."""
    return "(nil)"


def integer(n: int) -> str:
    """Format an integer response."""
    return f"(integer) {n}"


def error(msg: str) -> str:
    """Prefix an error message for display."""
    return "(error) " + msg


def bulk(s: str) -> str:
    """Quote a string and escape backslashes, quotes, and line controls."""
    escaped = s.replace("\\", "\\\\").replace('"', '\\"')
    escaped = escaped.replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t")
    return '"' + escaped + '"'


def array(items: Sequence[str]) -> str:
    """Format bulk strings as numbered lines."""
    if not items:
        return "(empty array)"
    lines = [""] * len(items)
    for index, item in enumerate(items):
        lines[index] = f"{index + 1}. {bulk(item)}"
    return "\n".join(lines)


def info_memory(info: MemoryInfo) -> str:
    """Format the three memory counters as key:value lines."""
    return (
        f"used_memory:{info.used_memory}\n"
        f"maxmemory:{info.maxmemory}\n"
        f"evicted_keys:{info.evicted_keys}"
    )


def empty() -> str:
    """Return a response that the REPL should omit."""
    return ""
