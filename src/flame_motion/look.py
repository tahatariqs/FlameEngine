"""Pictures and films of a move, drawn on the processor. They judge poses, timing and arcs; they are not what Roblox renders."""
from __future__ import annotations

import json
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

from flame import avatar
from flame.core import FlameError
from flame.motion import R15, STAND, compile_clip, forward, solve_clip
from flame.raster import Canvas
from flame.xform import CF, axis_angle, euler_yxz, look_at, unit

from . import kept, split
from .kit import HOOKED, WEAPONS, hook, hook_blocks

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

    def shapes(self, t: float):
        """The body, one colour for its left and one for its right side, so that a picture says which arm is which: (frame, mesh, colour, own light)."""
        P, body = self.parts(t), avatar.usual()
        for j in R15:
            yield P[j], avatar.part(j, body), color(j), 0.0
        yield P["Neck"], avatar.hair("strips"), rgb("#6B4326"), 0.0
        for m, c in avatar.face("focus"):
            yield P["Neck"], m, rgb(c), 0.0, "paint"
        if self.weapon and t >= self.facts.get("armedFrom", 0):
            yield from held_shapes(P, self.weapon)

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
    paint(cv, f.shapes(t))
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
                with ProcessPoolExecutor(cores, mp_context=multiprocessing.get_context("spawn"), initializer=kept.go_with_it) as pool:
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
    return {"grip": {"joint": "RightWrist", "offset": [0, 0, 0], "rotation": [-33, 0, 0]}}, [{"binding": "grip", "offset": [0, 0, -a], "size": list(s), "color": c} for s, a, c in WEAPONS[weapon][0]] + [{"binding": "grip", "offset": list(at), "rotation": list(turn), "size": list(s), "color": c} for s, at, turn, c in hook_blocks(weapon)]




# --- scenes with several characters --------------------------------------------------------------------------------------------


def rgb(h) -> tuple:
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)) if isinstance(h, str) else tuple(h)


def zone(j: str) -> str:
    return "head" if j == "Neck" else "torso" if j in ("Waist", "Root") else "hands" if "Wrist" in j else "feet" if "Ankle" in j else "arms" if any(x in j for x in ("Shoulder", "Elbow")) else "legs"


def weapon_parts(weapon: str) -> list[tuple]:
    """What a weapon looks like: [(mesh, how far along the blade its middle is, colour, what it is made of, whether it grows out with the weapon)]."""
    if weapon not in _ARMS:
        out, edge = [], weapon in ("sword", "dagger", "katana", "greatsword", "knife", "spear")
        for i, (size, along, c) in enumerate(WEAPONS[weapon][0]):
            w, d, L = size
            if weapon == "katana" and i == 1:
                continue  # its coloured line is for simple pictures
            steel = edge and (i == 0 and weapon != "spear" or weapon == "spear" and i == 1)
            if steel:
                out.append((avatar.blade(size, 0.22 if weapon == "katana" else 0.0, 0.10 if L > 2 else 0.3, weapon in ("katana", "knife")), along, c, "steel", L > 0.8))
            elif L > 0.9 * max(w, d) and max(w, d) < 0.45:  # a grip or a shaft
                out.append((avatar.rod(size, swell=0.12 if L < 2 else 0.0), along, c, "steel" if weapon == "rod" else "cloth" if L < 2 else "wood", L > 0.8))
                if L < 2 and edge:  # the wrapping, and a cap that holds it
                    n = max(3, int(L / 0.16))
                    out += [(avatar.rod((w * 1.22, d * 1.22, 0.045)), along - L / 2 + L * (k + 0.5) / n, mix_dark(c), "cloth", False) for k in range(n)] + [(avatar.rod((w * 1.4, d * 1.4, 0.12)), along - L / 2, "#8A7038", "steel", False)]
            elif weapon == "katana":
                out.append((avatar.rod((w, d, L), 16), along, c, "steel", False))
            else:
                out.append((avatar.block(size), along, c, "steel" if weapon != "staff" else "glass", False))
        if hook(weapon):
            out.append((_hooked(weapon), 0.0, HOOKED[weapon][5], "steel", False))
        _ARMS[weapon] = out
    return _ARMS[weapon]


def _hooked(weapon: str) -> tuple:
    """A curved blade as one piece: thick at the back, ground to the edge on the inside of the curve."""
    V, T, n = [], [], 4
    rows = hook(weapon, 14)
    for (y, z), w, a in rows:
        out = np.array([0.0, -math.sin(math.radians(a)), -math.cos(math.radians(a))])  # away from the edge
        m, d = np.array([0.0, y, -z]), 0.085 * (0.25 + 0.75 * w / rows[0][1])
        V += [m + out * w, m + out * w * 0.3 + [d, 0, 0], m - out * w, m + out * w * 0.3 - [d, 0, 0]]
    for i in range(len(rows) - 1):
        for q in range(n):
            a, b, c, e = i * n + q, i * n + (q + 1) % n, (i + 1) * n + (q + 1) % n, (i + 1) * n + q
            T += [(a, b, c), (a, c, e)]
    e = len(V) - n
    V, T = np.array(V), np.array([*T, (0, 2, 1), (0, 3, 2), (e, e + 1, e + 2), (e, e + 2, e + 3)])
    f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    if float((f[:, 0] * V[T].mean(1)[:, 0]).sum()) < 0:
        T = T[:, ::-1]
    return avatar.flat(V, T)


_ARMS: dict = {}


def mix_dark(c: str) -> tuple:
    return tuple(0.55 * x for x in rgb(c))


def held_shapes(P: dict, weapon: str, out: float = 1.0):
    """A weapon in the right hand. `out` is how much of its length has come out."""
    grip = P["RightWrist"] * CF((0, 0, 0), GRIP)
    for mesh, along, c, made, grows in weapon_parts(weapon):
        f = grip * CF((0.0, 0.0, -along * out))
        yield (f if out >= 1 or not grows else f * CF((0, 0, 0), np.diag([1.0, 1.0, max(0.03, out)]))), mesh, rgb(c), 0.0, made


def carried_shapes(P: dict, weapon: str):
    """A weapon that waits for its turn: a long one across the back, its shaft pushed together, a short one across the small of the back, where no arm hangs through it."""
    long = max(along + size[2] / 2 for size, along, _ in WEAPONS[weapon][0]) > 1.8
    shaft = weapon in ("spear", "rod", "staff")
    joint, at, way = ("Waist", (0.62, 0.95, 0.68), (-0.56, -0.83, 0.0)) if long else ("Root", (-1.02, 0.30, 0.66), (0.95, -0.30, 0.0))
    frame, out = P[joint] * CF(at, look_at((0, 0, 0), way).r), 0.42 if shaft else 1.0
    for mesh, along, c, made, _ in weapon_parts(weapon):
        yield frame * CF((0.0, 0.0, -along * out), np.diag([1.0, 1.0, out])), mesh, rgb(c), 0.0, made


OF = {"Fabric": "cloth", "Carpet": "cloth", "Metal": "metal", "Hair": "hair", "SmoothPlastic": "plastic", "Wood": "wood", "Glass": "glass"}


def _solid(shape: str, size) -> tuple:
    """A ball or a round disc that fills a box, for buttons, beads and buckles."""
    from .places import turned
    v, m, t, *_ = turned((0.0, -0.5), (0.25, -0.43), (0.43, -0.25), (0.5, 0.0), (0.43, 0.25), (0.25, 0.43), (0.0, 0.5)) if shape == "Ball" else turned((0.0, -0.5), (0.49, -0.5), (0.5, -0.49), (0.5, 0.49), (0.49, 0.5), (0.0, 0.5))
    if (shape, tuple(size)) not in _SOLID:
        if shape == "Cylinder":  # Roblox lays it along its x
            v, m = v[:, [1, 0, 2]] * (1, -1, 1), m[:, [1, 0, 2]] * (1, -1, 1)
        n = m / np.asarray(size, float)
        _SOLID[shape, tuple(size)] = (v * np.asarray(size, float), n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9), t)
    return _SOLID[shape, tuple(size)]


_SOLID: dict = {}


def worn(P: dict, clothes, body: str, lost=(), wind=(0.0, 0.0, 0.0)):
    """Clothes on the parts they belong to: cloth that lies on them, pieces with a shape of their own (flame.people), blocks. Robes give way to the legs, and
    what hangs trails behind whoever moves (`wind`, seen from the body)."""
    from flame import people
    clothes = [x for x in clothes if not (lost and x.get("tag") in lost)]
    for x in people.pieces({"wears": clothes}, None, body):
        f = P[x["joint"]] * CF(x.get("offset", (0, 0, 0)), euler_yxz(x.get("rotation", (0, 0, 0))))
        made = x.get("made") or OF.get(x.get("material", "Fabric"), "cloth")
        if "key" not in x:
            yield f, avatar.block(tuple(x["size"])) if x.get("shape", "Block") not in ("Ball", "Cylinder") else _solid(x["shape"], x["size"]), rgb(x["color"]), x.get("glow", 0.0), made
            continue
        mesh = people.shape(x["key"][1])
        if x.get("mesh") == "robe" and x["joint"] == "Root" and "LeftKnee" in P and P["LeftKnee"] is not P["Root"]:
            mesh = people.skirt(mesh, P, x.get("offset", (0, 0, 0)), wind)
        elif x.get("mesh") in ("cape", "scarf") and any(abs(q) > 0.02 for q in wind):
            mesh = people.blown(mesh, wind, 0.7, x.get("length", 2.4))
        yield f, mesh, rgb(x["color"]), x.get("glow", 0.0), made


def dressed(P: dict, look: dict, mood: str = "calm", weapon: str | None = None, out: float = 1.0, lost=(), wind=(0.0, 0.0, 0.0)):
    """Everything one character is drawn with: (frame, mesh, colour, own light, what it is made of). A Roblox body with a classic shirt, trousers and a flat face
    painted on it (flame.classic), and what is worn over them.
    look: what `wear=` gives, or by hand: skin, shirt, pants, sleeves, shoes, hands, classic={"shirt": "hoodie", "pants": "jeans", "c": colour, "a": second colour},
    hair=("strips", colour), and clothes = pieces with a shape {"mesh": "cape", "joint", "color", ...} (flame.people lists them), bands of cloth
    [{"on": "Waist", "low", "high", "color", "grow", "start", "end", "flare"}] or blocks of your own {"joint", "size", "offset", "rotation", "color"}."""
    from flame import classic
    from flame import worn as real  # hair and clothes out of real model files, if this computer has them: only pictures and films show them

    from .wear import actor
    who, body = actor(look), avatar.usual(look.get("body"))
    brought, clothes = real.dressed({"wears": look.get("clothes", []), "outfit": look.get("outfit")})
    made = [real.shape(x, P) for x in brought]
    replaced = {n for x in brought for n in x.get("instead", ())}
    for j in R15:
        mesh, c = classic.shape(who, j, mood if j == "Neck" else None, body)
        yield P[j], mesh, c, 0.0, "skin" if j == "Neck" else "cloth"
    for x, (mesh, c) in zip(brought, made):
        yield CF(), mesh, c, float(x.get("glow", 0.0)), "cloth"
    if look.get("hair", True) and "hair" not in replaced:
        style, c = look.get("hair", ("strips", "#6B4326"))
        if style in ("wild", "long", "tail"):
            from flame import people
            yield P["Neck"], people.shape(("mesh", "hair", json.dumps({"style": style}))), rgb(c), 0.0, "hair"
        else:
            yield P["Neck"], avatar.hair(style), rgb(c), 0.0, "hair"
    yield from worn(P, clothes, body, lost, wind)
    if weapon:
        yield from held_shapes(P, weapon, out)


def _wind(shot, a, i: int, t: float) -> np.ndarray:
    """How far the end of what hangs on somebody trails behind them, seen from their body: the way of the last two drawings, and a little of the air."""
    j = max(0, i - 1)
    k = min(len(shot.ts) - 1, j + 2)
    R = shot.frames(a, i)["Root"]
    v = (shot.frames(a, k)["Root"].p - shot.frames(a, j)["Root"].p) / max(1 / 24, shot.ts[k] - shot.ts[j]) if k > j else np.zeros(3)
    w = -0.040 * v + np.array([0.10 * math.sin(2.1 * t + a.who.id.__len__()), 0.0, 0.08 * math.sin(3.3 * t)])
    n = float(np.linalg.norm(w))
    return (w * min(1.0, 1.1 / max(n, 1e-6))) @ R.r


def scene_shapes(shot, i: int, now: float | None = None, lines: bool = True):
    """Everybody and everything that moves in a shot at drawing i. Between two drawings (`now`) things fly on, and so does whoever is fast.
    `lines` = False leaves the threads to Flame FX, which draws them alive."""
    t, number = shot.ts[i], shot.fight.shots.index(shot)
    for a in shot.acts.values():
        if any(x <= t + 1e-6 < y for x, y in a.gone):
            continue
        mood, was, since = a.who.look.get("mood", "calm"), None, 0.0
        for q, m in a.moods:
            if q <= t + 1e-6 and m != mood:
                mood, was, since = m, mood, q
        if since > 0 and t - since < 0.07 and t < shot.seconds - 0.2 and mood not in ("hurt", "wide", "pain") and was not in ("closed", None):
            mood += "-blink"  # nobody changes the face without a blink
        P, go = shot.frames(a, i), shot.glide(a, i, now)
        if go is not None:
            P = {j: CF(f.p + go, f.r) for j, f in P.items()}
        rows = lambda P: dressed(P, a.who.look, mood, *a.held(t), {tag for q, tag in a.lost if q <= t + 1e-6}, _wind(shot, a, i, t))
        if i in a.whole:  # cut in two: drawn as if they were whole, then each half where it has got to
            seen = split.shapes(rows(a.whole[i][0]), *a.whole[i])
        else:
            seen = rows(P)
        now_ = t if now is None else now
        yield from split.eaten(seen, min(1.0, (now_ - a.eaten[0]) / a.eaten[1])) if a.eaten and now_ > a.eaten[0] else seen
        for weapon, until, at in a.who.carried:
            if number < until or number == until and t < at - 1e-6:
                yield from carried_shapes(P, weapon)
    for q in shot.things:
        yield from thing_shapes(q, t if now is None else now)
    for q in shot.lines if lines else ():
        yield from line_shapes(shot, q, i, t if now is None else now)


def line_shapes(shot, q: dict, i: int, t: float):
    """A taut thread, and what is left of it once it is cut."""
    if not q["at"] - 1e-6 <= t < q["until"]:
        return
    a, b = shot.where(q["a"], i), shot.where(q["b"], i)
    if q["drawn"] and t < q["at"] + q["drawn"]:
        b = a + (b - a) * max(0.02, (t - q["at"]) / q["drawn"])
    if q.get("fire") is not None and t >= q["fire"]:
        x = (t - q["fire"]) / max(0.05, q["burns"])
        if x >= 1.0:
            return
        a = a + (b - a) * x
    cut, parts = q["cut"], [(a, b)]
    if cut is not None and t >= cut - 1e-6:
        x = min(1.0, (t - cut + 1 / 24) / 0.34)
        if x >= 1.0:
            return
        m, parts = a + (b - a) * q["share"], []
        side = unit(np.cross(b - a, (0.2, 1.0, 0.1)))
        for end, k in ((a, 1), (b, -1)):  # it springs back in a wave
            tip = m + (end - m) * x**0.7
            bend = side * (k * 0.16 * math.sin(math.pi * x) * float(np.linalg.norm(tip - end)))
            bend = bend + np.array([0, -1.6 * x * x, 0])
            mid = (tip + end) / 2 + bend
            parts += [(end, mid), (mid, tip + bend * -0.6)]
    for p, r in parts:
        n = float(np.linalg.norm(r - p))
        if n > 0.02:
            w = q["thick"]
            yield look_at((p + r) / 2, r) * CF((0, 0, 0), np.diag([1.0, 1.0, n])), avatar.block((w, w, 1.0)), rgb(q["color"]), q["glow"], "cloth"


def thing_shapes(q: dict, t: float):
    """Something that moves by itself: a weapon by name, or blocks of its own."""
    if q.get("eaten") and t > q["eaten"][0]:  # it sits on somebody the fire takes
        yield from split.eaten(thing_shapes({**q, "eaten": None}, t), min(1.0, (t - q["eaten"][0]) / q["eaten"][1]))
        return
    K = q["keys"]
    if t < K[0][0] - 1e-6 or t >= K[-1][0] - 1e-6 and not q.get("stays"):
        return
    n = next((i for i in range(len(K) - 1, -1, -1) if K[i][0] <= t + 1e-6), 0)
    a, b = K[n], K[min(n + 1, len(K) - 1)]
    x = 0.0 if a is b else (t - a[0]) / (b[0] - a[0])
    p = np.array(a[1], float) * (1 - x) + np.array(b[1], float) * x
    r = np.array(a[2], float) * (1 - x) + np.array(b[2], float) * x
    f = CF((p[0], p[1], -p[2]), euler_yxz(r))
    if q.get("weapon"):
        parts = weapon_parts(q["weapon"])
        if q.get("in_blocks") and hook(q["weapon"]):  # for the game, which has no curved blade
            parts = parts[:-1]
            for size, at, turn, c in hook_blocks(q["weapon"]):
                yield f * CF(at, euler_yxz(turn)), avatar.block(size), rgb(c), 0.0, "steel"
        for mesh, along, c, made, _ in parts:
            yield f * CF((0, 0, -along)), mesh, rgb(c), 0.0, made
    for size, at, c, *turn in q.get("boxes", []):
        yield f * CF((at[0], at[1], -at[2]), euler_yxz(turn[0]) if turn else None), avatar.block(tuple(size)), rgb(c), q.get("glow", 0.0), q.get("made", "wood")
    if q.get("parts"):  # blocks, wedges, cylinders and balls: a car
        from . import cars
        yield from cars.shapes(q["parts"], f)
    if q.get("clothes"):  # something that was worn, on its own now
        yield from worn(dict.fromkeys(R15, f), q["clothes"], avatar.usual())


def paint(cv: Canvas, shapes) -> None:
    """Draws (frame, mesh, colour, own light) all at once."""
    V, T, C, n = [], [], [], 0
    for f, (v, m, t), c, glow, *_ in shapes:
        V.append(f.p + v @ f.r.T)
        C.append(cv.lit(m @ f.r.T, c, glow))
        T.append(t + n)
        n += len(v)
    if V:
        cv.mesh(np.concatenate(V), np.concatenate(T), np.concatenate(C))


def unit_rows(M: np.ndarray) -> np.ndarray:
    return M / np.maximum(np.linalg.norm(M, axis=1, keepdims=True), 1e-9)


def _round_faces(shape: str, size: float) -> tuple:
    """A ball or an upright post that fills a box from -1 to 1: faces of four corners, and which way each looks."""
    n = 10 if size < 3 else 14 if size < 16 else 28
    a = np.arange(n + 1) * 2 * math.pi / n
    if shape == "ball":
        rows = [(math.sin(e), math.cos(e)) for e in np.linspace(-math.pi / 2, math.pi / 2, n // 2 + 1)]
    else:
        k = max(1, min(8, math.ceil(size / 6)))
        rows = [(-1.0, 0.0)] + [(-1 + 2 * i / k, 1.0) for i in range(k + 1)] + [(1.0, 0.0)]
    R = np.array([[(r * math.cos(x), y, r * math.sin(x)) for x in a] for y, r in rows])
    Q = np.stack([R[:-1, :-1], R[1:, :-1], R[1:, 1:], R[:-1, 1:]], 2).reshape(-1, 4, 3)
    m = np.cross(Q[:, 2] - Q[:, 0], Q[:, 3] - Q[:, 1])
    m = np.where((m * Q.mean(1)).sum(1, keepdims=True) < 0, -m, m)
    return Q, unit_rows(m)


def set_mesh(f, without=(), pieces: bool = False) -> tuple:
    """The set in small tiles, because a triangle that reaches behind the camera cannot be drawn: points, normals, triangles, colours, own light.
    `pieces` = with what has a shape of its own, trees and stones, for a picture maker that can clip."""
    keep = f.__dict__.setdefault("_set_mesh", {})
    k = tuple(sorted(without)), len(f.props), pieces
    if k not in keep:
        V, M, C, G = [], [], [], []
        for mesh, cf, size, color, _, glow, tag in f.pieces if pieces else ():
            if tag in without:
                continue
            v, _, T, *_ = avatar.block((1.0, 1.0, 1.0)) if isinstance(mesh, str) else mesh  # a plain beam goes by its name
            q = (cf.p + (np.asarray(v, float)[np.asarray(T, int).reshape(-1, 3)] * np.broadcast_to(np.asarray(size, float), (3,))) @ cf.r.T)
            V.append(q[:, (0, 1, 2, 2)])
            m = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
            M.append(m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9))
            C.append(np.tile(rgb(color), (len(q), 1)))
            G.append(np.full(len(q), glow * 0.5))
        for p in f.props:
            if p.get("tag") in without or pieces and p.get("drawn") is False:
                continue
            cf, s = CF(p["position"], euler_yxz(p["rotation"])), np.array(p["size"], float)
            if p.get("shape"):
                q, m = _round_faces(p["shape"], float(s.max()))
                V.append((cf.p + (q.reshape(-1, 3) * s / 2) @ cf.r.T).reshape(-1, 4, 3))
                M.append(unit_rows(m / s) @ cf.r.T)
                C.append(np.tile(rgb(p["color"]), (len(q), 1)))
                G.append(np.full(len(q), p.get("glow", 0) * 0.5))
                continue
            for ax in range(3):
                u, v = (ax + 1) % 3, (ax + 2) % 3
                nu, nv = max(1, math.ceil(s[u] / 5)), max(1, math.ceil(s[v] / 5))
                for side in (-1, 1):
                    q = np.zeros((nu * nv, 4, 3))
                    i, j = (x.ravel() for x in np.meshgrid(np.arange(nu), np.arange(nv), indexing="ij"))
                    for n, (a, b) in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)) if side > 0 else ((0, 0), (0, 1), (1, 1), (1, 0))):
                        q[:, n, u], q[:, n, v] = ((i + a) / nu - 0.5) * s[u], ((j + b) / nv - 0.5) * s[v]
                    q[..., ax] = side * s[ax] / 2
                    V.append((cf.p + q.reshape(-1, 3) @ cf.r.T).reshape(-1, 4, 3))
                    M.append(np.tile(cf.r[:, ax] * side, (nu * nv, 1)))
                    C.append(np.tile(rgb(p["color"]), (nu * nv, 1)))
                    G.append(np.full(nu * nv, p.get("glow", 0) * 0.5))
        keep[k] = tuple(np.concatenate(x) for x in (V, M, C, G)) if V else None
    return keep[k]


def snapshot(f, shot, t: float, w=480, h=270, cam=None, props=True, stage=None, over=1) -> np.ndarray:
    """One picture of a scene, quick and plain: for judging poses, places and cameras."""
    i = shot.drawing(t)
    c, fov = cam or f.camera(shot, t)
    cv = Canvas(w * over, h * over, c, fov, stage or f.stage)
    cv.light, cv.shade = unit(c.r[:, 2] * np.array([1, 0, 1]) + c.r[:, 0] * -0.7 + np.array([0, 1.1, 0])), 0.5  # from over the camera's shoulder, so that faces and fists can be read
    cv.background(None if f.props else 0.0)
    S = set_mesh(f, shot.away(i)) if props else None
    if S:
        V, M, C, G = S
        near = ((V - c.p) @ -c.r[:, 2]).max(axis=1) > 0.1
        V, M, C, G = V[near], M[near], C[near], np.minimum(1, G[near])
        k = G + (1 - G) * (cv.shade + (1 - cv.shade) * np.maximum(0.0, M @ cv.light))
        n = np.arange(len(V))[:, None] * 4
        cv.mesh(V.reshape(-1, 3), np.concatenate([n + (0, 1, 2), n + (0, 2, 3)]), np.repeat(C * k[:, None], 4, axis=0).astype(np.float32))
    for a in shot.acts.values():
        if any(x <= shot.ts[i] < y for x, y in a.gone):
            continue
        P = shot.frames(a, i)
        for p, r, rest in ((P["Root"].p, 1.35, 2.0), (P["LeftAnkle"].p, 0.72, 0.15), (P["RightAnkle"].p, 0.72, 0.15)):
            dark = 0.34 / (1 + 1.1 * max(0.0, p[1] - rest))
            for q in (1.0, 0.72):
                ring = [np.array([p[0] + r * q * math.cos(k * math.pi / 8), 0.07, p[2] + r * q * math.sin(k * math.pi / 8)]) for k in range(17)]
                for k in range(16):
                    cv.triangle(np.array([[p[0], 0.07, p[2]], ring[k + 1], ring[k]]), (0, 0, 0), 1.0, dark * 0.5)
    paint(cv, scene_shapes(shot, i))
    out = cv.finish()
    return out if over == 1 else np.asarray(Image.fromarray(out).resize((w, h), Image.LANCZOS))
