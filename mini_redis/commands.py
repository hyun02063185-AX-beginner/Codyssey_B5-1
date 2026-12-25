"""Validate parsed commands, invoke Store operations, and format their replies."""

from typing import Sequence

from . import resp
from .store import OOMError, Store


_INTEGER_ERROR = "ERR value is not an integer or out of range"
_MAXMEMORY_HIGH = 2**63 - 1
_EXPIRE_LOW = -(2**31)
_EXPIRE_HIGH = 2**31 - 1


class IntegerError(Exception):
    """An argument is not an ASCII decimal integer in the requested range."""


def parse_int(token: str, low: int, high: int) -> int:
    """Parse a signed ASCII decimal within inclusive bounds."""
    digits = token[1:] if token.startswith(("+", "-")) else token
    if not digits:
        raise IntegerError(_INTEGER_ERROR)
    for char in digits:
        if not "0" <= char <= "9":
            raise IntegerError(_INTEGER_ERROR)

    significant = digits.lstrip("0")
    if len(significant) > 20:
        raise IntegerError(_INTEGER_ERROR)
    number = int(significant or "0")
    if token.startswith("-"):
        number = -number
    if not low <= number <= high:
        raise IntegerError(_INTEGER_ERROR)
    return number


def execute(store: Store, tokens: Sequence[str]) -> str:
    """Execute a command after validating its arguments."""
    if not tokens:
        return resp.empty()

    name = _ascii_upper(tokens[0])
    if name == "CONFIG":
        return _execute_config(store, tokens)
    if name == "INFO":
        return _execute_info(store, tokens)

    if name in ("SET", "EXPIRE"):
        expected = 3
    elif name in ("GET", "DEL", "EXISTS", "TTL"):
        expected = 2
    elif name in ("DBSIZE", "KEYS"):
        expected = 1
    else:
        return resp.error(f"ERR unknown command '{tokens[0]}'")
    if len(tokens) != expected:
        return _arity_error(name)

    if name == "SET":
        try:
            store.set(tokens[1], tokens[2])
        except OOMError:
            return resp.error("OOM command not allowed when used_memory > 'maxmemory'")
        return resp.ok()
    if name == "GET":
        value = store.get(tokens[1])
        return resp.nil() if value is None else resp.bulk(value)
    if name == "DEL":
        return resp.integer(store.delete(tokens[1]))
    if name == "EXISTS":
        return resp.integer(store.exists(tokens[1]))
    if name == "DBSIZE":
        return resp.integer(store.dbsize())
    if name == "KEYS":
        return resp.array(store.keys())
    if name == "EXPIRE":
        try:
            seconds = parse_int(tokens[2], _EXPIRE_LOW, _EXPIRE_HIGH)
        except IntegerError as exc:
            return resp.error(str(exc))
        return resp.integer(store.expire(tokens[1], seconds))
    return resp.integer(store.ttl(tokens[1]))


def _ascii_upper(token: str) -> str:
    """Normalize ASCII command words without folding non-ASCII lookalikes."""
    return token.upper() if token.isascii() else token


def _arity_error(name: str) -> str:
    """Format an arity error using the canonical command name."""
    return resp.error(f"ERR wrong number of arguments for '{name}' command")


def _execute_config(store: Store, tokens: Sequence[str]) -> str:
    """Validate CONFIG SET maxmemory before applying the new byte limit."""
    if len(tokens) < 2:
        return _arity_error("CONFIG")
    subcommand = tokens[1]
    if _ascii_upper(subcommand) != "SET":
        return resp.error(f"ERR unknown subcommand '{subcommand}'")
    if len(tokens) != 4:
        return _arity_error("CONFIG")
    parameter = tokens[2]
    if _ascii_upper(parameter) != "MAXMEMORY":
        return resp.error(f"ERR unsupported CONFIG parameter '{parameter}'")
    try:
        maxmemory = parse_int(tokens[3], 0, _MAXMEMORY_HIGH)
    except IntegerError as exc:
        return resp.error(str(exc))
    store.set_maxmemory(maxmemory)
    return resp.ok()


def _execute_info(store: Store, tokens: Sequence[str]) -> str:
    """Return memory information for INFO and INFO memory."""
    if len(tokens) > 2:
        return _arity_error("INFO")
    if len(tokens) == 1 or _ascii_upper(tokens[1]) == "MEMORY":
        return resp.info_memory(store.info_memory())
    return resp.empty()
