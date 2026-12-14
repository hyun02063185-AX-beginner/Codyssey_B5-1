"""Run the interactive Mini Redis command loop."""

import sys
from typing import Optional, Sequence, TextIO

from . import resp
from .commands import _arity_error, _ascii_upper, execute
from .parser import ParseError, tokenize
from .store import Store


def repl(store: Store, stdin: TextIO, stdout: TextIO, prompt: str = "mini-redis> ") -> int:
    """Prompt for commands until EXIT, QUIT, EOF, or interruption."""
    try:
        while True:
            stdout.write(prompt)
            stdout.flush()
            line = stdin.readline()
            if line == "":
                break

            try:
                tokens = tokenize(line)
            except ParseError as exc:
                stdout.write(resp.error(f"ERR {exc}") + "\n")
                continue
            if not tokens:
                continue

            name = _ascii_upper(tokens[0])
            if name in ("EXIT", "QUIT"):
                if len(tokens) == 1:
                    return 0
                reply = _arity_error(name)
            else:
                reply = execute(store, tokens)
            if reply:
                stdout.write(reply + "\n")
    except KeyboardInterrupt:
        pass

    stdout.write("\n")
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Configure UTF-8 console streams and run a new Store session."""
    if hasattr(sys.stdin, "reconfigure"):
        sys.stdin.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    return repl(Store(), sys.stdin, sys.stdout)
