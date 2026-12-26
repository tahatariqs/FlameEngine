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


def data_modules(v: dict, name: str, header: str, most: int = LETTERS) -> dict[str, str]:
    """{script name: source} for bulk data such as meshes and pictures. What is too long for one script is cut into `name__2`, `name__3` ... (two lines, because a mesh may itself be called `rock-2`), and put together again when `name` is required."""
    whole = compact_module(v, header)
    if len(whole) <= most:
        return {name: whole}
    head, room = "".join(f"-- {x}\n" for x in header.splitlines()), most - 2000
    parts, size = [[]], 0

    def bare(x, at):
        nonlocal size
        if isinstance(x, dict):
            return {k: bare(q, [*at, k]) for k, q in x.items()}
        if not isinstance(x, (list, str)) or len(x) < 400:
            return x
        items = [value(q, 0, 10**9) for q in x] if isinstance(x, list) else None
        i = 0
        while i < len(x):
            if size > room - 5000:
                parts.append([])
                size = 0
            j, n = i, 0
            if items is None:
                j = min(len(x), i + (room - size) // 2)  # a letter may need a mark before it
                text = string(x[i:j])
            else:
                while j < len(x) and size + n + len(items[j]) + 2 < room:
                    n += len(items[j]) + 2
                    j += 1
                text = "{ " + ", ".join(items[i:j]) + " }"
            row = f"{{ at = {value(at, 0, 10**9)}, v = {text} }}"
            parts[-1].append(row)
            size += len(row) + 3
            i = j
        return "" if items is None else []
    left = bare(v, [])
    out = {f"{name}__{i + 2}": f"--!nocheck\n{head}return {{\n" + "".join(f"\t{x},\n" for x in p) + "}\n" for i, p in enumerate(parts)}
    out[name] = (f"--!nocheck\n{head}local data: any = {value(left, 0, 10**9)}\nfor i = 2, {len(parts) + 1} do\n\tfor _, piece in require(script.Parent:WaitForChild({string(name + '__')} .. i)) :: any do\n\t\tlocal home, last = data, #piece.at\n"
                 "\t\tfor k = 1, last - 1 do\n\t\t\thome = home[piece.at[k]]\n\t\tend\n\t\tlocal key = piece.at[last]\n\t\tif type(piece.v) == \"string\" then\n\t\t\thome[key] ..= piece.v\n\t\telse\n\t\t\ttable.move(piece.v, 1, #piece.v, #home[key] + 1, home[key])\n\t\tend\n\tend\nend\nreturn data\n")
    return out
