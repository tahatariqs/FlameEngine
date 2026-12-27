"""Finished pictures of a scene on the graphics card, or on the processor by a software driver: soft edges, real shadows, a film in minutes.

Needs the optional `moderngl` package. Without it `look.snapshot` draws the same scene slower and without shadows.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

from flame.core import FlameError
from flame.xform import CF, look_at, unit

VS = """#version 330
uniform mat4 cam; uniform mat4 sun;
in vec3 p; in vec3 n; in vec4 c;
out vec3 at; out vec3 way; out vec4 col; out vec4 lit;
void main() { at = p; way = n; col = c; lit = sun * vec4(p + n * 0.05, 1); gl_Position = cam * vec4(p, 1); }"""
FS = """#version 330
uniform sampler2DShadow dark; uniform vec3 eye; uniform vec3 key; uniform vec3 fill; uniform vec4 power; uniform vec3 haze; uniform vec2 far; uniform float shine; uniform int lamps; uniform vec4 lamp[6]; uniform vec3 glow[6];
in vec3 at; in vec3 way; in vec4 col; in vec4 lit;
out vec4 o;
void main() {
    vec3 n = normalize(way), v = normalize(eye - at);
    if (dot(n, v) < 0) n = -n * 0.999;
    vec3 q = lit.xyz / lit.w * 0.5 + 0.5;
    float s = 0.0;
    vec2 px = 1.4 / vec2(textureSize(dark, 0));
    for (int i = -1; i <= 1; i++) for (int j = -1; j <= 1; j++) s += texture(dark, vec3(q.xy + vec2(i, j) * px, q.z - 0.0016));
    s = any(greaterThan(abs(q - 0.5), vec3(0.499))) ? 1.0 : s / 9.0;
    float up = n.y * 0.5 + 0.5;
    float light = power.x * mix(0.62, 1.0, up) * mix(0.72, 1.0, s) + power.y * max(0.0, dot(n, key)) * s + power.z * max(0.0, dot(n, fill));
    float rim = power.w * pow(1.0 - max(0.0, dot(n, v)), 3.0) * (0.35 + 0.65 * up);
    vec3 a = col.rgb * mix(light, shine, col.a) + rim * (0.35 + 0.65 * col.rgb) * (1.0 - col.a);
    for (int i = 0; i < lamps; i++) {  // flashes and sparks light up who is near
        vec3 l = lamp[i].xyz - at; float k = 1.0 - length(l) / lamp[i].w;
        if (k > 0.0) a += (col.rgb * 0.75 + 0.06) * glow[i] * k * k * max(0.0, 0.25 + 0.75 * dot(n, normalize(l))) * (1.0 - col.a) * 0.42;
    }
    float d = clamp((length(at - eye) - far.x) / far.y, 0.0, 1.0);
    o = vec4(mix(a, haze, d * 0.55 * (1.0 - col.a)), 1);
}"""
SHADE_VS = "#version 330\nuniform mat4 sun; in vec3 p; void main() { gl_Position = sun * vec4(p, 1); }"
SHADE_FS = "#version 330\nvoid main() {}"
SKY_VS = "#version 330\nin vec2 p; out vec2 u; void main() { u = p; gl_Position = vec4(p, 0.9999, 1); }"
SKY_FS = "#version 330\nuniform mat3 turn; uniform vec2 k; uniform vec3 low; uniform vec3 top; in vec2 u; out vec4 o; void main() { vec3 d = normalize(turn * vec3(u * k, -1)); o = vec4(mix(low, top, clamp(d.y * 2.2, 0.0, 1.0)), 1); }"
STAGES = {  # sky at the horizon and above; ambient, key, fill, rim; haze
    "day": ((0.78, 0.85, 0.92), (0.42, 0.60, 0.82), (0.5, 0.52, 0.3, 0.16), (0.70, 0.76, 0.80)),
    "dusk": ((0.22, 0.20, 0.30), (0.06, 0.07, 0.15), (0.46, 0.5, 0.34, 0.24), (0.16, 0.17, 0.26)),
    "moon": ((0.13, 0.21, 0.27), (0.03, 0.06, 0.12), (0.44, 0.58, 0.36, 0.34), (0.10, 0.17, 0.22)),
    "night": ((0.05, 0.06, 0.10), (0.012, 0.014, 0.03), (0.30, 0.42, 0.34, 0.30), (0.04, 0.05, 0.09)),
}


def ready() -> bool:
    import importlib.util
    return importlib.util.find_spec("moderngl") is not None


def _view(cf: CF) -> np.ndarray:
    m = np.eye(4)
    m[:3, :3] = cf.r.T
    m[:3, 3] = -cf.r.T @ cf.p
    return m


class Room:
    """One picture size. draw(...) gives an image; the set stays on the card between pictures."""

    def __init__(self, w: int, h: int):
        import moderngl
        self.gl, self.w, self.h = moderngl, w, h
        try:
            self.ctx = c = moderngl.create_standalone_context(backend="egl")
        except Exception:
            try:
                self.ctx = c = moderngl.create_standalone_context()
            except Exception as e:
                raise FlameError("There is no graphics driver for finished pictures.", "missing-tool", str(e)[:200], "On Linux: apt install libegl1 libgl1-mesa-dri") from None
        self.body = c.program(vertex_shader=VS, fragment_shader=FS)
        self.shade = c.program(vertex_shader=SHADE_VS, fragment_shader=SHADE_FS)
        self.sky = c.program(vertex_shader=SKY_VS, fragment_shader=SKY_FS)
        self.sky_va = c.vertex_array(self.sky, [(c.buffer(np.array([-1, -1, 3, -1, -1, 3], "f4").tobytes()), "2f", "p")])
        n = min(4, c.max_samples)
        self.many = c.framebuffer([c.renderbuffer((w, h), 4, samples=n)], c.depth_renderbuffer((w, h), samples=n))
        self.flat, self.deep = c.texture((w, h), 4), c.depth_texture((w, h))
        self.deep.compare_func = ""
        self.one = c.framebuffer([self.flat], self.deep)
        self.dark = c.depth_texture((2048, 2048))
        self.dark.compare_func = "<="
        self.dark.repeat_x = self.dark.repeat_y = False
        self.dark_fbo = c.framebuffer(depth_attachment=self.dark)
        self.sets: dict = {}

    def _load(self, V, N, C, T):
        a = np.concatenate([V, N, C], 1).astype("f4")
        c = self.ctx
        vb, ib = c.buffer(a.tobytes()), c.buffer(np.asarray(T, "i4").tobytes())
        return c.vertex_array(self.body, [(vb, "3f 3f 4f", "p", "n", "c")], ib), c.vertex_array(self.shade, [(vb, "3f 28x", "p")], ib), vb, ib

    def set_of(self, key, mesh):
        if key not in self.sets:
            V, N, C, G = mesh
            k = np.arange(len(V))[:, None] * 4
            self.sets[key] = self._load(V.reshape(-1, 3), np.repeat(N, 4, 0), np.repeat(np.column_stack([C, np.minimum(1, G * 1.6)]), 4, 0), np.concatenate([k + (0, 1, 2), k + (0, 2, 3)]))
        return self.sets[key]

    def draw(self, cam: CF, fov: float, shapes, room=None, stage: str = "day", focus=None, light: float = 1.0, key=(0.28, 1.0, 0.2), over=None, now: float = 0.0) -> np.ndarray:
        """over = effects that go on top at the time `now`, with their light on the scene (flame.over, part of Flame FX). shapes = (frame, (points, normals, triangles), colour, own light); room = what set_of gave; focus = the middle of the shadows."""
        c, gl = self.ctx, self.gl
        V, N, C, T, n = [], [], [], [], 0
        for f, (v, m, t), col, glow, *_ in shapes:
            V.append(f.p + v @ f.r.T), N.append(m @ f.r.T), T.append(t + n)
            C.append(np.broadcast_to(np.array([*col, glow], float), (len(v), 4)))
            n += len(v)
        dyn = self._load(np.concatenate(V), np.concatenate(N), np.concatenate(C), np.concatenate(T)) if V else None
        low, top, power, haze = STAGES.get(stage, STAGES["day"])
        q = 1 / math.tan(math.radians(fov) / 2)
        near, far = 0.12, 900.0
        P = np.zeros((4, 4))
        P[0, 0], P[1, 1], P[2, 2], P[2, 3], P[3, 2] = q * self.h / self.w, q, -(far + near) / (far - near), -2 * far * near / (far - near), -1
        k = unit(np.array(key, float))
        mid = np.asarray(focus if focus is not None else (np.concatenate(V).mean(0) if V else np.zeros(3)), float)
        sun = look_at(mid + k * 40, mid)
        S, size = np.eye(4), 15.0
        S[0, 0] = S[1, 1] = 1 / size
        S[2, 2], S[2, 3] = -2 / 80, -1
        sun_m = (S @ _view(sun)).T.astype("f4").tobytes()
        c.enable(gl.DEPTH_TEST)
        c.disable(gl.CULL_FACE)
        self.dark_fbo.use()
        self.dark_fbo.clear(depth=1.0)
        if dyn:
            self.shade["sun"].write(sun_m)
            dyn[1].render()
        self.many.use()
        self.many.clear(0, 0, 0, 1, depth=1.0)
        c.disable(gl.DEPTH_TEST)
        self.sky["turn"].write(cam.r.T.astype("f4").tobytes())
        self.sky["k"].value = (self.w / self.h / q, 1 / q)
        self.sky["low"].value, self.sky["top"].value = tuple(min(1.0, x * light) for x in low), tuple(min(1.0, x * light) for x in top)
        self.sky_va.render()
        c.enable(gl.DEPTH_TEST)
        b = self.body
        b["cam"].write((P @ _view(cam)).T.astype("f4").tobytes())
        b["sun"].write(sun_m)
        self.dark.use(0)
        b["dark"].value = 0
        b["eye"].value = tuple(cam.p)
        b["key"].value = tuple(k)
        b["fill"].value = tuple(unit(cam.r[:, 2] * np.array([1, 0, 1]) + cam.r[:, 0] * -0.8 + np.array([0, 0.7, 0])))
        b["power"].value = tuple(x * light for x in power)
        b["haze"].value = tuple(x * light for x in haze)
        b["far"].value = (45.0, 160.0)
        b["shine"].value = min(1.0, light)
        lamps = over.lights_at(now) if over else []
        b["lamps"].value = len(lamps)
        b["lamp"].value = [(*p, r) for p, r, _ in lamps] + [(0, 0, 0, 1)] * (6 - len(lamps))
        b["glow"].value = [tuple(x) for _, _, x in lamps] + [(0, 0, 0)] * (6 - len(lamps))
        if room:
            room[0].render()
        if dyn:
            dyn[0].render()
        c.copy_framebuffer(self.one, self.many)
        out = over.over(now, cam, fov, self.flat, self.deep, (self.w, self.h), light, near, far) if over else np.frombuffer(self.one.read(components=3), np.uint8).reshape(self.h, self.w, 3)[::-1]
        for x in dyn or ():
            x.release()
        return out


def effects(f, shot, folder: Path, fx: bool = True):
    """Flame FX draws the shot, where it is installed: bodies, place and effects in one light, with the effects hung on what happens. None without
    Flame FX: then `Room` draws, plainer and without effects. `fx` = False leaves the effects out, for judging the movement."""
    import importlib.util
    if not importlib.util.find_spec("flame.over"):
        return None
    from flame import impacts, over
    from flame.project import Project

    from .moments import running
    p = Project.find(folder)
    since, found = running(shot) if fx else (0.0, [])
    s = impacts.scene(f"{f.id}-{f.shots.index(shot) + 1}", found, since + shot.seconds, tail=0.6, root=p.root, colors=f.colors, styles=f.styles, elements=f.elements, view=lambda t: f.view(shot, max(0.0, t - since)), swings=12) if fx else None
    out = over.whole(p, s, {**over.STAGES.get(f.stage, over.STAGES["day"]), **f.light})
    out.since = since  # its clock starts that much before the shot
    return out


def standing(f, gone=()) -> list[tuple]:
    """The place of a fight for Flame FX's picture maker: (mesh or name of a simple one, frame, size, colour, made, own light)."""
    from flame.xform import euler_yxz
    simple = {"ball": "Ball", "post": "Cylinder"}
    return [(simple.get(p.get("shape"), "Bevel"), CF(p["position"], euler_yxz(p["rotation"])), p["size"], p["color"], p.get("made"), p.get("glow", 0)) for p in f.props if p.get("tag") not in gone and p.get("drawn") is not False] + [q[:6] for q in f.pieces if q[6] not in gone]


def picture(room: Room | None, f, shot, t: float, cam=None, light: float = 1.0, over=None, size=None, before=None) -> np.ndarray:
    """The picture of a shot at a time, as the film has it. `over` = what `effects` gave: then Flame FX draws all of it, and with `before` = (camera,
    field of view) of the picture before it, fast things are drawn out as a film camera would."""
    from .look import scene_shapes, set_mesh
    c, fov = cam or f.camera(shot, t)
    i = shot.drawing(t)
    gone = shot.away(i)
    from . import cars
    at = [shot.frames(a, i)["Root"].p for a in shot.acts.values()] or cars.middles(shot, t)
    if over is not None:
        if getattr(over, "gone", None) != gone:
            over.gone = set(gone)
            over.stand(standing(f, gone))
        return over.scene(t + over.since, c, fov, scene_shapes(shot, i, t, lines=not over.plan["layers"]), size or (room.w, room.h), np.mean(at, 0) if at else c.p - c.r[:, 2] * 12, light * shot.lit(t), was=(*before, _went(shot, i, t)) if before else None, day=shot.sun(t))
    S = set_mesh(f, gone, pieces=True)
    return room.draw(c, fov, scene_shapes(shot, shot.drawing(t), t), room.set_of(gone, S) if S else None, f.stage, focus=np.mean(at, 0) if at else None, light=light * shot.lit(t), over=over, now=t)


SIZE = {"Neck": 1.0, "Waist": 1.35, "Root": 1.15, "Shoulder": 0.95, "Elbow": 0.85, "Wrist": 0.75, "Hip": 0.95, "Knee": 0.9, "Ankle": 0.75}


def _went(shot, i: int, t: float, fps: float = 24.0) -> list[tuple]:
    """How far every part of everybody has come since the picture before: [(place, way, how big)]."""
    out = []
    for a in shot.acts.values():
        if i == 0 or any(x <= t < y for x, y in a.gone):
            continue
        A, B, k = shot.frames(a, i - 1), shot.frames(a, i), min(1.0, 1 / fps / (shot.ts[i] - shot.ts[i - 1])) * (t < shot.ts[i] + 0.5 / fps)
        w = a.held(t)[0]
        for j, q in B.items():
            r = next((v for n, v in SIZE.items() if j.endswith(n)), 0.9)
            out.append((q.p, (q.p - A[j].p) * k, r))
        if w:
            from .fight import blade
            for x in (1.4, 2.6, 3.8):
                p, o = blade(a, B).at((0, 0, -x)), blade(a, A).at((0, 0, -x))
                out.append((p, (p - o) * k, 0.45))
    from . import cars
    for q in shot.things:  # a car the camera goes along with is sharp, and the street streams past it
        if q.get("car") and "-body" in q["id"] and q["keys"][0][0] <= t <= q["keys"][-1][0]:
            a, b = cars.frame_of(q["keys"], t - 1 / fps), cars.frame_of(q["keys"], t)
            for z in (-5.4, -1.8, 1.8, 5.4):
                p = b.at((0, 2.2, z))
                out.append((p, p - a.at((0, 2.2, z)), 3.6))
    return out


def shaken(f, shot):
    """The camera of a shot with its shakes, moved the way the game moves it: a function of the time in the shot."""
    from flame.choreo import shake_offset
    from flame.xform import axis_angle

    from .work import _shakes
    ks = _shakes(shot.shakes, shot.seconds - 0.002, lambda t: float(f.camera(shot, t)[0].p[1])) if shot.shakes else []

    def cam(t: float):
        c, fov = f.camera(shot, t)
        amp = float(np.interp(t, [k[0] for k in ks], [k[1] for k in ks])) if ks else 0.0
        if amp < 1e-3:
            return c, fov
        x, y, roll = shake_offset(shot.start + t, amp)
        return CF(c.at((x, y, 0)), c.r @ axis_angle((0, 0, 1), math.radians(roll))), fov
    return cam


def _sum(h, x, known: dict) -> None:
    """Adds anything a picture is made of to a checksum: numbers, tables, meshes, objects."""
    if isinstance(x, np.ndarray):
        h.update(str((x.dtype, x.shape)).encode())
        h.update(np.ascontiguousarray(x).tobytes() if x.dtype != object else repr(x.tolist()).encode())
    elif isinstance(x, (str, bytes, int, float, bool, type(None), np.generic)):
        h.update((repr(x) if not isinstance(x, bytes) else x.hex()).encode() + b";")
    elif isinstance(x, dict):
        for k in x:
            _sum(h, k, known), _sum(h, x[k], known)
        h.update(b"}")
    elif isinstance(x, (set, frozenset)):
        _sum(h, sorted(map(repr, x)), known)
    elif isinstance(x, (list, tuple)):
        big = any(isinstance(q, np.ndarray) for q in x) and not isinstance(x, CF)
        if big and id(x) in known:
            h.update(known[id(x)][0])
            return
        g = hashlib.sha256() if big else h
        for q in x:
            _sum(g, q, known)
        for name in ("uv", "picture"):  # cloth with a picture on it
            if getattr(x, name, None) is not None:
                _sum(g, getattr(x, name), known)
        g.update(b"]")
        if big:
            known[id(x)] = g.digest(), x  # kept, so that its number is not given to another
            h.update(g.digest())
    elif isinstance(x, Path):
        _sum(h, [str(x), x.stat().st_size, x.stat().st_mtime_ns] if x.exists() else str(x), known)
    elif hasattr(x, "tobytes"):  # a picture
        h.update(x.tobytes())
    elif hasattr(x, "__dict__") or hasattr(x, "__slots__"):
        _sum(h, vars(x) if hasattr(x, "__dict__") else [getattr(x, n, None) for n in x.__slots__], known)
    else:
        h.update(repr(x).encode())


def _makers() -> str:
    """The code and the body, clothes and faces a picture is drawn with."""
    import flame

    from flame import rigs
    here, h = [Path(flame.__file__).parent, Path(__file__).parent], hashlib.sha256()
    for f in sorted(q for d in here for q in d.rglob("*") if q.suffix in (".py", ".glsl", ".json")):
        h.update(f.name.encode() + f.read_bytes())
    for f in sorted(q for q in rigs.folder().rglob("*") if q.is_file()) if rigs.folder().is_dir() else ():
        h.update(f"{f.name} {f.stat().st_size} {f.stat().st_mtime_ns};".encode())
    return h.hexdigest()


def shot_key(f, shot, over, cam, how: list) -> str:
    """What the pictures of a shot depend on. The same key is the same film, whatever else in the script has changed."""
    from .look import scene_shapes
    w, h, fps, n = how[:4]
    c, known, seen = hashlib.sha256(json.dumps(how).encode()), {}, set()
    _sum(c, [f.stage, f.light, shot.name, over and {k: v for k, v in over.plan.items() if k != "id"}, over and over.own, over and {k: q.get("files") for k, q in (getattr(over, "built", None) or {}).items()}], known)
    for i in range(n):
        t = shot.to_shot(i / fps)
        k = shot.drawing(t)
        gone = shot.away(k)
        if frozenset(gone) not in seen:
            seen.add(frozenset(gone))
            _sum(c, standing(f, gone) if over else [f.props, sorted(gone)], known)
        _sum(c, [cam(t) if cam else f.camera(shot, t), shot.lit(t), shot.sun(t), _went(shot, k, t) if cam else 0, list(scene_shapes(shot, k, t, lines=not (over and over.plan["layers"])))], known)
    return c.hexdigest()[:40]


def _shots(script: str, numbers: list[int], folder: str, notes: str, w: int, h: int, fps: int, fx: bool, makers: str = "", draft: bool = False) -> list[dict]:
    """One worker: works out some shots, films each into its own piece, and gives back what happens in them. A shot that is as it was before is not
    drawn again: the pieces stay in the folder under a name that says what they depend on, and `notes`/NNNN.txt tells which one a shot is."""
    os.environ["LP_NUM_THREADS"] = "1"
    from . import kept
    from .moments import in_film
    f = kept.load(script)
    room, out = None, []
    for k in numbers:
        s = f.shots[k]
        s.solve()
        out += in_film(f, s)
        over, cam = effects(f, s, Path(script).parent, fx), shaken(f, s) if fx else None  # without effects the camera is calm, so that the movement can be judged
        if draft and over is not None:
            over.smooth = 0
        n0, n1 = round(s.start * fps), round((s.start + s.length) * fps)
        told = Path(notes) / f"{k:04d}.txt"
        done = Path(folder) / f"{shot_key(f, s, over, cam, [w, h, fps, n1 - n0, fx, makers, draft])}.mp4"
        if done.is_file():
            done.touch()
            told.write_text(f"{done.name} {n1 - n0} {n1 - n0} 0")
            continue
        room = room or (Room(w, h) if over is None else None)
        piece = done.with_name(f"{done.stem}.{os.getpid()}.part.mp4")
        p = subprocess.Popen([shutil.which("ffmpeg"), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-crf", "17", "-preset", "fast", "-threads", "1",
                              "-pix_fmt", "yuv420p", "-video_track_timescale", "90000", str(piece)], stdin=subprocess.PIPE)
        for i in range(n1 - n0):
            if i % 6 == 0:
                told.write_text(f"{done.name} {i} {n1 - n0} 1")
            t = s.to_shot(i / fps)
            p.stdin.write(picture(room, f, s, t, cam=cam and cam(t), over=over, size=(w, h), before=cam(s.to_shot((i - 1) / fps)) if cam and i and not any(s.to_shot((i - 1) / fps) < x <= t for x in s.jumps) else None).tobytes())
        p.stdin.close()
        if p.wait():
            raise FlameError("ffmpeg could not write the film.", "film", str(piece))
        os.replace(piece, done)
        told.write_text(f"{done.name} {n1 - n0} {n1 - n0} 1")
    return out


def _told(notes: Path) -> dict[int, list]:
    """How far the shots are: {number: [name of the piece, pictures done, pictures, drawn now or as before]}."""
    out = {}
    for q in notes.glob("[0-9]*.txt"):
        words = q.read_text().split()
        if len(words) == 4:
            out[int(q.stem)] = [words[0], *map(int, words[1:])]
    return out


def _forget(folder: Path, keep_mb: int = 900) -> None:
    """Keeps the pieces that were used last, up to a size."""
    total = 0
    for q in sorted(folder.glob("*.mp4"), key=lambda q: -q.stat().st_mtime):
        total += q.stat().st_size
        if total > keep_mb << 20 or (".part." in q.name and time.time() - q.stat().st_mtime > 86400):
            q.unlink(missing_ok=True)


def _beside(shot, t: float):
    """A still camera beside everybody in a shot, for judging distances and heights."""
    from . import cars
    ps = np.array([shot.frames(a, shot.drawing(t))["Root"].p for a in shot.acts.values()] or cars.middles(shot, t) or [(0, 3, 0)])
    along = np.array([1.0, 0, 1.0]) * (ps[-1] - ps[0])
    along = along / np.linalg.norm(along) if np.linalg.norm(along) > 0.3 else np.array([0, 0, 1.0])
    mid = ps.mean(0)
    eye = mid + np.array([along[2], 0.12, -along[0]]) * max(9.0, 1.15 * float(np.linalg.norm(ps[-1] - ps[0])) + 6)
    return look_at(eye, np.array([mid[0], max(2.4, mid[1]), mid[2]])), 40.0


def _stills(script: str, k: int, times: list[float] | None, w: int, h: int, side: bool, most: int, fx: bool = False) -> list[tuple]:
    """One worker: (seconds, picture, picture from beside or None) of a shot. Without times: its drawings, evenly, at most so many."""
    os.environ["LP_NUM_THREADS"] = "1"
    from . import kept, look
    f = kept.load(script)
    s = f.shots[k]
    s.solve()
    ts = times or [s.ts[round(i * (len(s.ts) - 1) / max(1, min(most, len(s.ts)) - 1))] for i in range(min(most, len(s.ts)))]
    over = effects(f, s, Path(script).parent) if fx else None
    try:
        room = Room(w, h) if ready() and over is None else None
    except FlameError:  # no graphics driver: slower and without shadows
        room = None
    out = []
    for t in ts:
        t = max(0.0, min(s.seconds - 1e-3, s.to_shot(round(s.to_film(t) * 24) / 24)))  # a picture that is in the film, not one between two
        a = picture(room, f, s, t, cam=shaken(f, s)(t) if over else None, over=over, size=(w, h), before=shaken(f, s)(t - 1 / 24) if over and t > 0.03 and not any(t - 1 / 24 < x <= t for x in s.jumps) else None) if room or over else look.snapshot(f, s, t, w, h)
        b = look.snapshot(f, s, t, w, h, cam=_beside(s, t), props=False, stage="day") if side else None
        out.append((t, a, b))
    return out


def board(script: Path, out: Path, want: list[tuple], w: int = 480, h: int = 270, per: int = 4, side: bool = False, most: int = 16, fx: bool = False) -> Path:
    """Pictures of shots on one sheet, as the film's camera sees them. want = [(shot number from 0, [seconds] or None), ...]. Without effects and plainly lit unless `fx`:
    then they are what the film will be, which takes longer."""
    return boards(script, out, want, w, h, per, side, most, fx, lines=None)[0]


def boards(script: Path, out: Path, want: list[tuple], w: int = 480, h: int = 270, per: int = 4, side: bool = False, most: int = 16, fx: bool = False, lines: int | None = 5) -> list[Path]:
    """The same on as many sheets as it takes: a sheet has at most so many lines, because a very tall picture is shown so small that nobody can judge it.
    One sheet is called `out`, more are called out-1, out-2 and so on. Every picture says its second of the shot and its second of the film."""
    import multiprocessing
    from concurrent.futures import ProcessPoolExecutor

    from PIL import Image, ImageDraw

    from . import fight, kept, look
    f = fight.load(Path(script))
    with ProcessPoolExecutor(max(1, min(8, os.cpu_count() or 2, len(want))), mp_context=multiprocessing.get_context("spawn"), initializer=kept.go_with_it) as pool:
        kept.ready(pool, script, f, [k for k, _ in want])
        jobs = [(k, pool.submit(_stills, str(script), k, ts, w - 3, h - 3, side, most, fx)) for k, ts in want]
        rows = [(k, *q) for k, j in jobs for q in j.result()]
    per, H = min(per, len(rows)), h * (2 if side else 1)
    many = len(rows) if lines is None else per * max(1, lines // (2 if side else 1))
    sheets = [rows[i:i + many] for i in range(0, len(rows), many)]
    out.parent.mkdir(parents=True, exist_ok=True)
    for old in out.parent.glob(f"{out.stem}-*{out.suffix}"):  # sheets of an earlier look
        if old.stem.removeprefix(out.stem + "-").isdigit():
            old.unlink()
    made = []
    for n, part in enumerate(sheets):
        im = Image.new("RGB", (per * w, math.ceil(len(part) / per) * H), (16, 17, 22))
        d = ImageDraw.Draw(im)
        for i, (k, t, a, b) in enumerate(part):
            x, y, s = i % per * w, i // per * H, f.shots[k]
            im.paste(Image.fromarray(np.ascontiguousarray(a)), (x, y))
            if b is not None:
                im.paste(Image.fromarray(b), (x, y + h))
            d.text((x + 7, y + 5), f"{k + 1}  {s.name}  {t:.2f}", fill=(255, 226, 140), font=look._font(14), stroke_width=2, stroke_fill=(16, 17, 22))
            d.text((x + 7, y + 23), f"film {s.start + s.to_film(t):.2f}", fill=(190, 198, 214), font=look._font(12), stroke_width=2, stroke_fill=(16, 17, 22))
        made.append(out if len(sheets) == 1 else out.with_name(f"{out.stem}-{n + 1}{out.suffix}"))
        im.save(made[-1], quality=88)
    return made


def _free() -> float:
    """Gigabytes of memory nobody uses; a picture maker with smoke and fire in it takes two to three."""
    try:
        return next(int(x.split()[1]) for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable")) / 2**20
    except (OSError, StopIteration, ValueError):
        return 64.0


def film(script: Path, out: Path, only=None, w: int = 1280, h: int = 720, fps: int = 24, fx: bool = True, say=lambda text: None, draft: bool = False) -> Path:
    """The whole fight, or some of its shots, as one film without sound. `fx` = with the shaking camera and the effects of Flame FX, where that is installed: always
    look at the movement without them first. Next to the film goes moments.json: what happens when, for the sound. Shots that did not change since the last
    film of the same kind are taken over from it. `draft` = rough edges, for a quick look."""
    import multiprocessing
    from concurrent.futures import ProcessPoolExecutor, wait
    from concurrent.futures.process import BrokenProcessPool

    from flame.project import Project

    from . import fight, kept
    if not shutil.which("ffmpeg"):
        raise FlameError("ffmpeg is needed to make a film.", "missing-tool", fix="flame setup, or make pictures only: flame motion make ID --no-film")
    f = fight.load(Path(script))
    ks = sorted(only if only is not None else range(len(f.shots)), key=lambda k: -f.shots[k].length)
    cores = max(1, min(8, os.cpu_count() or 2, int(_free() / 3.0)))
    try:
        keep = Project.find(Path(script).parent).state / "tmp" / "fight"
    except FlameError:
        keep = out.parent / ".pieces"
    work = keep / f"{f.id}"
    work.mkdir(parents=True, exist_ok=True)
    notes = Path(tempfile.mkdtemp(prefix="flame-fight-"))
    out.parent.mkdir(parents=True, exist_ok=True)
    makers, whole = _makers(), sum(round((f.shots[k].start + f.shots[k].length) * fps) - round(f.shots[k].start * fps) for k in ks)
    began, last = time.time(), 0.0
    say(f"Filming {whole} pictures in {len(ks)} shots at {w}x{h}. Shots that did not change since the last film are not drawn again.")
    try:
        while True:
            try:
                with ProcessPoolExecutor(cores, mp_context=multiprocessing.get_context("spawn"), max_tasks_per_child=5, initializer=kept.go_with_it) as pool:
                    kept.ready(pool, script, f, ks)
                    jobs = [pool.submit(_shots, str(script), [k], str(work), str(notes), w, h, fps, fx, makers, draft) for k in ks]
                    left = set(jobs)
                    while left:
                        over, left = wait(left, timeout=5, return_when="FIRST_EXCEPTION")
                        if any(j.exception() for j in over):
                            for j in left:
                                j.cancel()
                            break
                        if left and time.time() - last > 20:
                            now, last = _told(notes), time.time()
                            new, old = sum(q[1] for q in now.values() if q[3]), sum(q[1] for q in now.values() if not q[3])
                            if new + old:
                                pace = (time.time() - began) / max(1, new)
                                say(f"  {new + old} of {whole} pictures" + (f", {old} of them as before" if old else "") + (f", about {max(1, round((whole - new - old) * pace / 60))} min to go at most" if new > 8 else ""))
                    seen = sorted((m for j in jobs for m in j.result()), key=lambda m: m["t"])
                break
            except BrokenProcessPool:  # the computer ran out of memory; what is drawn already stays
                if cores == 1:
                    raise FlameError("The computer has not enough memory for this film.", "memory", fix="Close other programs, or make a small one first: --draft.") from None
                cores = max(1, cores // 2)
                say(f"  not enough memory, going on with {cores} at a time")
        out.with_name(out.stem + ".moments.json").write_text(json.dumps({"fight": f.id, "place": f.where, "seconds": round(f.seconds, 4), "cuts": [round(s.start, 4) for s in f.shots], "moments": seen}, indent=0) + "\n", "utf-8")
        now = _told(notes)
        (notes / "all.txt").write_text("".join(f"file '{(work / now[k][0]).as_posix()}'\n" for k in sorted(ks)))
        r = subprocess.run([shutil.which("ffmpeg"), "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(notes / "all.txt"), "-c", "copy", "-movflags", "+faststart", str(out)], capture_output=True, text=True)
        if r.returncode:
            raise FlameError("ffmpeg could not write the film.", "film", r.stderr[-300:])
    finally:
        shutil.rmtree(notes, ignore_errors=True)
    new = sum(1 for q in now.values() if q[3])
    say(f"  {new} of {len(ks)} shots drawn, the rest as before, in {time.time() - began:.0f} s")
    _forget(work)
    return out


if __name__ == "__main__":
    words = [x for x in sys.argv[1:] if x != "--plain"]
    film(Path(words[0]), Path(words[1]), [int(x) - 1 for x in words[2].split(",")] if len(words) > 2 else None, fx="--plain" not in sys.argv)
