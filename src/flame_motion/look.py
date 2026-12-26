"""Pictures and films of a move, drawn on the processor. They judge poses, timing and arcs; they are not what Roblox renders."""
from __future__ import annotations

import math
import multiprocessing
import os
import shutil
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from flame.core import FlameError
from flame.motion import R15, SIZES, STAND, compile_clip, forward, solve_clip
from flame.raster import Canvas, box_triangles
from flame.xform import CF, axis_angle, look_at, unit

from .kit import WEAPONS

SKIN, LEFT, RIGHT, LEGS, SHOE = (0.95, 0.80, 0.60), (0.95, 0.52, 0.22), (0.20, 0.52, 0.86), (0.23, 0.25, 0.33), (0.12, 0.13, 0.17)
GRIP = axis_angle((1, 0, 0), math.radians(-33))  # a held thing points this way out of the hand
VIEWS = {"front": (-38, 9), "side": (90, 6), "back": (152, 16)}  # degrees round the character, 0 is straight in front, and degrees up


def color(j: str):
    side = LEFT if j.startswith("Left") else RIGHT
    if j == "Neck" or j.endswith("Wrist"):
        return SKIN
    if j.endswith("Ankle"):
        return tuple(0.45 * c + 0.05 for c in side)
    if "Shoulder" in j or "Elbow" in j:
        return side if "Shoulder" in j else tuple(min(1, 0.8 * c + 0.2) for c in side)
    if "Hip" in j or "Knee" in j:
        return tuple(0.55 * a + 0.45 * b for a, b in zip(side, LEGS))
    return (0.62, 0.66, 0.78) if j == "Waist" else (0.34, 0.37, 0.48)


class Film:
    """A compiled clip with the way it travels, ready to be drawn at any time."""

    def __init__(self, clip: dict, facts: dict):
        self.clip, self.facts = compile_clip(clip), facts
        self.seconds, self.loop = self.clip["duration"], self.clip["loop"]
        self.weapon = facts.get("weapon")
        self.road = facts.get("travel") or []
        self.speed = facts.get("speed", 0.0)
        self.still: dict = {}
        self.poses: dict = {}

    def root(self, t: float) -> CF:
        if self.speed:
            return CF((0, STAND, 0))
        if not self.road:
            return CF((0, STAND, 0))
        ts = [r[0] for r in self.road]
        x, f, a = (float(np.interp(t, ts, [r[i] for r in self.road])) for i in (1, 2, 3))
        return CF((x, STAND, -f), axis_angle((0, 1, 0), math.radians(a)))

    def parts(self, t: float) -> dict:
        k = round(t, 4)
        if k not in self.poses:
            self.poses[k] = forward(solve_clip(self.clip, t % self.seconds if self.loop else t), root=self.root(t))[1]
        return self.poses[k]

    def boxes(self, t: float):
        P = self.parts(t)
        for j in R15:
            yield P[j], np.array(SIZES[j]) * (0.9 if j[-5:] in ("Elbow", "tKnee") else 0.95), color(j)
        yield P["Neck"] * CF((0, 0.1, -0.6)), (0.86, 0.24, 0.06), (0.10, 0.11, 0.15)  # the eyes: which way the head looks
        if self.weapon and t >= self.facts.get("armedFrom", 0):
            grip = P["RightWrist"] * CF((0, 0, 0), GRIP)
            for size, along, col in WEAPONS[self.weapon][0]:
                yield grip * CF((0, 0, -along)), size, tuple(int(col[i:i + 2], 16) / 255 for i in (1, 3, 5))

    def tip(self, t: float) -> np.ndarray:
        """The point that draws the arc: the end of the weapon, or the hand."""
        P = self.parts(t)["RightWrist"]
        return (P * CF((0, 0, 0), GRIP)).at((0, 0, -max(a + s[2] / 2 for s, a, _ in WEAPONS[self.weapon][0]))) if self.weapon else P.p

    def frame(self) -> np.ndarray:
        """Points round everything the body does: what a camera has to see."""
        pts = []
        for i in range(25):
            t = self.seconds * i / 24
            pts += [q.p + np.array([dx, dy, dx]) for j, q in self.parts(t).items() if j in ("Neck", "LeftWrist", "RightWrist", "LeftAnkle", "RightAnkle", "Root") for dx, dy in ((-0.9, -0.4), (0.9, 0.7))]
            if self.weapon and t >= self.facts.get("armedFrom", 0):
                pts.append(self.tip(t))
        return np.array(pts)

    def near(self, t: float, half: float, ease: float = 0.0) -> np.ndarray:
        """What a camera sees that goes along with the body: `half` studs to every side of it, moving softly with `ease` seconds."""
        ts = [min(self.seconds, max(0.0, t + ease * k / 4)) for k in range(-4, 5)] if ease else [t]
        c = np.mean([self.parts(q)["Root"].p for q in ts], axis=0)
        c[1] = max(c[1], half - 0.6)
        return c + half * np.array([[x, y, z] for x in (-0.7, 0.7) for y in (-1, 1) for z in (-0.7, 0.7)])


def _far(pts: np.ndarray) -> float:
    """How far the move spreads, in studs."""
    return float((pts.max(0) - pts.min(0)).max())


def draw(f: Film, t: float, view="front", w=320, h=320, arc: float = 0.0, stage="dusk", over=1, frame=None, soft=False) -> np.ndarray:
    turn, up = VIEWS[view] if isinstance(view, str) else view
    pts = f.frame() if frame is None else frame
    a, e = math.radians(turn), math.radians(up)
    fov = 30
    back = np.array([math.sin(a) * math.cos(e), math.sin(e), -math.cos(a) * math.cos(e)])  # from the middle to the camera
    right = np.array([-back[2], 0, back[0]]) / math.hypot(back[0], back[2])
    up_ = np.cross(back, right)
    span = lambda ax: ((pts @ ax).min(), (pts @ ax).max())
    (x0, x1), (y0, y1) = span(right), span(up_)
    c = right * (x0 + x1) / 2 + up_ * (y0 + y1) / 2 + back * float((pts @ back).mean())
    tan = math.tan(math.radians(fov) / 2)
    q = pts - c
    far = max(9.0, float(np.max(np.maximum(np.abs(q @ right) * h / w, np.abs(q @ up_)) / tan * 1.06 + q @ back)))
    eye = c + far * back
    eye[1] = max(eye[1], 0.6)
    k = (view, w * over, h * over, stage, tuple(np.round(eye, 3)))
    cam = look_at(eye, c)
    cv = Canvas(w * over, h * over, cam, fov, stage)
    if k not in f.still:
        if soft:  # a camera that moves needs a new floor for every picture, and half the detail is plenty for one that rushes by
            far_ = Canvas((w * over + 1) // 2, (h * over + 1) // 2, cam, fov, stage)
            far_.background(0.0)
            big = lambda a: np.repeat(np.repeat(a, 2, 0), 2, 1)[:h * over, :w * over]
            cv.img, cv.z = big(far_.img).copy(), big(far_.z).copy()
        else:
            cv.background(0.0)
        f.still = {q: v for q, v in list(f.still.items())[-3:]} | {k: (cv.img.copy(), cv.z.copy())}
    cv.img, cv.z = (x.copy() for x in f.still[k])
    P = f.parts(t)
    for j, r in (("Root", 1.35), ("LeftAnkle", 0.72), ("RightAnkle", 0.72)):  # soft shadows show what stands on the floor
        p, high = P[j].p, max(0.0, P[j].p[1] - (2.0 if j == "Root" else 0.15))
        dark = 0.34 / (1 + 1.1 * high)
        for q in (1.0, 0.72):
            ring = [np.array([p[0] + r * q * math.cos(i * math.pi / 8), 0.012, p[2] + r * q * math.sin(i * math.pi / 8)]) for i in range(17)]
            for i in range(16):
                cv.triangle(np.array([[p[0], 0.012, p[2]], ring[i + 1], ring[i]]), (0, 0, 0), 1.0, dark * 0.5)
    for cf, s, col in f.boxes(t):
        for tri in box_triangles(cf, s):
            cv.triangle(tri, col)
    if arc:
        n = max(2, int(arc * 90))
        for i in range(n):
            q = t - arc * i / n
            if q >= 0 or f.loop:
                cv.sphere(f.tip(q), 0.06, (1.0, 0.25, 0.2) if stage == "day" else (1.0, 0.93, 0.45), 1.0, 0.9 * (1 - i / n) + 0.1)
    out = cv.finish()
    if over > 1:
        out = np.asarray(Image.fromarray(out).resize((w, h), Image.LANCZOS))
    return out


def _font(size):
    return ImageFont.load_default(size)


def moments(f: Film, n: int = 0) -> list[tuple[float, str]]:
    """The times worth a picture: every named moment, and the most different poses in between."""
    T = f.seconds
    n = n or max(8, min(16, round(T * 5.5)))
    want = {round(m["t"], 3): m["id"] for m in f.clip["markers"] if m["t"] <= T - (1e-3 if f.loop else 0)}
    if len(want) > n - 2:
        want = dict(sorted(want.items())[:n - 2])
    grid = [T * i / 60 for i in range(61 if not f.loop else 60)]
    feel = {t: np.concatenate([p.p for p in f.parts(t).values()]) for t in {*grid, *want}}
    chosen = {0.0: want.get(0.0, ""), **want} | ({} if f.loop else {T: ""})
    while len(chosen) < n:
        t = max(grid, key=lambda g: min(np.linalg.norm(feel[g] - feel.get(c, feel[min(grid, key=lambda q: abs(q - c))])) + 7.0 * min(abs(g - c), 0.25 * T) for c in chosen))
        if t in chosen:
            break
        chosen[t] = ""
    return sorted(chosen.items())


def sheet(f: Film, out: Path, n: int = 0, views=("front", "side"), size: int = 300, times=None, stage="day") -> Path:
    """One picture: moments from left to right, a row for every view, with the path of the hand or blade."""
    ts = [(t, "") for t in times] if times else moments(f, n)
    per = 8 if len(ts) > 8 else len(ts)
    fr = f.frame()
    along = _far(fr) > 11  # a move that covers ground: the pictures go along, so that the poses stay big enough to judge
    rows = math.ceil(len(ts) / per)
    W, H = per * size, rows * len(views) * size + rows * 26
    im = Image.new("RGB", (W, H), (16, 17, 22))
    d = ImageDraw.Draw(im)
    for i, (t, name) in enumerate(ts):
        r, c = divmod(i, per)
        y = r * (len(views) * size + 26)
        d.text((c * size + 8, y + 5), f"{t:.2f} s  {name}", fill=(255, 226, 140) if name else (190, 196, 210), font=_font(15))
        high = f.parts(t)["Root"].p[1] - STAND
        if along and high > 1.5:
            d.text(((c + 1) * size - 8, y + 5), f"{high:.0f} studs up", fill=(140, 200, 255), font=_font(15), anchor="ra")
        for k, v in enumerate(views):
            im.paste(Image.fromarray(draw(f, t, v, size - 4, size - 4, arc=0.22, frame=f.near(t, 3.9 + (1.6 if f.weapon else 0)) if along else fr, stage=stage)), (c * size + 2, y + 26 + k * size))
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, quality=90)
    return out


def _best_second(f: Film) -> tuple[float, float]:
    """The stretch round the last blow, landing or release; without one, round the fastest hand."""
    if f.seconds <= 1.7:
        return 0.0, f.seconds
    at = [m["t"] for m in f.clip["markers"] if m["id"].split("-")[0] in ("hit", "cast", "release", "floor", "land", "drawn", "strike")]
    n = 60
    mid = at[-1] if at else f.seconds * max(range(1, n), key=lambda i: np.linalg.norm(f.tip(f.seconds * i / n) - f.tip(f.seconds * (i - 1) / n))) / n
    a = min(max(0.0, mid - 0.7), f.seconds - 1.4)
    return a, a + 1.4


def _strip(job) -> list[bytes]:
    """Some frames of a film, ready to be written. Runs in a process of its own."""
    f, times, views, w0, h, w, stage, title, wide = job
    out, whole = [], f.frame()
    for t, label in times:
        fr = whole if wide <= 11 else f.near(t, min(5.2, wide * 0.42), 0.3)
        row = np.concatenate([draw(f, t, v, w0, h, arc=0.12, stage=stage, frame=fr, soft=wide > 11) for v in views], 1)
        if row.shape[1] < w:
            row = np.pad(row, ((0, 0), (0, w - row.shape[1]), (0, 0)))
        im = Image.fromarray(row)
        d = ImageDraw.Draw(im)
        d.text((24, 20), title, fill=(20, 26, 40), font=_font(26))
        d.text((24, 54), label, fill=(40, 50, 70), font=_font(18))
        out.append(np.asarray(im).tobytes())
    return out


def film(f: Film, out: Path, title: str = "", w=1280, h=720, fps=60, views=("front", "side"), plays=((1.0, 2), (0.25, 1)), stage="day") -> Path:
    """An .mp4 for a phone, from two sides: at full speed, then slowly the moment that matters most."""
    exe = shutil.which("ffmpeg")
    if not exe:
        raise FlameError("ffmpeg is needed to make a film.", "missing-tool", fix="flame setup, or make pictures only: flame motion make ID --no-film")
    out.parent.mkdir(parents=True, exist_ok=True)
    order: list[tuple] = []  # what is on screen, frame by frame
    for speed, times in plays:
        if f.loop:
            times = max(1, math.ceil((2.4 if speed == 1 else 1.0) / f.seconds)) if times else 0
        a, b = (0.0, f.seconds) if speed == 1 or f.loop else _best_second(f)
        n = max(1, round((b - a) / speed * fps)) + (0 if f.loop else round(fps * 0.35))
        held = 1 if speed > 0.6 else 2  # slow parts do not need sixty different pictures a second
        order += [(round(min(b, a + i // held * held / fps * speed), 4), speed) for _ in range(times) for i in range(n)]
    todo = [(t, v, f"{t:4.2f} s" + ("" if v == 1 else f"   {v:g}x speed")) for t, v in sorted(set(order), key=lambda q: (-q[1], q[0]))]
    size = 12
    f.still, f.poses = {}, {}
    jobs = [(f, [(t, s) for t, _, s in todo[i:i + size]], views, w // len(views), h, w, stage, title, _far(f.frame())) for i in range(0, len(todo), size)]
    work = Path(tempfile.mkdtemp(prefix="flame-film-"))
    raw = work / "frames"
    try:
        cores = max(1, min(8, (os.cpu_count() or 2)))
        with raw.open("wb") as g:
            if cores == 1 or len(jobs) < 3:
                for j in jobs:
                    g.writelines(_strip(j))
            else:
                with ProcessPoolExecutor(cores, mp_context=multiprocessing.get_context("spawn")) as pool:
                    for rows in pool.map(_strip, jobs):
                        g.writelines(rows)
        at = {(t, v): i for i, (t, v, _) in enumerate(todo)}
        p = subprocess.Popen([exe, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
        with raw.open("rb") as g:
            for k in order:
                g.seek(at[k] * w * h * 3)
                p.stdin.write(g.read(w * h * 3))
        p.stdin.close()
        if p.wait():
            raise FlameError("ffmpeg could not write the film.", "film", str(out))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return out


def preview_props(weapon: str | None) -> tuple[dict, list]:
    """The held thing for Flame FX's own preview."""
    if not weapon:
        return {}, []
    return {"grip": {"joint": "RightWrist", "offset": [0, 0, 0], "rotation": [-33, 0, 0]}}, [{"binding": "grip", "offset": [0, 0, -a], "size": list(s), "color": c} for s, a, c in WEAPONS[weapon][0]]




# --- scenes with several characters --------------------------------------------------------------------------------------------
_EYE, _WHITE = "#14161F", "#F4F1EA"
FACES = {  # boxes on the front of the head: size, (right, up, forward) from its middle, degrees to roll, colour
    "calm": [((0.17, 0.2, 0.05), (-0.26, 0.04, 0.6), 0, _EYE), ((0.17, 0.2, 0.05), (0.26, 0.04, 0.6), 0, _EYE), ((0.26, 0.05, 0.05), (0, -0.3, 0.6), 0, _EYE)],
    "focus": [((0.2, 0.15, 0.05), (-0.26, 0.02, 0.6), 0, _EYE), ((0.2, 0.15, 0.05), (0.26, 0.02, 0.6), 0, _EYE), ((0.3, 0.06, 0.06), (-0.27, 0.17, 0.6), -12, _EYE), ((0.3, 0.06, 0.06), (0.27, 0.17, 0.6), 12, _EYE), ((0.22, 0.05, 0.05), (0, -0.3, 0.6), 0, _EYE)],
    "angry": [((0.22, 0.17, 0.05), (-0.26, 0.0, 0.6), 0, _EYE), ((0.22, 0.17, 0.05), (0.26, 0.0, 0.6), 0, _EYE), ((0.34, 0.08, 0.06), (-0.26, 0.17, 0.6), -22, _EYE), ((0.34, 0.08, 0.06), (0.26, 0.17, 0.6), 22, _EYE), ((0.46, 0.13, 0.05), (0, -0.31, 0.6), 0, _WHITE), ((0.5, 0.04, 0.06), (0, -0.31, 0.6), 0, _EYE)],
    "grin": [((0.21, 0.12, 0.05), (-0.26, 0.04, 0.6), 0, _EYE), ((0.21, 0.12, 0.05), (0.26, 0.04, 0.6), 0, _EYE), ((0.32, 0.06, 0.06), (-0.27, 0.19, 0.6), -10, _EYE), ((0.32, 0.06, 0.06), (0.27, 0.19, 0.6), 10, _EYE), ((0.52, 0.12, 0.05), (0.02, -0.28, 0.6), 0, _WHITE), ((0.12, 0.05, 0.06), (-0.27, -0.2, 0.6), -40, _EYE), ((0.12, 0.05, 0.06), (0.3, -0.2, 0.6), 40, _EYE)],
    "shout": [((0.22, 0.18, 0.05), (-0.26, 0.06, 0.6), 0, _EYE), ((0.22, 0.18, 0.05), (0.26, 0.06, 0.6), 0, _EYE), ((0.34, 0.08, 0.06), (-0.26, 0.24, 0.6), -24, _EYE), ((0.34, 0.08, 0.06), (0.26, 0.24, 0.6), 24, _EYE), ((0.4, 0.3, 0.05), (0, -0.32, 0.6), 0, "#5A1420"), ((0.36, 0.07, 0.06), (0, -0.2, 0.6), 0, _WHITE)],
    "hurt": [((0.24, 0.05, 0.05), (-0.26, 0.05, 0.6), 18, _EYE), ((0.24, 0.05, 0.05), (0.26, 0.05, 0.6), -18, _EYE), ((0.28, 0.06, 0.06), (-0.27, 0.2, 0.6), 16, _EYE), ((0.28, 0.06, 0.06), (0.27, 0.2, 0.6), -16, _EYE), ((0.34, 0.16, 0.05), (0, -0.31, 0.6), 0, "#5A1420"), ((0.3, 0.05, 0.06), (0, -0.25, 0.6), 0, _WHITE)],
    "closed": [((0.24, 0.05, 0.05), (-0.26, 0.02, 0.6), 0, _EYE), ((0.24, 0.05, 0.05), (0.26, 0.02, 0.6), 0, _EYE), ((0.2, 0.05, 0.05), (0, -0.3, 0.6), 0, _EYE)],
    "wide": [((0.24, 0.26, 0.05), (-0.26, 0.05, 0.6), 0, _WHITE), ((0.24, 0.26, 0.05), (0.26, 0.05, 0.6), 0, _WHITE), ((0.1, 0.12, 0.06), (-0.26, 0.05, 0.61), 0, _EYE), ((0.1, 0.12, 0.06), (0.26, 0.05, 0.61), 0, _EYE), ((0.18, 0.14, 0.05), (0, -0.31, 0.6), 0, "#5A1420")],
}


def rgb(h) -> tuple:
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)) if isinstance(h, str) else tuple(h)


def zone(j: str) -> str:
    return "head" if j == "Neck" else "torso" if j in ("Waist", "Root") else "hands" if "Wrist" in j else "feet" if "Ankle" in j else "arms" if any(x in j for x in ("Shoulder", "Elbow")) else "legs"


def held_boxes(weapon: str, out: float = 1.0):
    """The blocks of a weapon, from the hand along -Z: (offset, size, colour). `out` is how much of its length has come out."""
    for size, along, c in WEAPONS[weapon][0]:
        yield (0.0, 0.0, -along * out), (size[0], size[1], size[2] * (out if size[2] > 0.8 else 1)), c


def dressed(P: dict, look: dict, mood: str = "calm", weapon: str | None = None, out: float = 1.0):
    """Everything one character is drawn with: (frame, size, colour, own light)."""
    col = look.get("colors", {})
    base = col.get("all", "#C9CEDA")
    from flame.xform import euler_yxz
    for j in R15:
        z = zone(j)
        c = col.get(j) or col.get({"hands": "hands", "feet": "feet"}.get(z, z)) or (col.get("arms") if z == "hands" else col.get("legs") if z == "feet" else None) or base
        yield P[j], np.array(SIZES[j]) * (0.94 if j[-5:] in ("Elbow", "tKnee") else 0.97), rgb(c), 0.0
    for x in look.get("wears", []):
        yield P[x["joint"]] * CF(x.get("offset", (0, 0, 0)), euler_yxz(x.get("rotation", (0, 0, 0)))), np.array(x["size"], float), rgb(x["color"]), x.get("glow", 0)
    if look.get("face", True):
        for size, (x, y, z), roll, c in FACES[mood]:
            yield P["Neck"] * CF((x, y, -z), euler_yxz((0, 0, roll))), np.array(size), rgb(look.get("eyes", c) if c == _EYE else c), 0.0
    if weapon:
        grip = P["RightWrist"] * CF((0, 0, 0), GRIP)
        for at, size, c in held_boxes(weapon, out):
            yield grip * CF(at), np.array(size), rgb(c), 0.0


def scene_boxes(shot, i: int):
    """Everybody and everything in a shot at drawing i."""
    t = shot.ts[i]
    for a in shot.acts.values():
        if any(x <= t + 1e-6 < y for x, y in a.gone):
            continue
        mood = next((m for q, m in reversed(a.moods) if q <= t + 1e-6), a.who.look.get("mood", "calm"))
        yield from dressed(shot.frames(a, i), a.who.look, mood, *a.held(t))
    for q in shot.things:
        yield from thing_boxes(q, t)


def thing_boxes(q: dict, t: float):
    """Something that moves by itself: a weapon by name, or blocks of its own."""
    from flame.xform import euler_yxz
    K = q["keys"]
    if not K[0][0] - 1e-6 <= t <= K[-1][0] + 1e-6 and not q.get("stays"):
        return
    n = next((i for i in range(len(K) - 1, -1, -1) if K[i][0] <= t + 1e-6), 0)
    a, b = K[n], K[min(n + 1, len(K) - 1)]
    x = 0.0 if a is b else (t - a[0]) / (b[0] - a[0])
    p = np.array(a[1], float) * (1 - x) + np.array(b[1], float) * x
    r = np.array(a[2], float) * (1 - x) + np.array(b[2], float) * x
    f = CF((p[0], p[1], -p[2]), euler_yxz(r))
    if q.get("weapon"):
        for at, size, c in held_boxes(q["weapon"]):
            yield f * CF(at), np.array(size), rgb(c), 0.0
    for size, at, c in q.get("boxes", []):
        yield f * CF((at[0], at[1], -at[2])), np.array(size), rgb(c), q.get("glow", 0.0)


def snapshot(f, shot, t: float, w=480, h=270, cam=None, props=True, stage=None) -> np.ndarray:
    """One picture of a scene, quick and plain: for judging poses, places and cameras."""
    from flame.xform import euler_yxz
    i = min(len(shot.ts) - 1, max(0, int(t * len(shot.ts) / shot.seconds + 1e-4)))
    c, fov = cam or f.camera(shot, t)
    cv = Canvas(w, h, c, fov, stage or f.stage)
    cv.light, cv.shade = unit(c.r[:, 2] * np.array([1, 0, 1]) + c.r[:, 0] * -0.7 + np.array([0, 1.1, 0])), 0.5  # from over the camera's shoulder, so that faces and fists can be read
    cv.background(None if f.props else 0.0)
    shade = []
    for a in shot.acts.values():
        if any(x <= shot.ts[i] < y for x, y in a.gone):
            continue
        P = shot.frames(a, i)
        shade += [(P["Root"].p, 1.35, 2.0), (P["LeftAnkle"].p, 0.72, 0.15), (P["RightAnkle"].p, 0.72, 0.15)]
    if props:
        for p in f.props:
            if p.get("tag") in shot.without:
                continue
            cf, s = CF(p["position"], euler_yxz(p["rotation"])), np.array(p["size"])
            for tri in _tiles(cf, s, c):
                cv.triangle(tri, rgb(p["color"]), p.get("glow", 0) * 0.5)
    for p, r, rest in shade:
        dark = 0.34 / (1 + 1.1 * max(0.0, p[1] - rest))
        for q in (1.0, 0.72):
            ring = [np.array([p[0] + r * q * math.cos(k * math.pi / 8), 0.025, p[2] + r * q * math.sin(k * math.pi / 8)]) for k in range(17)]
            for k in range(16):
                cv.triangle(np.array([[p[0], 0.025, p[2]], ring[k + 1], ring[k]]), (0, 0, 0), 1.0, dark * 0.5)
    for cf, s, col, em in scene_boxes(shot, i):
        for tri in box_triangles(cf, s):
            cv.triangle(tri, col, em)
    return cv.finish()


def _tiles(cf: CF, s, cam: CF, most: float = 9.0):
    """A big block cut into pieces, because a triangle that reaches behind the camera cannot be drawn."""
    n = [max(1, int(math.ceil(x / most))) for x in s]
    if n == [1, 1, 1]:
        yield from box_triangles(cf, s)
        return
    part = s / np.array(n)
    for i in range(n[0]):
        for j in range(n[1]):
            for k in range(n[2]):
                mid = (np.array([i, j, k]) + 0.5) * part - s / 2
                if float((cf.at(mid) - cam.p) @ -cam.r[:, 2]) > -most:
                    yield from box_triangles(cf * CF(mid), part)


def strip(f, shot, out: Path, times=None, n: int = 12, w=384, h=216, per=4, side=False) -> Path:
    """A shot as a sheet of pictures through its own camera, and with `side` from a still one beside it."""
    ts = times or [shot.ts[min(len(shot.ts) - 1, round(k * (len(shot.ts) - 1) / max(1, n - 1)))] for k in range(min(n, len(shot.ts)))]
    rows = math.ceil(len(ts) / per)
    H = h * (2 if side else 1)
    im = Image.new("RGB", (per * w, rows * H), (16, 17, 22))
    d = ImageDraw.Draw(im)
    for k, t in enumerate(ts):
        x, y = k % per * w, k // per * H
        im.paste(Image.fromarray(snapshot(f, shot, t, w - 3, h - 3)), (x, y))
        if side:
            i = min(len(shot.ts) - 1, int(t * len(shot.ts) / shot.seconds + 1e-4))
            ps = [shot.frames(a, i)["Root"].p for a in shot.acts.values()]
            mid = np.mean(ps, axis=0)
            along = ps[-1] - ps[0] if len(ps) > 1 else np.array([0, 0, 1.0])
            along = np.array([along[0], 0, along[2]])
            along = along / (np.linalg.norm(along) or 1) if np.linalg.norm(along) > 0.3 else np.array([0, 0, 1.0])
            far = max(9.0, 1.15 * float(np.linalg.norm(ps[-1] - ps[0])) + 6)
            eye = mid + np.array([along[2], 0.12, -along[0]]) * far
            im.paste(Image.fromarray(snapshot(f, shot, t, w - 3, h - 3, cam=(look_at(eye, np.array([mid[0], max(2.4, mid[1]), mid[2]])), 40.0), props=False, stage="day")), (x, y + h))
        d.text((x + 6, y + 4), f"{shot.name}  {t:.2f}", fill=(255, 226, 140), font=_font(13))
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, quality=88)
    return out
