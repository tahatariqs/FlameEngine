"""What has been worked out once is not worked out again. Finding out where every hand and foot is takes seconds for each shot, and a shot also needs the ones beside it: for what
is still in the air, for how somebody gets from one to the next. So a solved shot is kept in the computer's folder for temporary files, for as long as neither the script nor Flame
has changed, and `ready` works out whatever a film or a sheet is going to ask for, each of them once, on all cores."""
from __future__ import annotations

import hashlib
import os
import pickle
import sys
import tempfile
import threading
import time
from concurrent.futures import as_completed
from pathlib import Path

DAYS = 3  # how long a file nobody has asked for stays
_code = None


def go_with_it() -> None:
    """For a helper process: it ends when the program that started it has ended, also when that one was stopped from outside, and does not go on eating the computer."""
    boss = os.getppid()

    def watch():
        while os.getppid() == boss:
            time.sleep(1.0)
        os._exit(1)
    if hasattr(os, "getppid") and os.name != "nt":
        threading.Thread(target=watch, daemon=True).start()


def folder() -> Path:
    who = os.getuid() if hasattr(os, "getuid") else os.environ.get("USERNAME", "me")
    return Path(tempfile.gettempdir()) / f"flame-motion-{who}"


def code() -> str:
    """Another one whenever a file of Flame has changed."""
    global _code
    if _code is None:
        _code = hashlib.sha256(b"".join(f"{p.name}{p.stat().st_mtime_ns}{p.stat().st_size}".encode() for d in (Path(__file__).parent, Path(__file__).parent.parent / "flame") for p in sorted(d.glob("*.py")))).hexdigest()
    return _code


def key(shot) -> str:
    """Changes with the script, with Flame, and with the place of the shot in the fight."""
    f = shot.fight
    return hashlib.sha256(Path(f.script).read_bytes() + f"{f.script}{code()}{f.id}{f.shots.index(shot)}{shot.name}{shot.seconds}{f.seconds}{f.blood}".encode()).hexdigest()[:32]


class _Out(pickle.Pickler):
    def persistent_id(self, x):
        from .fight import Act, Fight, Fighter, Shot
        if isinstance(x, Act):
            return "act", x.shot.fight.shots.index(x.shot), x.who.id
        if isinstance(x, Shot):
            return "shot", x.fight.shots.index(x)
        if isinstance(x, Fighter):
            return "who", x.id
        return ("fight",) if isinstance(x, Fight) else None


class _In(pickle.Unpickler):
    def __init__(self, file, fight):
        super().__init__(file)
        self.f = fight

    def persistent_load(self, id):
        f, (kind, *q) = self.f, id
        return f.shots[q[0]].acts[q[1]] if kind == "act" else f.shots[q[0]] if kind == "shot" else f.fighters[q[0]] if kind == "who" else f

    def find_class(self, module, name):  # only what a solved shot is made of
        if module.split(".")[0] in ("numpy", "flame", "flame_motion", "_codecs") or module == "builtins" and name in ("frozenset", "set", "slice", "complex", "bytearray"):
            return super().find_class(module, name)
        raise pickle.UnpicklingError(f"{module}.{name}")


SHOT = ("ts", "hidden", "keys", "jumps", "nudge", "marks")
ACT = ("rows", "roots", "facts", "halves", "whole", "problems", "drops", "lost", "moods", "holds")


def before(shot) -> dict:
    """What a shot had of its own before it was worked out, to tell what came on top."""
    return {"lines": list(shot.lines), "things": [(q, bool(q.get("out_of"))) for q in shot.things], "hits": len(shot.hits)}


def _had(was: dict) -> list:
    """What was strung and what lay there when a shot began: only then does what was kept of it still fit."""
    row = lambda e: [round(float(v), 2) for v in e] if isinstance(e, tuple) and not hasattr(e[0], "who") else "held"
    return [[row(q["a"]), row(q["b"])] for q in was["lines"]] + [len(was["things"])]


def put(shot, was: dict) -> None:
    if not shot.fight.loaded:
        return
    try:
        number = {id(q): i for i, q in enumerate(was["lines"])}
        had = {id(q): i for i, (q, _) in enumerate(was["things"])}
        state = {"had": _had(was), "shot": {k: getattr(shot, k) for k in SHOT if hasattr(shot, k)}, "picked": getattr(shot, "picked", None),
                 "acts": {w: ({k: getattr(a, k) for k in ACT}, [q.get("miss") for q in a.touches], a.who.cut) for w, a in shot.acts.items()},
                 "lines": [(number[id(q)], q["cut"], q["share"], (q.get("strung") or {}).get("torn")) for q in shot.lines],
                 "moved": [(i, q["keys"]) for i, (q, fell) in enumerate(was["things"]) if fell], "things": [q for q in shot.things if id(q) not in had], "hits": shot.hits[was["hits"]:]}
        d = folder()
        d.mkdir(mode=0o700, exist_ok=True)
        to = d / f"{key(shot)}.shot"
        part = to.with_suffix(f".{os.getpid()}")
        with part.open("wb") as file:
            _Out(file, protocol=5).dump(state)
        part.replace(to)
        old = time.time() - DAYS * 86400
        for p in d.iterdir() if os.getpid() % 8 == 0 else ():
            if p.stat().st_mtime < old:
                p.unlink(missing_ok=True)
    except (OSError, pickle.PicklingError, AttributeError, TypeError, KeyError, ValueError):  # a shot with something of its own in it is worked out every time
        return


def get(shot, was: dict) -> bool:
    """Puts a shot into the state it had after it was worked out. False when nobody has done that yet."""
    if not shot.fight.loaded:  # made by hand in some program: two of them may have the same name
        return False
    p = folder() / "x"
    try:
        p = folder() / f"{key(shot)}.shot"
        if not p.is_file() or hasattr(p.stat(), "st_uid") and hasattr(os, "getuid") and p.stat().st_uid != os.getuid():
            return False
        with p.open("rb") as file:
            state = _In(file, shot.fight).load()
        os.utime(p)
        if state["had"] != _had(was):  # a thread was torn in a shot before that had not been worked out then: this one starts with something else
            return False
    except (OSError, pickle.UnpicklingError, EOFError, AttributeError, TypeError, KeyError, IndexError, ValueError):
        return False
    for k, v in state["shot"].items():
        setattr(shot, k, v)
    if state["picked"] is not None:
        shot.picked = state["picked"]
    for w, (own, miss, cut) in state["acts"].items():
        a = shot.acts[w]
        for k, v in own.items():
            setattr(a, k, v)
        a.problems_of = a.problems
        a.world = [None] * len(shot.ts)
        for q, x in zip(a.touches, miss):
            if x is not None:
                q["miss"] = x
        if cut is not None:
            a.who.cut = cut
    lines = []
    for i, at, share, torn in state["lines"]:
        q = was["lines"][i]
        q["cut"], q["share"] = at, share
        if torn and q.get("strung") is not None and q["strung"]["torn"] is None:
            q["strung"]["torn"] = torn
        lines.append(q)
    shot.lines = lines
    for i, keys in state["moved"]:
        was["things"][i][0].update(keys=keys, out_of=None)
    shot.things += state["things"]
    shot.hits += state["hits"]
    return True


def needs(f, ks) -> tuple[list[int], list[int]]:
    """Which shots have to be worked out for some of them: (those that stand for themselves, those that join two others)."""
    from .moments import AFTER, LASTS
    all_, todo = set(), set(ks)
    marked = {i for i, s in enumerate(f.shots) if any(h["id"].rstrip("0123456789").rstrip("-") in LASTS for h in s.hits + s.own)}
    while todo:
        k = todo.pop()
        if k in all_:
            continue
        all_.add(k)
        if f.shots[k].link:
            todo |= {k - 1, k + 1}
        if k in ks:
            T, n = 0.0, k
            while n > 0 and T < AFTER and not f.shots[n].fresh:
                n -= 1
                T += f.shots[n].seconds
                todo.add(n)
            todo |= {i for i in marked if i < k}
        for a in f.shots[k].acts.values():
            if a.halves and a.halves["in"] is not f.shots[k]:
                todo.add(f.shots.index(a.halves["in"]))
    return sorted(k for k in all_ if not f.shots[k].link), sorted(k for k in all_ if f.shots[k].link)


_loaded: dict = {}


def load(script):
    """The fight of a script, for the programs that work on its shots: each of them reads it once, not once for every shot."""
    from . import fight
    at = (str(script), Path(script).stat().st_mtime_ns)
    if at not in _loaded:
        _loaded.clear()
        _loaded[at] = fight.load(Path(script))
    return _loaded[at]


def note(f, name: str, make):
    """Something about a whole fight that takes long to find out, as plain lists and numbers."""
    import json
    if not f.loaded:
        return make()
    try:
        p = folder() / (hashlib.sha256(Path(f.script).read_bytes() + f"{code()}{f.id}{len(f.shots)}{name}".encode()).hexdigest()[:32] + ".json")
        if p.is_file():
            return json.loads(p.read_text("utf-8"))
        out = make()
        p.parent.mkdir(mode=0o700, exist_ok=True)
        part = p.with_suffix(f".{os.getpid()}")
        part.write_text(json.dumps(out), "utf-8")
        part.replace(p)
        return out
    except (OSError, TypeError, ValueError):
        return make()


def _one(script: str, k: int) -> None:
    load(script).shots[k].solve()


def ready(pool, script, f, ks) -> None:
    """Works out what is missing, each shot once: first those that stand for themselves, then those between them."""
    for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):  # one core each: many small matrices are slower on several
        os.environ.setdefault(v, "1")
    for some in needs(f, set(ks)):
        jobs = [pool.submit(_one, str(script), k) for k in sorted(some, key=lambda k: -f.shots[k].length) if not (folder() / f"{key(f.shots[k])}.shot").is_file()]
        told = time.monotonic()
        for i, j in enumerate(as_completed(jobs), 1):  # a long fight takes minutes here, and silence looks like a program that hangs
            j.result()
            if len(jobs) > 3 and (i in (1, len(jobs)) or time.monotonic() - told > 12):
                told = time.monotonic()
                print(f"  working out how everybody moves: {i} of {len(jobs)} shots", file=sys.stderr, flush=True)
