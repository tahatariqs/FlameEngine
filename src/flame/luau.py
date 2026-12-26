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


LETTERS = 190_000  # Roblox Studio refuses to write a script of 200,000


def split_module(v: dict, name: str, header: str, lists=("layers", "events"), most: int = LETTERS) -> dict[str, str]:
    """{script name: source}. A plan too long for one script keeps its lists in scripts beside it, `name-2`, `name-3`, which it reads when it is required."""
    whole = module(v, header)
    if len(whole) <= most:
        return {name: whole}
    head = "".join(f"-- {x}\n" for x in header.splitlines())
    parts, size = [{}], 0
    for k in lists:
        for x in v[k]:
            text = value(x, 2)
            if size + len(text) + 6 > most - 600 and size:
                parts.append({})
                size = 0
            parts[-1].setdefault(k, []).append(text)
            size += len(text) + 6
    out = {f"{name}-{i + 2}": f"--!nocheck\n{head}return {{\n" + "".join(f"\t{k} = {{\n" + "".join(f"\t\t{x},\n" for x in p.get(k, [])) + "\t},\n" for k in lists) + "}\n" for i, p in enumerate(parts)}
    out[name] = (f"--!nocheck\n{head}local plan: any = {value({**v, **dict.fromkeys(lists, [])})}\nfor i = 2, {len(parts) + 1} do\n\tlocal part: any = require(script.Parent:WaitForChild({string(name + '-')} .. i))\n"
                 f"\tfor _, key in {value(list(lists))} do\n\t\ttable.move(part[key], 1, #part[key], #plan[key] + 1, plan[key])\n\tend\nend\nreturn plan\n")
    return out


def compact_module(v, header: str) -> str:
    """For bulk vertex data: one line per top-level entry."""
    return "--!nocheck\n" + "".join(f"-- {x}\n" for x in header.splitlines()) + "return " + value(v, 0, 10**9) + "\n"
