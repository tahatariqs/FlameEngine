"""Looking at moving pictures: strips an agent can read, plain measurements, and what they say is weak.

Nothing here decides whether an effect is good. It shows every moment in order and points at the places where something is measurably
off (nothing moves, the picture is empty, the hit has no quiet before it), so that whoever looks knows where to look first."""
from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import tools
from .core import FlameError

font = ImageFont.load_default
FPS = 20  # everything is measured at the same rate, so two movies can be compared


def decode(path: Path, size=(480, 270), fps: float | None = FPS, span=None) -> np.ndarray:
    exe = tools.find("ffmpeg")
    if not exe:
        raise FlameError("ffmpeg is needed to look at a movie.", "missing-tool", status="unsupported")
    if not Path(path).is_file():
        raise FlameError(f"There is no movie at '{path}'.", "missing-file", str(path))
    cut = (["-ss", str(span[0])] if span else []) + ["-i", str(path)] + (["-t", str(span[1] - span[0])] if span else [])
    w, h = size
    r = subprocess.run([str(exe), "-nostdin", "-v", "error", *cut, "-vf", (f"setpts=PTS-0.002/TB,fps={fps}:round=up," if fps else "") + f"scale={w}:{h}:force_original_aspect_ratio=decrease:flags=area,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    f = np.frombuffer(r.stdout, np.uint8)
    if not len(f) or len(f) % (w * h * 3):
        raise FlameError(f"'{Path(path).name}' could not be read as a movie.", "invalid-movie", str(path), r.stderr.decode("utf-8", "replace")[-200:])
    return f.reshape(-1, h, w, 3)


# --- measuring ------------------------------------------------------------------------------------------------------------------------
def measure(frames: np.ndarray, fps: float = FPS, named: dict | None = None) -> dict:
    """Per-frame curves and their summary. All values are plain picture facts: share of pixels, or mean change between frames.
    `named` are the moments the author marked: one called hit, impact, boom ... is the main hit, whatever flashes elsewhere."""
    n, h, w = frames.shape[:3]
    f = frames[:, :: max(1, h // 90), :: max(1, w // 160)].astype(np.float32)
    top, low = f.max(3), f.min(3)
    step = np.concatenate([[0.0], np.abs(np.diff(f, axis=0)).mean((1, 2, 3))]) if n > 1 else np.zeros(n)
    step = step * (fps / FPS)
    luma = f.mean((1, 2, 3))
    k = np.ones(3) / 3
    smooth = np.convolve(np.pad(step, 1, mode="edge"), k, "valid") if n > 2 else step
    hits = _hits(step, luma, fps)
    return {"fps": fps, "frames": n, "seconds": round(n / fps, 2), "motion": step, "smooth": smooth, "luma": luma, "bright": (top > 225).mean((1, 2)), "white": (low > 235).mean((1, 2)), "lit": (top > 64).mean((1, 2)),
            "vivid": ((top - low) > 140).mean((1, 2)), "hues": _hues(f), "hits": hits, "main": _marked(named, hits, n / fps) or _main(step, luma, hits, fps), "look": _look(f),
            "mean": {"motion": round(float(step[step < 25].mean()) if (step < 25).any() else 0, 2), "bright": round(float((top > 225).mean()) * 100, 1), "lit": round(float((top > 64).mean()) * 100, 1), "vivid": round(float(((top - low) > 140).mean()) * 100, 1), "luma": round(float(luma.mean()), 1)}}


def _hits(step, luma, fps) -> list[float]:
    """The moments when the whole picture changes at once, strongest first within half a second."""
    out: list[tuple[float, float]] = []
    q = max(1, round(0.1 * fps))
    rise = np.concatenate([np.zeros(q), luma[q:] - luma[:-q]]) if len(luma) > q else np.zeros(len(luma))
    score = step + 1.2 * np.maximum(rise, 0)  # light arriving counts for more than a cut to another camera
    for i in np.argsort(-score):
        if score[i] < max(14.0, 2.2 * float(np.median(score))) or len(out) >= 6:
            break
        t = float(i / fps)
        if all(abs(t - q) > 0.5 for q, _ in out):
            out.append((t, float(score[i])))
    return [round(t, 2) for t, _ in sorted(out)]


def _marked(named, hits, seconds) -> float | None:
    """The hit the author named, moved onto the measured one beside it."""
    for word in ("hit", "impact", "boom", "strike", "slam", "break", "blast", "drop"):
        for name, t in (named or {}).items():
            if word in name.lower() and 0 < t < seconds - 0.1:
                return min((h for h in hits if abs(h - t) < 0.2), key=lambda h: abs(h - t), default=round(float(t), 2))
    return None


def _look(f) -> np.ndarray:
    """A small colour thumbnail per frame, to find moments that look unlike the others: a frozen grey world, an inverted flash."""
    n, h, w = f.shape[:3]
    q = f[:, :h // 3 * 3, :w // 4 * 4].reshape(n, 3, h // 3, 4, w // 4, 3).mean((2, 4))
    return np.concatenate([q.reshape(n, -1) / 3.5, (q.max(3) - q.min(3)).reshape(n, -1)], 1)


def _main(step, luma, hits, fps) -> float | None:
    """The hit that matters: the one that brings the most light and movement with it."""
    q = lambda t: round(t * fps)
    worth = lambda t: float(luma[q(t):q(t) + round(0.5 * fps)].mean() - luma[max(0, q(t) - round(0.3 * fps)):max(1, q(t) - 1)].mean()) + float(step[q(t):q(t) + round(0.3 * fps)].mean())
    return max(hits, key=worth, default=None)


def _hues(f) -> list[tuple[str, float]]:
    """Which colour families the light is made of, as shares of all clearly coloured pixels."""
    names = ("red", "orange", "yellow", "green", "teal", "blue", "violet", "pink")
    edge = np.array([15, 40, 68, 165, 200, 250, 290, 345])
    p = f[:: max(1, len(f) // 40)].reshape(-1, 3)
    mx, mn = p.max(1), p.min(1)
    p, mx, mn = p[(mx - mn > 60) & (mx > 70)], None, None
    if not len(p):
        return []
    mx, mn = p.max(1), p.min(1)
    d = mx - mn
    r, g, b = p.T
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    i = np.searchsorted(edge, h) % 8
    share = np.bincount(i, d, 8) / d.sum()
    return [(names[k], round(float(share[k]), 2)) for k in np.argsort(-share) if share[k] > 0.05]


def _spans(mask, fps, least) -> list[tuple[float, float]]:
    out, a = [], None
    for i, m in enumerate([*mask, False]):
        if m and a is None:
            a = i
        elif not m and a is not None:
            if (i - a) / fps >= least:
                out.append((round(a / fps, 2), round(i / fps, 2)))
            a = None
    return out


def notes(m: dict, ref: dict | None = None, real=False) -> list[dict]:
    """What the numbers say is weak, as {at, what, try}. The reference, when there is one, sets the bar; otherwise strong effects do. `real` = a scene that shall look like a camera filmed it: it is not told to glow more, to fill the picture or to freeze."""
    fps, out = m["fps"], []
    say = lambda at, what, fix: out.append({"at": at, "what": what, "try": fix})
    T, sm = m["seconds"], m["smooth"]
    bar = ref["mean"] if ref else {"motion": 9.0, "bright": 5.0, "lit": 30.0, "vivid": 6.0}
    still = [q for q in _spans(sm < (0.9 if not ref else max(0.6, 0.12 * bar["motion"])), fps, 0.55)]
    if real and not ref:
        for a, b in [q for q in still if q[1] - q[0] > 1.5][:4]:
            say([a, b], f"Almost nothing moves for {b - a:.1f} s.", "Let the smoke drift, a flame lick, the camera breathe (s.handheld), or cut earlier.")
        if not m["hits"]:
            say([0, T], "There is no moment when the whole picture changes.", "Go closer with the camera, and let the flash light the street, the people and the walls: a real one does.")
        for a, b in _spans(m["lit"] < 0.03, fps, 0.6)[:3]:
            say([a, b], f"The picture is almost black for {b - a:.1f} s.", "A street at night has lamps, windows and a sky.")
        for a, b in _spans(m["white"] > 0.45, fps, 0.12)[:3]:
            say([a, b], f"The picture is burnt out to white for {b - a:.2f} s.", "A real flash is one or two pictures long, and one still sees the thing it comes out of.")
        return out
    for a, b in still[:4]:
        say([a, b], f"Almost nothing moves for {b - a:.1f} s.", "Keep something alive: a slow camera drift, a pose that breathes, sparks, a ring that keeps turning. A quiet beat before a hit should last 0.2 to 0.4 s, not longer.")
    if m["mean"]["motion"] < 0.8 * bar["motion"]:
        say([0, T], f"There is less movement than in {'the reference' if ref else 'strong effects'} ({m['mean']['motion']:g} against {bar['motion']:g}).", "Move the camera with the action, add shake and punch at hits, let shapes overshoot, whip and spin, and throw more debris.")
    if not m["hits"]:
        say([0, T], "There is no moment when the whole picture changes: nothing lands.", "Give the move one big hit: a quiet dark beat, s.impact_frame, then flash, rays, feathers or a fireball, rings, a debris storm and shake together.")
    big = m["main"]
    if big is not None and big > 0.5:
        i = round(big * fps)
        before, base = sm[max(0, i - int(0.35 * fps)):max(1, i - 2)], max(1.0, m["mean"]["motion"])
        if len(before) and float(before.min()) > 0.75 * base and float(m["luma"][max(0, i - 6):max(1, i - 1)].min()) > 0.6 * m["mean"]["luma"]:
            say([round(max(0, big - 0.4), 2), big], "The big hit has no quiet before it, so it feels smaller than it is.", "Leave 0.2 to 0.4 s of dark and near stillness right before it: s.dim, everything pulled into one point, one star.")
        after = m["lit"][min(len(m["lit"]) - 1, i + int(0.8 * fps)):]
        if len(after) > fps * 0.4 and float(np.mean(after)) < 0.10:
            say([round(big + 0.8, 2), T], "After the hit the picture is nearly empty.", "Leave a mark: a crater or glowing cracks, embers, coloured fog, rings still travelling, stones coming to rest, the camera drawing back to show it.")
    for a, b in _spans(m["lit"] < 0.03, fps, 0.6)[:3]:
        say([a, b], f"The picture is almost black for {b - a:.1f} s.", "A black beat works for 0.2 to 0.4 s. Outside it, keep a rim light on the people, a lit floor and something glowing.")
    for a, b in _spans(m["white"] > 0.45, fps, 0.18)[:3]:
        say([a, b], f"The picture is burnt out to white for {b - a:.2f} s, so nothing can be seen.", "Shorten the flash to 2 to 4 frames, or lower its power and let shapes show through it.")
    if m["mean"]["lit"] < 0.55 * bar["lit"]:
        say([0, T], f"The effect fills little of the picture ({m['mean']['lit']:g}% is lit; {'the reference has' if ref else 'strong effects have'} {bar['lit']:g}%).", "Make it bigger, 5 to 10 times the caster, bring the camera closer or lower, and light the floor and the fog around it.")
    if m["mean"]["bright"] < 0.6 * bar["bright"]:
        say([0, T], f"There is not much real light in it ({m['mean']['bright']:g}% of the picture glows; {'the reference has' if ref else 'strong effects have'} {bar['bright']:g}%).", "Raise power on the hottest shapes, add s.glow and s.star behind them, and put white-hot cores inside coloured edges.")
    if m["hues"] and m["hues"][0][1] > 0.93:
        say([0, T], f"Everything is {m['hues'][0][0]}.", "Give a second colour one job: the floor, the aftermath, or the edge of each stroke. Fire against blue, gold against violet, red against teal.")
    edges = [0.0, *m["hits"], T]
    for a, b in zip(edges, edges[1:]):
        c = sm[int((a + 0.25) * fps):int((b - 0.15) * fps)]
        if len(c) > 1.1 * fps and 1.2 < c.mean() < 1.1 * bar["motion"] and c.std() / c.mean() < 0.12:
            say([round(a + 0.25, 2), round(b - 0.15, 2)], "It all moves at one even speed here, which reads as stiff.", "Break it into beats: wind up, burst, overshoot, settle. Use expo-out, back-out and elastic-out, and make every turn or strike faster than the one before.")
    if ref:
        for a, b in _worst(m, ref):
            say([a, b], "The reference is far livelier in this stretch.", "Put both strips next to each other here and list what moves in the reference that does not move in yours.")
    return out


def _worst(m, ref) -> list[tuple[float, float]]:
    n = 12
    f = lambda x: np.array([s.mean() for s in np.array_split(np.minimum(x["motion"], 40), n)])
    a, b = f(m), f(ref)
    bad = [i for i in np.argsort(a - b) if a[i] < 0.35 * b[i] and b[i] > 4][:2]
    return [(round(i * m["seconds"] / n, 2), round((i + 1) * m["seconds"] / n, 2)) for i in sorted(bad)]


# --- strips an agent can look at --------------------------------------------------------------------------------------------------------
def strips(frames: np.ndarray, out: Path, name: str, fps: float = FPS, every: float = 0.1, t0: float = 0.0, cols=5, rows=6, title="", width=384) -> list[Path]:
    """The whole movie in order as a few labelled sheets: read them left to right like a comic and you have seen it move."""
    pick = np.unique(np.clip(np.round(np.arange(0, len(frames) / fps, every) * fps).astype(int), 0, len(frames) - 1))
    h = round(width * frames.shape[1] / frames.shape[2])
    files, per, ft = [], cols * rows, font(15)
    for p in range(0, len(pick), per):
        part = pick[p:p + per]
        r = -(-len(part) // cols)
        im = Image.new("RGB", (cols * (width + 6) + 6, r * (h + 24) + 30), (20, 22, 28))
        d = ImageDraw.Draw(im)
        d.text((8, 6), f"{title}   {p // per + 1} of {-(-len(pick) // per)}   read left to right", fill=(200, 205, 215), font=ft)
        for i, q in enumerate(part):
            x, y = 6 + (i % cols) * (width + 6), 30 + (i // cols) * (h + 24)
            im.paste(Image.fromarray(frames[q]).resize((width, h), Image.LANCZOS), (x, y))
            d.text((x + 2, y + h + 2), f"{t0 + q / fps:.2f} s", fill=(235, 238, 245), font=ft)
        f = out / (f"{name}-{p // per + 1}.jpg")
        f.parent.mkdir(parents=True, exist_ok=True)
        im.save(f, quality=88)
        files.append(f)
    return files


def pairs(mine: np.ndarray, ref: np.ndarray, out: Path, fps: float = FPS, count=16, match: list[tuple[float, float]] | None = None, width=460, names=("reference", "ours")) -> list[Path]:
    """Reference above, ours below, at matching moments: the same share of the way through, or bent through the pairs in `match`."""
    A, B = len(ref) / fps, len(mine) / fps
    pts = sorted([(0.0, 0.0), *(match or []), (A, B)])
    x, y = [p[0] for p in pts], [p[1] for p in pts]
    cols, files, ft = 4, [], font(15)
    h = round(width * 9 / 16)
    ts = np.linspace(0.02 * A, 0.98 * A, count)
    for p in range(0, count, 8):
        part = ts[p:p + 8]
        r = -(-len(part) // cols)
        im = Image.new("RGB", (cols * (width + 6) + 6, r * (2 * h + 50) + 6), (20, 22, 28))
        d = ImageDraw.Draw(im)
        for i, t in enumerate(part):
            q = float(np.interp(t, x, y))
            X, Y = 6 + (i % cols) * (width + 6), 6 + (i // cols) * (2 * h + 50)
            for j, (f, s, lab) in enumerate(((ref, t, names[0]), (mine, q, names[1]))):
                im.paste(Image.fromarray(f[min(len(f) - 1, round(s * fps))]).resize((width, h), Image.LANCZOS), (X, Y + j * (h + 20)))
                d.text((X + 2, Y + j * (h + 20) + h + 1), f"{lab}  {s:.2f} s", fill=(255, 196, 92) if j == 0 else (150, 220, 255), font=ft)
        f = out / f"side-by-side-{p // 8 + 1}.jpg"
        f.parent.mkdir(parents=True, exist_ok=True)
        im.save(f, quality=88)
        files.append(f)
    return files


def moments(m: dict, n: int = 8) -> list[float]:
    """The times most worth a big still: just before, on and after the main hit, on the next one, the opening, what is left at the end,
    and then whatever looks least like the ones already chosen, so that a quiet part or another world is judged as well."""
    T = m["seconds"]
    big = [m["main"], *[t for t in m["hits"] if t != m["main"]]][:2] if m["hits"] else []
    want = [0.08 * T, *[x for t in big[:1] for x in (t - 0.12, t + 0.12, t + 0.55)], *[t + 0.12 for t in big[1:]], 0.93 * T]
    out: list[float] = []
    for t in want:
        t = round(min(max(0.0, t), T - 0.05), 2)
        if len(out) < n and all(abs(t - q) > 0.08 for q in out):
            out.append(t)
    look, fps = m["look"], m["fps"]
    times = np.arange(len(look)) / fps
    calm = np.minimum(1, 6 / np.maximum(m["smooth"], 1e-3))  # a still from the middle of a cut or a flash shows nothing
    while len(out) < n:
        apart = np.abs(times[:, None] - np.array(out)[None]).min(1)
        if apart.max() < 0.3:
            break
        unlike = np.linalg.norm(look[:, None] - look[[min(len(look) - 1, round(t * fps)) for t in out]][None], axis=2).min(1)
        out.append(round(float(times[int(((unlike + 40 * apart / T) * calm * (apart >= 0.3)).argmax())]), 2))
    return sorted(out)


def summary(m: dict) -> str:
    q = m["mean"]
    return (f"{m['seconds']:g} s, movement {q['motion']:g}, glowing {q['bright']:g}%, lit {q['lit']:g}%, vivid {q['vivid']:g}%, " + ("hits at " + ", ".join(f"{t:g}" for t in m["hits"]) + f" s (main {m['main']:g})" if m["hits"] else "no hits") +
            ", colours " + (" ".join(f"{n} {round(s * 100)}%" for n, s in m["hues"][:4]) or "none"))
