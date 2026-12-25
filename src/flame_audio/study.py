"""Look at a film the way a sound designer does before touching anything: what happens, exactly when, and how hard. Finds cuts, flashes,
hits and calm stretches by measuring every picture, and lays the pictures out with their times so they can be read."""
from __future__ import annotations

import colorsys
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter1d, median_filter

from .files import about, frames
from .picture import DIM, HOT, INK, PAPER, font, save


def measure(video: Path, fps: float = 30.0) -> dict:
    f = frames(video, fps, 160).astype(np.float32) / 255
    if len(f) < 2:
        from .core import Problem
        raise Problem("This film is too short to study.", "too-short", str(video))
    grey = f @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    bright = grey.mean((1, 2))
    diff = np.concatenate([[0], np.abs(np.diff(f, axis=0)).mean((1, 2, 3))])
    hist = np.stack([np.histogram(g, 24, (0, 1))[0] for g in grey]) / grey[0].size
    shift = np.concatenate([[0], np.abs(np.diff(hist, axis=0)).sum(1) / 2])
    # a cut changes the whole picture at once and then goes on calmly; a flash comes back; a hit is a burst of movement
    around = median_filter(diff, 9, mode="nearest") + 0.004
    small = grey[:, ::6, ::6].reshape(len(grey), -1)
    small = small - small.mean(1, keepdims=True)
    like = np.concatenate([[1], (small[1:] * small[:-1]).sum(1) / np.maximum(np.sqrt((small[1:] ** 2).sum(1) * (small[:-1] ** 2).sum(1)), 1e-6)])
    size, n = np.maximum(np.sqrt((small ** 2).sum(1)), 1e-3), np.arange(len(grey))
    a, z = np.maximum(n - 2, 0), np.minimum(n + 3, len(n) - 1)
    stays = (small[a] * small[z]).sum(1) / (size[a] * size[z])  # is it still the same place a moment later? After a cut it is not, after a shake it is
    colour = f.mean((1, 2))
    vivid, white = (f.max(3) - f.min(3)).mean((1, 2)), (f.min(3) > 0.8).mean((1, 2))
    return {"vivid": vivid, "white": white, "fps": fps, "bright": bright, "motion": diff, "shift": shift, "ratio": diff / around, "like": like, "stays": stays, "colour": colour, "count": len(f)}


def events(m: dict) -> list[dict]:
    fps, out = m["fps"], []
    b, d = m["bright"], m["motion"]

    def far(i, kinds, gap=0.12):
        return all(abs(e["at"] - i / fps) > gap or e["kind"] not in kinds for e in out)
    same = median_filter(m["like"], 9, mode="nearest")
    for i in np.argsort(-m["ratio"]):  # cuts
        if m["ratio"][i] < 1.7:
            break
        # In a busy film everything moves all the time: there a cut is the one picture that is nothing like the one before it
        busy = d[i] > 0.08 and m["like"][i] < min(0.4, same[i] - 0.35) and m["stays"][i] < 0.42
        if (busy or m["ratio"][i] >= 3.0 and d[i] >= 0.03 and m["like"][i] < 0.55) and far(i, ("cut",), 0.2):
            j = min(len(b) - 1, i + 3)
            if not (abs(b[j] - b[max(0, i - 1)]) < 0.35 * abs(b[i] - b[max(0, i - 1)]) and abs(b[i] - b[max(0, i - 1)]) > 0.2):
                out.append({"at": round(float(i / fps), 3), "kind": "cut", "force": round(float(min(1, d[i] / 0.25)), 2)})
    slow = gaussian_filter1d(b, fps * 0.25)
    rise = np.concatenate([[0], np.diff(b)])
    cuts, reach = sorted(round(e["at"] * fps) for e in out), max(2, int(fps * 0.1))

    def lifted(i):
        """How much brighter it gets, within one shot: that the next shot is brighter is no flash, unless it falls back at once."""
        if i in cuts:
            jump = b[i:i + 2].max() - b[max(0, i - 1)]
            if jump > 0 and b[i:i + 2].max() - b[i:i + int(fps * 0.3)].min() > max(0.06, 0.2 * jump):
                return jump
        first, last = max([c for c in cuts if c <= i], default=0), min([c for c in cuts if c > i], default=len(b))
        return b[i:min(last, i + reach)].max() - b[max(first, i - 2):i + 1].min()
    lift = np.array([lifted(i) for i in range(len(b))])
    for i in np.argsort(-lift):
        if lift[i] < 0.07:
            break
        if far(i, ("flash",), 0.25):
            k = i + int(np.argmax(b[i:i + 2])) if i in cuts else i + int(np.argmax(rise[i:min([c for c in cuts if c > i], default=len(b))][:reach]))
            out.append({"at": round(float(k / fps), 3), "kind": "flash", "force": round(float(min(1, lift[i] / 0.45)), 2)})
    sh, v, w = m["shift"], m["vivid"], m["white"]
    usual = median_filter(sh, 11, mode="nearest") + 0.01
    for i in np.argsort(-sh):  # everything different from one picture to the next, though it is no cut: a camera snap, an effect that ends
        if sh[i] < 0.3:
            break
        if sh[i] > 2.4 * usual[i] and far(i, ("cut", "flash", "snap"), 0.08):
            out.append({"at": round(float(i / fps), 3), "kind": "snap", "force": round(float(min(1, sh[i])), 2)})
    k, i = max(2, int(fps * 0.1)), 1
    while i < len(v):  # black and white for a while: the world holds its breath
        if v[i] < 0.03 and v[max(0, i - k):i].max() > 0.06 and b[i] > 0.03 and v[i:i + k].max() < 0.03:
            j = i
            while j < len(v) and v[j] < 0.03:
                j += 1
            out.append({"at": round(float(i / fps), 3), "kind": "colourless", "until": round(float(j / fps), 3), "force": 0.6})
            i = j
        i += 1
    k = max(2, int(fps * 0.15))
    grow = np.array([w[min(i + k, len(w) - 1)] - w[max(0, i - 1):i + 1].max() for i in range(len(w))])
    for i in np.argsort(-grow):  # a small white glint, too small to be a flash
        if grow[i] < 0.012:
            break
        if grow[i] > 3 * w[max(0, i - 1):i + 1].max() + 0.004 and far(i, ("flash", "cut", "gleam", "snap"), 0.3):
            out.append({"at": round(float((i + k / 3) / fps), 3), "kind": "gleam", "force": round(float(min(1, grow[i] / 0.1)), 2)})
    share = m["colour"] / np.maximum(m["colour"].sum(1, keepdims=True), 1e-6)
    k = max(2, int(fps * 0.13))
    turn = np.concatenate([np.zeros(k), np.abs(share[k:] - share[:-k]).sum(1)]) * np.clip(b / 0.06, 0, 1)
    for i in np.argsort(-turn):  # the light turns another colour without getting brighter: new magic, a second element
        if turn[i] < 0.2:
            break
        if far(i, ("flash", "cut", "snap", "colourless", "hue"), 0.25) and abs(share[i] - 1 / 3).sum() > 0.12:
            j = max(0, i - k)
            step = np.abs(np.diff(share[j:i + 1], axis=0)).sum(1)
            out.append({"at": round(float((j + 1 + int(np.argmax(step))) / fps), 3), "kind": "hue", "to": hue(m["colour"][i]), "force": round(float(min(1, turn[i] / 0.5)), 2)})
    moving = d.copy()
    for e in out:  # the jump of a cut is not movement
        if e["kind"] == "cut":
            i = round(e["at"] * fps)
            moving[max(0, i):i + 1] = min(moving[max(0, i - 1)], moving[min(len(d) - 1, i + 1)])
    s = gaussian_filter1d(moving, fps * 0.03)
    back = max(2, int(fps * 0.12))
    onset = np.maximum(0, s - np.min([np.concatenate([np.full(k, s[0]), s])[:len(s)] for k in range(1, back + 1)], 0))
    onset = onset * np.array([far(i, ("flash", "cut"), 0.2) for i in range(len(onset))])
    for i in np.argsort(-onset):
        if onset[i] < max(0.012, 0.22 * onset.max()):
            break
        if far(i, ("burst",), 0.14):
            out.append({"at": round(float(max(0, i / fps - 0.03)), 3), "kind": "burst", "force": round(float(min(1, onset[i] / 0.15)), 2)})
    calm = gaussian_filter1d(d, fps * 0.15) < 0.3 * np.median(d + 1e-6) + 0.002
    i = 0
    while i < len(calm):
        if calm[i]:
            j = i
            while j < len(calm) and calm[j]:
                j += 1
            if j - i > fps * 0.35:
                out.append({"at": round(i / fps, 3), "kind": "calm", "until": round(j / fps, 3), "force": 0})
            i = j
        else:
            i += 1
    dark = b < 0.02
    if dark[0]:
        out.append({"at": 0.0, "kind": "black", "until": round(float(np.argmin(dark) if not dark.all() else len(dark)) / fps, 3), "force": 0})
    _ = slow
    return sorted(out, key=lambda e: e["at"])


def hue(c) -> str:
    h, _, _ = colorsys.rgb_to_hsv(*(float(x) for x in c))
    return next(n for top, n in ((0.04, "red"), (0.11, "orange"), (0.19, "gold"), (0.44, "green"), (0.54, "cyan"), (0.70, "blue"), (0.80, "violet"), (0.93, "pink"), (1.01, "red")) if h <= top)


def label(e: dict) -> str:
    return e.get("name") or (f"turns {e['to']}" if e["kind"] == "hue" else e["kind"])


def sharpen(video: Path, ev: list[dict], fps: float) -> None:
    """Moments are found at 30 pictures a second. An ear notices half of that, so each is moved to the exact picture where it happens."""
    if fps < 45:
        return
    f = frames(video, fps, 96).astype(np.float32) / 255
    grey = f @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    rise = np.concatenate([[0], np.diff(grey.mean((1, 2)))])
    move = np.concatenate([[0], np.abs(np.diff(f, axis=0)).mean((1, 2, 3))])
    for e in ev:
        v = rise if e["kind"] == "flash" else move if e["kind"] in ("cut", "snap", "colourless") else None
        if v is not None:
            a, b = max(1, round((e["at"] - 0.06) * fps)), min(len(v), round((e["at"] + 0.045) * fps) + 1)
            if b > a:
                e["at"] = round(float((a + int(np.argmax(v[a:b]))) / fps), 3)


def sheets(video: Path, out: Path, name: str, secs: float, marks: list[dict], step: float = 0.2, columns: int = 5, width: int = 380, rows: int = 6, start: float = 0.0, numbers: tuple[int, int, int] | None = None) -> list[Path]:
    """Pages of pictures, `step` seconds apart, each stamped with its time and with anything that was measured there."""
    pics = frames(video, 1 / step, width, numbers=numbers)
    digits = 3 if step < 0.04 else 2
    made, per = [], columns * rows
    for p in range(0, len(pics), per):
        part = pics[p:p + per]
        h = part.shape[1]
        img = Image.new("RGB", (columns * width, ((len(part) - 1) // columns + 1) * (h + 22)), PAPER)
        d = ImageDraw.Draw(img)
        for i, f in enumerate(part):
            x, y, t = (i % columns) * width, (i // columns) * (h + 22), start + (p + i) * step
            img.paste(Image.fromarray(f), (x, y + 22))
            d.text((x + 6, y + 2), f"{t:.{digits}f}", INK, font(15))
            here = [e for e in marks if t - step / 2 <= e["at"] < t + step / 2]
            if here:
                d.text((x + 60, y + 3), "  ".join(f"{label(e)} {e['at']:.2f}" for e in here)[:42], HOT, font(13))
        made.append(save(img, out / f"{name}-{p // per + 1}.jpg"))
    return made


def graph(m: dict, marks: list[dict], secs: float, title: str, width: int = 1400) -> Image.Image:
    img = Image.new("RGB", (width, 250), PAPER)
    d = ImageDraw.Draw(img)
    d.text((10, 6), title, INK, font(15))
    for k, (what, y, c) in enumerate((("movement", 120, (140, 200, 255)), ("brightness", 215, (255, 214, 140)))):
        v = m["motion"] if k == 0 else m["bright"]
        v = v / max(np.percentile(v, 99.5), 1e-6)
        pts = [(60 + i / len(v) * (width - 80), y - 72 * min(1, a)) for i, a in enumerate(v)]
        d.line(pts, c, 2)
        d.text((6, y - 14), what, DIM, font(11))
    for i, e in enumerate(marks):
        x = 60 + e["at"] / secs * (width - 80)
        if "until" in e:
            d.line([(x, 226), (60 + e["until"] / secs * (width - 80), 226)], DIM, 4)
            continue
        d.line([(x, 34), (x, 222)], HOT if e["kind"] != "cut" else DIM, 1)
        d.text((x + 3, 28 + 13 * (i % 3)), f"{label(e)} {e['at']:.2f}", HOT if e["kind"] != "cut" else DIM, font(11))
    step = next(s for s in (0.25, 0.5, 1, 2, 5, 10) if secs / s <= 24)
    for k in range(int(secs / step) + 1):
        d.text((60 + k * step / secs * (width - 80), 232), f"{k * step:g}", DIM, font(11))
    return img


def named(effect: Path) -> list[dict]:
    """The moments a Flame FX effect already knows by name. Read straight from its file, so Flame FX itself need not be installed."""
    d = json.loads(Path(effect).read_text(encoding="utf-8"))
    m = {x["id"]: x for x in d.get("markers", [])}

    def at(i: str, deep: int = 0) -> float:
        x = m[i]
        return float(x["time"]) if "time" in x else at(x["after"], deep + 1) + float(x.get("offsetSeconds", 0)) if deep < 50 and x.get("after") in m else 0.0
    return [{"at": round(at(i), 3), "kind": "marker", "name": i, "force": 1} for i in m if i != "start"]


def study(video: Path, out: Path, name: str, effect: Path | None = None, step: float | None = None) -> dict:
    info = about(video)
    m = measure(video)
    secs = m["count"] / m["fps"]
    ev = events(m)
    if secs <= 40:
        sharpen(video, ev, min(60.0, info.get("fps") or 30.0))
    marks = sorted((named(effect) if effect else []) + ev, key=lambda e: e["at"])
    step = step or (0.1 if secs <= 8 else 0.2 if secs <= 16 else 0.5 if secs <= 40 else 1.0)
    pages = [save(graph(m, marks, secs, f"{name}: movement, brightness and what was found"), out / f"{name}-timeline.jpg"), *sheets(video, out, name, secs, marks, step)]
    data = {"clip": str(video), "seconds": round(info["seconds"] or secs, 3), "fps": info.get("fps"), "size": [info.get("width"), info.get("height")], "hasSound": "codec" in info, "events": marks, "pages": [str(p) for p in pages]}
    (out / f"{name}.json").write_text(json.dumps(data, indent=1), encoding="utf-8")
    return data
