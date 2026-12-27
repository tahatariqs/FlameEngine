"""From recipe to sound: every layer made, treated, placed, mixed and finished. Layers are cached, so changing one remakes one."""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import time
from collections.abc import Callable, Mapping
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.ndimage import maximum_filter1d, uniform_filter1d

from . import ENGINE, dsp, library_sources, meters
from .core import FlameError, digest, file_digest
from .recipe import BUSES, moment
from .synth import RATE, curve, cut, db, fade, samples

QUALITY = {"draft": 0.5, "final": 1.0}
TRIM = {"impacts": 3.0, "ambience": -2.0, "destruction": 3.0, "movement": 1.5, "creatures": 2.0, "voices": 2.0}  # dB: hits lead, beds and debris follow
MASTER = {"loudness": -14.0, "peak": -1.0, "glue": 0.3, "width": 1.0, "phones": 0.5, "tilt": 0.0, "duck": 12.0}


def meant(d: dict) -> float:
    """How loud a sound should be when nobody said: a hit fills the room, a place is only there, a menu is close and small."""
    on = {l.get("bus") for l in d.get("layers") or [] if not l.get("mute")}
    return -26.0 if on == {"ambience"} else -20.0 if on == {"interface"} else MASTER["loudness"]


def spec(layer: dict, d: dict) -> dict:
    """A layer with every default filled in and its times worked out."""
    ev, src = d.get("events") or {}, library_sources()
    s = src.find(layer["source"])
    at = moment(layer.get("at", 0), ev, f"layers.{layer['name']}.at")
    if "end" in layer:
        secs = moment(layer["end"], ev, f"layers.{layer['name']}.end") - at
        if secs <= 0.005:
            raise FlameError(f"Layer '{layer['name']}' ends before it starts.", "order", f"layers.{layer['name']}.end", "Move its start or its end.")
    else:
        secs = layer.get("seconds") or s["length"]
    bus, whole = layer.get("bus", "abilities"), d.get("seconds", 0)
    lap = round(min(1.0, 0.15 * whole), 4) if d.get("loop") and at < 0.03 and at + secs > whole - 0.03 else 0  # it plays all the way round: a little longer, so its end can melt into its start
    if lap:
        at, secs = 0.0, whole + lap + 0.001
    raw = float(secs)
    if ("seconds" in layer or "end" in layer) and layer["source"] != "recording":  # slowed down it still lasts what was asked for: less of it is made, and stretched
        for e in layer.get("chain") or []:
            if e.get("fx") == "speed":
                r = e.get("rate", 1.0)
                raw *= float(np.mean(curve(r, samples(secs)))) if isinstance(r, (list, tuple)) else float(r)
    return {"raw": round(min(raw, 600.0), 4), "round": lap, "name": layer["name"], "source": layer["source"], "params": layer.get("params") or {}, "at": at, "seconds": float(secs), "gain": layer.get("gain", 0), "pan": layer.get("pan", 0), "chain": layer.get("chain") or [],
            "send": layer.get("send", BUSES[bus][0]), "bus": bus, "seed": layer.get("seed", int(digest(d.get("seed", 1), layer["name"])[:8], 16)), "loop": bool(layer.get("loop")), "fade": [0.0, 0.0] if lap else layer.get("fade") or [0.0, 0.0],
            "priority": layer.get("priority", BUSES[bus][1]), "distance": layer.get("distance"), "why": layer.get("why", ""), "mute": bool(layer.get("mute"))}


def stem(l: dict, root: str) -> np.ndarray:
    """One finished layer, in stereo, starting at its own beginning. Its tail may outlast its length."""
    from . import recordings
    recordings.at(Path(root))
    src, secs = library_sources(), l["raw"]
    natural = src.SOURCES[l["source"]]["length"]
    if l["loop"] and secs > natural * 2:  # a long bed is a few different takes folded into each other, so it never repeats
        out, at, i = np.zeros((samples(secs), 2)), 0.0, 0
        lap = natural * 0.25
        while at < secs:
            x = dsp.stereo(src.make(l["source"], natural + lap, l["seed"] + i, l["params"]))
            k = samples(lap)
            ramp = np.sin(np.linspace(0, math.pi / 2, k))[:, None]
            if i:
                x[:k] *= ramp
            x[-k:] *= ramp[::-1]
            j = samples(at) if at else 0
            m = min(len(x), len(out) - j)
            out[j:j + m] += x[:m]
            at, i = at + natural, i + 1
        x = out
    else:
        x = src.make(l["source"], secs, l["seed"], l["params"])
    x = fade(x, 0.0008, min(0.03, secs * 0.1))
    if l["chain"]:
        x = dsp.run(x, l["chain"])
    if l["fade"][0] or l["fade"][1]:
        x = fade(x, l["fade"][0] or 0.0008, l["fade"][1] or 0.01)
    if l["distance"]:
        d = l["distance"]
        if isinstance(d, (list, tuple)):  # moving: louder and clearer as it comes near
            c = curve(d, len(x)) * 0.28
            near = dsp.mono(x) if x.ndim == 1 else x
            far = dsp.lowpass(near, 1100, order=1)
            mix = np.clip(c / 160, 0, 1)
            x = (near * dsp.env_like(1 - mix, near) + far * dsp.env_like(mix, far)) * dsp.env_like(1 / (1 + c / 14), near)
        else:
            m = d * 0.28
            x = dsp.lowpass(x, max(500, min(20000, 26000 / (1 + m / 45))), 0.6) / (1 + m / 14)
    x = dsp.gain(x, l["gain"]) if isinstance(l["gain"], (list, tuple)) else x * db(l["gain"])
    if isinstance(l["pan"], (list, tuple)) or l["pan"]:
        x = dsp.pan(x, l["pan"])
    return dsp.loop(dsp.stereo(x)[:samples(l["seconds"] - l["round"] - 0.001) + samples(l["round"])], l["round"]) if l["round"] else dsp.stereo(x)


def _job(args):
    l, root, path = args
    try:
        x = stem(l, root).astype(np.float32)
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_name(f"{p.stem}.{os.getpid()}.part.npy")
        np.save(tmp, x)
        tmp.replace(p)
        return None
    except FlameError as e:
        return [(x.code, x.message, x.path or f"layers.{l['name']}", x.fix) for x in e.diagnostics]
    except Exception as e:  # noqa: BLE001  (one bad layer should name itself, not take the process down with a trace)
        return [("layer-failed", f"Layer '{l['name']}' ({l['source']}) could not be made: {type(e).__name__}: {str(e)[:200]}", f"layers.{l['name']}", "Check its params and chain with flame audio validate.")]


class Stems(Mapping):
    """Layers at their place in the mix, {name: stereo of the full length}. Most layers are silent most of the time, so only the part
    that sounds is kept: half a minute with two hundred layers fits into any computer."""

    def __init__(self, n: int, parts: dict[str, tuple[int, np.ndarray]] | None = None):
        self.n, self.parts = n, parts or {}

    def __iter__(self):
        return iter(self.parts)

    def __len__(self):
        return len(self.parts)

    def __getitem__(self, name: str) -> np.ndarray:
        return self.sum([name])

    def cut(self, name: str, a: int, b: int) -> np.ndarray | None:
        """What a layer does between two samples, or None if it is not there."""
        i, x = self.parts[name]
        return None if i >= b or i + len(x) <= a else self.sum([name], a, b)

    def sum(self, names=None, a: int = 0, b: int | None = None) -> np.ndarray:
        b = self.n if b is None else min(b, self.n)
        out = np.zeros((max(0, b - a), 2))
        for name in self.parts if names is None else names:
            i, x = self.parts[name]
            lo, hi = max(a, i), min(b, i + len(x))
            if hi > lo:
                out[lo - a:hi - a] += x[lo - i:hi - i]
        return out


def _spread(jobs: list, n: int, say: Callable[[str], None] = lambda text: None) -> list:
    """Makes layers side by side in separate Python processes, longest first. Works from any script, notebook or `python -`."""
    order = sorted(jobs, key=lambda j: -j[0]["seconds"])
    env = os.environ | {k: "1" for k in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS")}
    src = str(Path(__file__).resolve().parents[1])
    env["PYTHONPATH"] = os.pathsep.join(x for x in (src, env.get("PYTHONPATH")) if x)
    running = [subprocess.Popen([sys.executable, "-m", "flame_audio.render"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env) for _ in range(n)]
    got: list = []
    began = told = time.monotonic()

    def work(i):  # each helper answers with one line for every layer, so somebody waiting can be told how far it is
        nonlocal told
        p = running[i]
        with ThreadPoolExecutor(1) as ear:
            err = ear.submit(p.stderr.read)
            p.stdin.write(json.dumps(order[i::n]))
            p.stdin.close()
            for line in p.stdout:
                got.append(json.loads(line))
                now = time.monotonic()
                if now - told > 6:
                    told = now
                    say(f"  {len(got)} of {len(jobs)} layers made, {now - began:.0f} s")
            p.wait()
            return err.result()
    with ThreadPoolExecutor(n) as pool:
        done = list(pool.map(work, range(n)))
    for p, err in zip(running, done, strict=True):
        if p.returncode:
            raise FlameError(f"A helper process stopped while making layers (exit {p.returncode}).", "worker-stopped", fix="Run it again; if memory is short, close other programs.", details={"stderr": err[-1500:]})
    return got


@lru_cache(1)
def _version() -> str:
    """Changes whenever the code that makes sound changes, so an upgraded Flame never plays you an old layer."""
    here = Path(__file__).parent
    return digest(ENGINE, *(file_digest(here / f"{m}.py") for m in ("synth", "bodies", "air", "breakage", "flesh", "discharge", "acoustics", "dsp", "sources", "nature", "made", "mouth", "recordings")), *(f"{f.name}{f.stat().st_size}" for f in sorted((here / "data/shelf").glob("*.flac"))))


def key(l: dict, root: Path) -> str:
    """What decides how a layer sounds. Its place in time does not, so sliding a layer costs nothing."""
    k = {a: l[a] for a in ("source", "params", "seconds", "raw", "gain", "pan", "chain", "seed", "loop", "fade", "distance")}
    files = []
    for f in [l["params"].get("file"), *(s.get("file") for s in l["chain"])]:
        if f:
            p = Path(f) if Path(f).is_absolute() else root / f
            files.append(file_digest(p) if p.is_file() else "missing")
    if l["round"]:
        k["round"] = l["round"]
    return digest(_version(), k, files)[:32]


def stems(d: dict, root: Path, cache: Path, workers: int | None = None, say: Callable[[str], None] = lambda text: None) -> tuple[list[dict], dict[str, np.ndarray], dict]:
    from .core import Diagnostic
    ls = [spec(l, d) for l in d["layers"]]
    todo, paths = {}, {}
    for l in ls:
        if not l["mute"]:
            paths[l["name"]] = p = cache / f"{key(l, root)}.npy"
            if not p.exists():
                todo[str(p)] = (l, str(root), str(p))
    jobs = list(todo.values())
    n = min(len(jobs), workers or max(1, min(8, (os.cpu_count() or 2))))
    errs = _spread(jobs, n, say) if n > 1 and sum(j[0]["seconds"] for j in jobs) > 4 else [_job(j) for j in jobs]
    if bad := [Diagnostic("error", c, m, p, f) for e in errs if e for c, m, p, f in e]:
        raise FlameError(f"{len(bad)} layer(s) could not be made.", diagnostics=bad)
    return ls, {k: np.load(p) for k, p in paths.items()}, {"made": len(jobs), "reused": len(paths) - len(jobs)}


def follow(x: np.ndarray) -> np.ndarray:
    """How present a sound is from moment to moment, 0 to 1, for others to give way to."""
    e = dsp.follow(x, 0.004, 0.22)
    return e / max(e.max(), 1e-9)


TAILS = {"boom", "rumble", "shockwave", "thunder", "fire", "release"}  # what a big hit leaves in the air
DETAILS = {"shatter", "rubble", "fracture", "tear", "strike", "blade", "splash", "cloth", "bell", "zap", "bolt", "screech", "voice"}  # what tells you what happened


REAL_TAILS, REAL_DETAILS = {"boom", "blast", "thunder"}, {"smash", "scree", "stone", "rubble", "glass", "metal", "ice", "splinter", "bone"}  # recordings, by what is on them


def _is(l: dict, made: set, recorded: set) -> bool:
    return (l.get("params") or {}).get("of") in recorded if l["source"] == "real" else l["source"] in made


def carve(placed: Stems, ls: list[dict], deep: float) -> None:
    """The tail of a blast fills every pitch for seconds, right when the glass and the stones have something to say. While they speak,
    the tail makes room between 300 Hz and 9 kHz, only as much as it takes. The first 0.14 s of a hit is never touched."""
    front = [l["name"] for l in ls if _is(l, DETAILS, REAL_DETAILS) and l["name"] in placed]
    back = [l for l in ls if _is(l, TAILS, REAL_TAILS) and l["name"] in placed]
    if not front or not back:
        return

    def band(x):
        return dsp.lowpass(dsp.highpass(x, 300), 9000)

    def power(x):
        return np.sqrt(uniform_filter1d((x ** 2).sum(1), samples(0.03)) + 1e-12)
    tails = Stems(placed.n, {l["name"]: (placed.parts[l["name"]][0], band(placed.parts[l["name"]][1])) for l in back})
    f, b = dsp.follow(power(band(placed.sum(front))), 0.012, 0.16), power(tails.sum())
    speaks = np.clip((20 * np.log10(f / max(f.max(), 1e-9) + 1e-9) + 26) / 12, 0, 1)  # a detail that has almost died away asks for nothing
    need = np.clip(20 * np.log10(b / f + 1e-9) + 4, 0, deep) * speaks
    need = uniform_filter1d(need, samples(0.04))
    t = np.arange(len(f)) / RATE
    for l in back:
        i, x = placed.parts[l["name"]]
        on = slice(i, i + len(x))
        mine = need[on] * np.clip((t[on] - l["at"] - 0.14) / 0.1, 0, 1)
        placed.parts[l["name"]] = (i, x - tails.parts[l["name"]][1] * (1 - 10 ** (-mine / 20))[:, None])


def mixdown(d: dict, ls: list[dict], st: dict[str, np.ndarray], keep: bool = False) -> dict:
    """{"mix": stereo, "stems": Stems when kept}. The stems add up to what goes into the master."""
    n = whole = samples(d["seconds"])
    before = after = 0
    if d.get("loop"):  # tails go over the edge and come in at the start; the mix is made with the round before and the one after, so it is the same going in as coming out
        before, after = min(whole, samples(6)), min(whole, samples(0.5))
        n = before + whole + after
    ev, m = d.get("events") or {}, {**MASTER, "loudness": meant(d), **(d.get("master") or {})}
    sp = {"kind": "outdoor", "size": 1.0, "wet": 1.0, **(d.get("space") or {})}
    placed, ring = Stems(n), samples(0.08)  # a little silence after each, for the filters below to ring out in
    for l in ls:
        if l["name"] in st:
            x, i = st[l["name"]], int(round(l["at"] * RATE))
            if before:
                buf = np.zeros((n, 2))
                for lap in range(-1 - len(x) // whole, 2):
                    a = i + before + lap * whole
                    lo, hi = max(a, 0), min(a + len(x), n)
                    if hi > lo:
                        buf[lo:hi] += x[lo - a:hi - a]
                placed.parts[l["name"]] = (0, buf * db(TRIM.get(l["bus"], 0)))
                continue
            j, i = max(0, -i), max(0, i)
            k = max(0, min(len(x) - j, n - i))
            buf = np.zeros((min(k + ring, max(0, n - i)) if k else 0, 2))
            buf[:k] = x[j:j + k]
            placed.parts[l["name"]] = (min(i, n), buf * db(TRIM.get(l["bus"], 0)))
    # leaders push followers down for as long as they are loud: a roar over waves, a blast over everything
    lead = {}
    for p in range(5, 1, -1):
        same = [l["name"] for l in ls if l["priority"] == p and l["name"] in placed]
        if same:
            s = placed.sum(same)
            power = np.sqrt(uniform_filter1d((s ** 2).sum(1), samples(0.05)) + 1e-12)
            lead[p] = np.clip(dsp.follow(power, 0.01, 0.25) / 0.2, 0, 1.4)
    under = {}
    for l in ls:
        if l["name"] in placed and m["duck"] and (above := [p for p in lead if p > l["priority"]]):
            if l["priority"] not in under:
                under[l["priority"]] = m["duck"] * np.minimum(np.max([lead[p] * min(1, (p - l["priority"] + 0.5) / 4) for p in above], 0), 1.2)
            i, x = placed.parts[l["name"]]
            if len(x):
                down = under[l["priority"]][i:i + len(x)]
                if _is(l, DETAILS, REAL_DETAILS):  # glass and grit live above a blast, not under it: only their lower half has to give way
                    top = dsp.highpass(x, 1500)
                    x = (x - top) * 10 ** (-down / 20)[:, None] + top * 10 ** (-0.3 * down / 20)[:, None]
                else:
                    x = x * 10 ** (-down / 20)[:, None]
                placed.parts[l["name"]] = (i, x)
    if m["duck"]:  # a voice or a roar is only heard if nothing else sits on its pitches: everyone steps aside there, and only there
        for who, over, deep in (("creatures", ("creatures", "voices"), 0.75), ("voices", ("voices",), 0.65)):
            star = [l["name"] for l in ls if l["bus"] == who and l["name"] in placed]
            if not star:
                continue
            e = np.sqrt(uniform_filter1d((placed.sum(star) ** 2).sum(1), samples(0.06)) + 1e-12)
            e = np.clip(1.6 * dsp.follow(e / max(np.percentile(e, 98), 1e-6), 0.03, 0.2), 0, 1) if e.max() > 1e-4 else 0 * e
            g, all_ = (1 - 10 ** (-m["duck"] * deep * e / 20))[:, None], (10 ** (-m["duck"] * 0.4 * e / 20))[:, None]
            for l in ls:
                if l["bus"] not in over and l["name"] in placed:
                    i, x = placed.parts[l["name"]]
                    on = slice(i, i + len(x))
                    if len(x) and all_[on].min() < 0.9999:
                        placed.parts[l["name"]] = (i, (x - g[on] * dsp.lowpass(dsp.highpass(x, 230), 5200)) * all_[on])
        carve(placed, [{**l, "at": -9} for l in ls] if before else ls, 1.1 * m["duck"])
    dry = placed.sum()
    wet = np.zeros((n, 2))
    rooms: dict = {}
    if sp["kind"] != "none":
        for l in ls:
            if l["name"] in placed and l["send"]:
                i, y = placed.parts[l["name"]]
                rooms.setdefault(sp["kind"], np.zeros((n, 2)))[i:i + len(y)] += y * l["send"]
        for kind, x in rooms.items():
            wet += dsp.space(x, kind, sp["size"], wet=sp["wet"], dry=0.0, tail=0)[:n]
    x = dry + wet
    for mo in d.get("moments") or []:
        t = moment(mo.get("at", 0), ev)
        keep_ = [k for k in placed if any(k == q or k.startswith(q + "/") for q in mo.get("keep") or [])]
        through = placed.sum(keep_) if keep_ else 0  # what may be heard in the silence goes round it
        x = x - through
        for lap in (-1, 0, 1) if before and mo["do"] in ("hush", "duck", "muffle") else (0,):
            x = _moment(x, {**mo, "at": t + (before + lap * whole) / RATE}, ev)
        x = x + through
    peaks = [] if before else [(moment(mo.get("at", 0), ev), mo.get("lead", 4.5)) for mo in d.get("moments") or [] if mo["do"] == "climax"]

    def finish(raw, more: float):
        y = master(raw, {**m, "loudness": m["loudness"] + more})
        for at, lead in peaks:  # after the master, because a limiter takes from the biggest hit first
            y = _ride(y, at, lead)
        return y
    raw, more = x, 0.0
    x = finish(raw, more)
    if "loudness" in (d.get("master") or {}):  # asked for by number: meet it, even if that costs a little of the ups and downs
        for _ in range(3):
            now = meters.loudness(x)
            if now <= meters.SILENT or m["loudness"] - now < 0.7 or more >= 6:
                break
            more = min(6.0, more + m["loudness"] - now)
            x = finish(raw, more)
    if before:
        x, wet = x[before:before + whole], wet[before:before + whole]
        placed = Stems(whole, {k: (0, y[before:before + whole]) for k, (_, y) in placed.parts.items()}) if keep else placed
    else:
        x = fade(x, 0.0, min(0.25, d["seconds"] * 0.08))
    return {"mix": x, "stems": placed if keep else Stems(whole), "wet": wet if keep else None}


def _moment(x, mo, ev):
    at, secs, t = moment(mo.get("at", 0), ev), float(mo.get("seconds", 0.2)), np.arange(len(x)) / RATE
    if mo["do"] in ("hush", "duck"):
        deep = mo.get("depth", -40 if mo["do"] == "hush" else -9)
        down, up = (min(0.05, secs * 0.3), 0.004) if mo["do"] == "hush" else (0.06, 0.35)
        g = np.interp(t, [at - down, at, at + secs - 0.002, at + secs + up], [0, deep, deep, 0])
        return x * (10 ** (g / 20))[:, None]
    if mo["do"] == "climax":  # the rest is held back, so there is somewhere to go
        up = mo.get("lift", 4)
        g = np.interp(t, [0, max(0, at - 1.2), at - 0.004, at, at + 0.8, at + 3.0], [-up * 0.8, -up * 0.8, -up, 0, 0, -up * 0.6]) if at > 0.01 else np.interp(t, [0, 0.8, 3.0], [0, 0, -up * 0.6])
        return x * (10 ** (g / 20))[:, None]
    if mo["do"] == "muffle":
        a = np.interp(t, [at - 0.03, at - 0.03 + mo.get("ease", 0.03), max(at + secs, at + mo.get("ease", 0.03)), max(at + secs, at + mo.get("ease", 0.03)) + 0.4], [0, 1, 1, 0])[:, None]
        return x * (1 - a) + dsp.lowpass(x, mo.get("hz", 420), order=2) * a * 1.25
    i, k = samples(at) if at > 0 else 0, samples(secs)  # slow: like a tape grabbed by hand
    part = x[i:i + k]
    r = np.interp(np.linspace(0, 1, len(part)), [0, 0.6, 1], [1, 0.25, 1])
    pos = np.cumsum(r)
    x = x.copy()
    x[i:i + k] = dsp._read(part, pos / max(pos[-1], 1) * (len(part) - 1))
    return x


def _ride(x: np.ndarray, at: float, lead: float) -> np.ndarray:
    """A hand on the fader: whatever comes within `lead` dB of the climax is brought down to there, slowly enough that nobody notices.
    A moment is only the biggest if nothing else is as big."""
    big = meters.loudest(x[samples(max(0, at)) if at > 0 else 0:samples(at + 0.7)])
    t, v = meters.moments(x, 0.02, 0.4)
    if big <= meters.SILENT or len(t) < 8:
        return x
    over = np.maximum(0, np.where((t < at - 0.1) | (t > at + 1.3), v - (big - lead), 0))
    if not over.max() > 0:
        return x
    hop = float(t[1] - t[0])
    k = max(1, round(0.25 / hop))
    over = uniform_filter1d(maximum_filter1d(over, 2 * k + 1), k)
    now = np.arange(len(x)) / RATE
    g = np.interp(now, t, over)
    g[(now >= at - 0.004) & (now < at + 0.9)] = 0
    return x * (10 ** (-g / 20))[:, None]


def tame_lows(x: np.ndarray, over: float = -5.0) -> np.ndarray:
    """Many deep layers at once are a blur that eats all the room. Under 85 Hz only what the moment can carry gets through; the first
    push of a hit is left alone, because that is the part you feel."""
    low = cut(x, "low", 85, 0.6) if x.ndim == 1 else np.stack([cut(x[:, c], "low", 85, 0.6) for c in (0, 1)], 1)
    rest = x - low
    carry = np.sqrt(uniform_filter1d((rest ** 2).sum(1), samples(0.09)) + 1e-10) * db(over)
    deep = np.sqrt(uniform_filter1d((low ** 2).sum(1), samples(0.06)) + 1e-10)
    g = np.minimum(1, (carry / deep) ** 0.75)
    return rest + low * uniform_filter1d(np.roll(g, samples(0.02)), samples(0.03))[:, None]


def master(x: np.ndarray, m: dict) -> np.ndarray:
    """The last touches every finished sound gets: glued together, wide but solid in the middle, and as loud as asked with no clipping."""
    if not np.abs(x).max() > 1e-7:
        return x
    x = dsp.highpass(x, 24)
    x = tame_lows(x)
    if m["tilt"]:
        x = dsp.tilt(x, m["tilt"])
    if m["phones"]:
        x = dsp.bass_for_phones(x, 115, 0.55 * m["phones"])
    now = meters.loudness(x)
    if now <= meters.SILENT:
        return x

    def ask(y):  # Loud enough overall, but never by flattening: the biggest moment sets the ceiling, or nothing would feel big
        return min(m["loudness"] - meters.loudness(y), m["loudness"] + 6.5 - meters.loudest(y))
    x = x * db(ask(x))
    if m["glue"]:  # slow to grab, so the first 30 ms of every hit comes through whole
        soft = dsp.compress(x, m["loudness"] + 2, 1 + 1.3 * m["glue"], 0.03, 0.14)
        x = soft * (1 - 0.3 * m["glue"]) + dsp.saturate(soft, 5) * 0.3 * m["glue"]
    x = dsp.width(x, m["width"], 150)
    x = x * db(min(3, max(-6, ask(x))))
    knee = 0.62 * db(m["peak"])  # The tips of a snap last a few thousandths of a second. Rounded off nobody misses them; held down by the limiter they would pull the whole blow with them
    if np.abs(x).max() > knee:
        x = dsp.shaped(x, lambda y: np.where(np.abs(y) > knee, np.sign(y) * (knee + (1.35 - knee) * np.tanh((np.abs(y) - knee) / (1.35 - knee))), y))
    x = dsp.limit(x, m["peak"] - 0.3)
    peak = dsp.true_peak(x)
    top = db(m["peak"])
    return x * (top / peak) if peak > top else x


def render(d: dict, root: Path, cache: Path, keep: bool = False, workers: int | None = None, say: Callable[[str], None] = lambda text: None) -> dict:
    ls, st, info = stems(d, root, cache, workers, say)
    out = mixdown(d, ls, st, keep)
    return out | {"layers": ls, "cache": info}


if __name__ == "__main__":  # a helper process of _spread
    for j in json.load(sys.stdin):
        print(json.dumps(_job(j)), flush=True)
