"""Serialize plain data to Luau source. Only literals can come out; there is no path for code."""
from __future__ import annotations

import math
import re

_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_KEYWORDS = {"and", "break", "do", "else", "elseif", "end", "false", "for", "function", "if", "in", "local", "nil", "not", "or", "repeat",
             "return", "then", "true", "until", "while", "continue"}


def string(s: str) -> str:
    out = ['"']
    for b in s.encode("utf-8"):
        c = chr(b)
        if c == "\\" or c == '"':
            out.append("\\" + c)
        elif c == "\n":
            out.append("\\n")
        elif 32 <= b < 127:
            out.append(c)
        else:
            out.append(f"\\{b:03d}")  # fixed width, so a following digit cannot join the escape
    return "".join(out) + '"'


def number(x) -> str:
    if isinstance(x, int):
        if abs(x) >= 2**53:
            raise ValueError("Integer is too large for a Luau number.")
        return str(x)
    if not math.isfinite(x):
        raise ValueError("Non-finite numbers cannot be compiled.")
    if x == int(x) and abs(x) < 1e15:
        return str(int(x))
    return repr(round(x, 9)) if abs(x) > 1e-6 else ("0" if abs(x) < 1e-12 else repr(x))


def value(v, depth: int = 0, wide: int = 96) -> str:
    if v is None:
        return "nil"
    if v is True or v is False:
        return "true" if v else "false"
    if isinstance(v, str):
        return string(v)
    if isinstance(v, (int, float)):
        return number(v)
    if isinstance(v, (list, tuple)):
        items = [value(x, depth + 1, wide) for x in v]
    elif isinstance(v, dict):
        items = []
        for k, x in v.items():
            if x is None:
                continue
            if not isinstance(k, str):
                raise TypeError("Only string keys can be compiled.")
            key = k if _IDENT.match(k) and k not in _KEYWORDS else f"[{string(k)}]"
            items.append(f"{key} = {value(x, depth + 1, wide)}")
    else:
        raise TypeError(f"Cannot compile {type(v).__name__} to Luau.")
    if not items:
        return "{}"
    flat = "{ " + ", ".join(items) + " }"
    if len(flat) + depth * 4 <= wide and "\n" not in flat:
        return flat
    pad = "\t" * (depth + 1)
    if all("\n" not in i for i in items) and isinstance(v, (list, tuple)) and len(items) > 8:  # wrap long number lists
        lines, cur = [], ""
        for i in items:
            if cur and len(cur) + len(i) > wide:
                lines.append(cur)
                cur = ""
            cur += i + ", "
        lines.append(cur)
        return "{\n" + "".join(f"{pad}{x.rstrip()}\n" for x in lines) + "\t" * depth + "}"
    return "{\n" + "".join(f"{pad}{i},\n" for i in items) + "\t" * depth + "}"


def module(v, header: str) -> str:
    return "--!strict\n" + "".join(f"-- {x}\n" for x in header.splitlines()) + "return " + value(v) + "\n"


def compact_module(v, header: str) -> str:
    """For bulk vertex data: one line per top-level entry."""
    return "--!nocheck\n" + "".join(f"-- {x}\n" for x in header.splitlines()) + "return " + value(v, 0, 10**9) + "\n"
