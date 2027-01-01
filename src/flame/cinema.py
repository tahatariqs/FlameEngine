"""The best offline picture of an effect: the compiled plan drawn with real materials, lights, glow, reflections and a stage.

It reads the same plan the Roblox runtime reads and adds nothing to it. What it cannot promise is the engine's own look:
Roblox lights, particles and materials will differ in detail, so everything from here is labelled `offline-render`.
Needs the optional `moderngl` package; a software OpenGL driver is enough.
"""
from __future__ import annotations

import json
import math
import os
import re
from pathlib import Path

import numpy as np
from PIL import Image

from . import avatar, choreo, classic, flesh, glsl, model, people, volume, worn
from .game import cube
from .core import FlameError
from .curves import sample, value
from .stage import Stage, _cross, _dot, bolt_start
from .xform import CF, axis_angle, euler_yxz, look_at, unit

UNITS = 14  # sprite textures per draw; the rest of the units hold depth, skins and shadows
class _Materials(dict):
    def __missing__(self, k):  # a material of the game that this view has no surface of its own for
        return 1 if any(w in k for w in ("stone", "Pavement", "Marble", "Asphalt", "Salt", "Pebble")) else 0


MATERIAL = _Materials({"Facade": 21, "BrickFacade": 22, "Lockers": 23, "SmoothPlastic": 0, "Plastic": 0, "Slate": 1, "Basalt": 1, "Rock": 1, "Granite": 1, "CrackedLava": 7, "Glass": 2, "ClearGlass": 24, "Frond": 25, "Metal": 3, "DiamondPlate": 3, "Ice": 4, "Neon": 0, "ForceField": 0,
            "Wood": 8, "WoodPlanks": 8, "Fabric": 9, "Leather": 9, "Carpet": 10, "Bark": 11, "Ground": 12, "Grass": 12, "LeafyGrass": 12, "Mud": 12, "Skin": 13, "Hair": 14, "Leaves": 15, "Blades": 17, "View": 18, "Plaster": 16, "Concrete": 27, "Brick": 26, "CorrodedMetal": 28, "Wet": 19})
GRASS = MATERIAL["Blades"]  # the one thing that gives way before the lens
FROND = MATERIAL["Frond"]  # and what is cut into leaflets
LOOKS = {  # used when an effect has no set of its own, so old previews gain the better renderer without edits
    "dusk": {"sky": {"top": "#0B1022", "horizon": "#2A2F4C", "ground": "#0A0C14", "stars": 0.6}, "key": {"dir": [0.5, 0.9, 0.4], "color": "#A9B6E8", "strength": 0.7}, "fill": {"sky": "#39466E", "ground": "#14151F"},
             "floor": {"kind": "tiles", "color": "#22252F", "color2": "#30343F", "tile": 5, "reflect": 0.25, "gloss": 0.4}},
    "night": {"sky": {"top": "#04060D", "horizon": "#10131F", "ground": "#04050A", "stars": 0.8}, "key": {"dir": [0.5, 0.9, 0.4], "color": "#8FA2D8", "strength": 0.5}, "fill": {"sky": "#202A48", "ground": "#0B0C12"},
              "floor": {"kind": "tiles", "color": "#14161D", "color2": "#1D2029", "tile": 5, "reflect": 0.3, "gloss": 0.5}},
    "day": {"sky": {"top": "#4F84C4", "horizon": "#BBD3E6", "ground": "#8A8F92"}, "key": {"dir": [0.5, 0.9, 0.4], "color": "#FFF2DC", "strength": 1.4}, "fill": {"sky": "#8FB2DA", "ground": "#6B675F"},
            "floor": {"kind": "tiles", "color": "#7C7F80", "color2": "#8E9090", "tile": 5, "reflect": 0.05, "gloss": 0.2}},
    "studio": {"sky": {"top": "#22242A", "horizon": "#3A3D45", "ground": "#1C1D21"}, "key": {"dir": [0.5, 0.9, 0.4], "color": "#FFFFFF", "strength": 1.0}, "fill": {"sky": "#6C717D", "ground": "#34363C"},
               "floor": {"kind": "matte", "color": "#33363D", "color2": "#3A3D45", "reflect": 0.1, "gloss": 0.3}},
}


def rgb(h) -> np.ndarray:
    return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]) if isinstance(h, str) else np.asarray(h, float)


lin = lambda c: np.maximum(np.asarray(c, float), 0) ** 2.2


def keyed(v, t):
    """A number, or [[time, value], ...] joined smoothly: enough for stage details that are not part of an effect."""
    if isinstance(v, (int, float)):
        return float(v)
    if len(v) == 1:
        return float(v[0][1])
    T = [k[0] for k in v]
    i = max(0, min(len(T) - 2, int(np.searchsorted(T, t, "right")) - 1))
    x = max(0.0, min(1.0, (t - T[i]) / (T[i + 1] - T[i])))
    return v[i][1] + (v[i + 1][1] - v[i][1]) * x * x * (3 - 2 * x)


def _drop():
    """A soft-edged lens: one drop of water, stretched by its own speed."""
    y, x = np.mgrid[-1:1:64j, -1:1:64j]
    a = np.clip((1 - np.hypot(x, y)) * 4, 0, 1)
    return np.dstack([np.ones((64, 64, 3)), a])


def life(keys, q):
    T = [k[0] for k in keys]
    V = np.array([np.atleast_1d(k[1]) for k in keys], float)
    return np.stack([np.interp(q, T, V[:, i]) for i in range(V.shape[1])], -1)


def clipped(T, n, mid) -> np.ndarray:
    """The part of some triangles (n, 3 corners, place first) that lies on one side of a plane, as rows of corners."""
    d = (T[..., :3] - mid) @ n
    out = [T[(d >= 0).all(1)].reshape(-1, T.shape[2])]
    some = (d >= 0).any(1) & ~(d >= 0).all(1)
    for tri, e in zip(T[some], d[some]):
        poly = []
        for i in range(3):
            j = (i + 1) % 3
            if e[i] >= 0:
                poly.append(tri[i])
            if (e[i] >= 0) != (e[j] >= 0):
                poly.append(tri[i] + (tri[j] - tri[i]) * e[i] / (e[i] - e[j]))
        for i in range(1, len(poly) - 1):
            out.append(np.array([poly[0], poly[i], poly[i + 1]]))
    return np.vstack(out)


def hard_edges(P: np.ndarray, degrees=24.0) -> np.ndarray:
    """For each corner of a triangle soup (n,3,3), its distance to the opposite side when that side is a real edge, and far away when it is not.
    Interpolated over the face this gives every pixel its distance to the nearest sharp edge, so any mesh can have glowing edges."""
    n = len(P)
    fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    area = np.linalg.norm(fn, axis=1)
    fn = fn / np.maximum(area, 1e-12)[:, None]
    span = float(np.ptp(P.reshape(-1, 3), axis=0).max()) or 1.0
    _, ids = np.unique(np.round(P.reshape(-1, 3) / span * 20000).astype(np.int64), axis=0, return_inverse=True)
    ids = ids.reshape(n, 3)
    ab = np.concatenate([np.sort(ids[:, [1, 2]], 1), np.sort(ids[:, [2, 0]], 1), np.sort(ids[:, [0, 1]], 1)])
    key = ab[:, 0].astype(np.int64) * (int(ids.max()) + 1) + ab[:, 1]
    face = np.tile(np.arange(n), 3)
    order = np.argsort(key, kind="stable")
    k, f = key[order], face[order]
    start = np.concatenate([[True], k[1:] != k[:-1]])
    group = np.cumsum(start) - 1
    first = f[start][group]
    dots = np.sum(fn[f] * fn[first], 1)
    low = np.ones(group[-1] + 1)
    np.minimum.at(low, group, dots)
    sharp = np.zeros(3 * n, bool)
    sharp[order] = (low < math.cos(math.radians(degrees)))[group] | (np.bincount(group)[group] == 1)
    sharp = sharp.reshape(3, n).T
    side = np.stack([np.linalg.norm(P[:, 1] - P[:, 2], axis=1), np.linalg.norm(P[:, 2] - P[:, 0], axis=1), np.linalg.norm(P[:, 0] - P[:, 1], axis=1)], 1)
    h = area[:, None] / np.maximum(side, 1e-9)
    out = np.full((n, 3, 3), 1e3, np.float32)
    for i in range(3):
        out[:, :, i] = np.where(sharp[:, i:i + 1], 0.0, 1e3)
        out[:, i, i] = np.where(sharp[:, i], h[:, i], 1e3)
    return out.reshape(-1, 3)


def _soup(polys):
    """(points, normals, uv) triples of triangles as one vertex array."""
    out = []
    for P, N, Q in polys:
        for i in range(1, len(P) - 1):
            for k in (0, i, i + 1):
                out.append((*P[k], *N[k], *Q[k]))
    return np.array(out, np.float32)


def _box(b=0.0):
    """A unit cube, optionally with softened edges so blocky characters catch light the way moulded parts do."""
    polys, h = [], 0.5
    k = h - b
    uv = [(0, 1), (1, 1), (1, 0), (0, 0)]
    for ax in range(3):
        for sg in (-1, 1):
            n = np.zeros(3)
            n[ax] = sg
            u = np.roll(n, 1)
            v = np.cross(n, u)
            polys.append(([n * h + u * k * a + v * k * c for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [n] * 4, uv))
            if b:
                for s1, w in ((u, v), (v, u)):
                    for sa in (-1, 1):
                        m = s1 * sa
                        if ax > [i for i in range(3) if abs(m[i]) > 0.5][0]:
                            continue
                        steps = [(math.cos(x), math.sin(x)) for x in np.linspace(0, math.pi / 2, 4)]
                        for (c0, s0), (c1, s1_) in zip(steps, steps[1:]):
                            n0, n1 = n * c0 + m * s0, n * c1 + m * s1_
                            base = n * k + m * k
                            q = [base + n0 * b - w * k, base + n0 * b + w * k, base + n1 * b + w * k, base + n1 * b - w * k]
                            nn = [n0, n0, n1, n1]
                            if np.dot(np.cross(q[1] - q[0], q[2] - q[0]), n0) < 0:
                                q, nn = q[::-1], nn[::-1]
                            polys.append((q, nn, uv))
    if b:
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    s = np.array([sx, sy, sz], float)
                    g = [unit(np.array([math.cos(i) * math.cos(j), math.sin(j), math.sin(i) * math.cos(j)])) for j in (0, 0.785, 1.5708) for i in (0, 0.785, 1.5708)]
                    for i in range(2):
                        for j in range(2):
                            q = [g[j * 3 + i], g[j * 3 + i + 1], g[j * 3 + i + 4], g[j * 3 + i + 3]]
                            polys.append(([s * k + x * s * b for x in q], [x * s for x in q], uv))
    return _soup(polys)


def _sphere(n=20):
    p = lambda i, j: np.array([math.cos(math.pi * i / n) * math.sin(math.pi * j / n), math.cos(math.pi * j / n), math.sin(math.pi * i / n) * math.sin(math.pi * j / n)])
    polys = []
    for i in range(2 * n):
        for j in range(n):
            ix = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            N = [p(*q) for q in ix]
            polys.append(([x / 2 for x in N], N, [(a / 2 / n, b / n) for a, b in ix]))
    return _soup(polys)


def _cylinder(n=24):
    polys = []
    for i in range(n):
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        A, B = np.array([math.cos(a), 0, math.sin(a)]), np.array([math.cos(b), 0, math.sin(b)])
        y = np.array([0, 0.5, 0])
        polys.append(([A / 2 - y, A / 2 + y, B / 2 + y, B / 2 - y], [A, A, B, B], [(i / n, 1), (i / n, 0), ((i + 1) / n, 0), ((i + 1) / n, 1)]))
        for s in (-1, 1):
            polys.append(([y * s, A / 2 + y * s, B / 2 + y * s], [y * 2 * s] * 3, [(.5, .5), (0, 0), (1, 0)]))
    return _soup(polys)


def _wedge():
    a = np.array
    P = [a([-.5, -.5, -.5]), a([.5, -.5, -.5]), a([.5, -.5, .5]), a([-.5, -.5, .5]), a([-.5, .5, .5]), a([.5, .5, .5])]
    polys = []
    for f in ((0, 1, 2, 3), (3, 2, 5, 4), (0, 4, 5, 1), (0, 3, 4), (1, 5, 2)):
        q = [P[i] for i in f]
        n = unit(np.cross(q[1] - q[0], q[2] - q[0]))
        polys.append((q, [n] * len(q), [(0, 0), (1, 0), (1, 1), (0, 1)]))
    return _soup(polys)


PRIMS = {"Block": lambda: _box(), "Ball": _sphere, "Cylinder": _cylinder, "Wedge": _wedge, "Bevel": lambda: _box(0.07)}


class Cinema(Stage):
    smooth = 4  # samples in every pixel for its edges; 0 for a quick film

    def __init__(self, effect: dict, plan: dict, built: dict, art: bool = True, backdrop: str | None = None, scale: float = 1.0, ctx=None):
        os.environ.setdefault("LP_NUM_THREADS", "4")
        try:
            import moderngl
        except ImportError:
            raise FlameError("The cinema renderer needs the moderngl package.", "missing-tool", fix="pip install 'flame-engine[render]'", status="unsupported") from None
        super().__init__(effect, plan, built, art, backdrop)
        self.gl = moderngl
        try:
            self.ctx = ctx or moderngl.create_standalone_context(backend="egl")
        except Exception:
            self.ctx = moderngl.create_standalone_context()
        self.halves, self.halved = self.cfg.get("halves", {}), {}
        self.still = {"hold": self.cfg.get("still", [])}  # when sky, sea and idle bodies stand still
        self.set = {**LOOKS.get(self.backdrop, LOOKS["dusk"]), **self.cfg.get("set", {})}
        self.scale, self.size = scale, None
        c, P = self.ctx, lambda v, f: self.ctx.program(vertex_shader=v, fragment_shader=f)
        self.p = {"mesh": P(glsl.MESH_VS, glsl.MESH_FS), "solid": P(glsl.MESH_VS, glsl.SOLID_FS), "real": P(glsl.MESH_VS, glsl.REAL_FS), "shadow": P(glsl.MESH_VS, glsl.SHADOW_FS), "surf": P(glsl.SURF_VS, glsl.SURF_FS), "sprite": P(glsl.SPRITE_VS, glsl.sprite_fs(UNITS)),
                  "sky": P(glsl.FULL_VS, glsl.SKY_FS), "ground": P(glsl.GROUND_VS, glsl.GROUND_FS), "sea": P(glsl.SEA_VS, glsl.SEA_FS), "down": P(glsl.FULL_VS, glsl.DOWN_FS), "up": P(glsl.FULL_VS, glsl.UP_FS), "grade": P(glsl.FULL_VS, glsl.GRADE_FS), "liquid": P(glsl.LIQUID_VS, glsl.LIQUID_FS), "warp": P(glsl.FULL_VS, glsl.WARP_FS), "line": P(glsl.FULL_VS, glsl.LINE_FS), "shaft": P(glsl.FULL_VS, glsl.SHAFT_FS),
                  "focus": P(glsl.FULL_VS, glsl.FOCUS_FS), "focused": P(glsl.FULL_VS, glsl.FOCUSED_FS)}
        tri = c.buffer(np.array([-1, -1, 3, -1, -1, 3], "f4").tobytes())
        self.full = {k: c.vertex_array(self.p[k], [(tri, "2f", "in_p")]) for k in ("sky", "down", "up", "grade", "warp", "line", "shaft", "focus", "focused")}
        quad = c.buffer(np.array([-1, -1, 1, 1, 1, -1, -1, -1, -1, 1, 1, 1], "f4").tobytes())
        self.vg = c.vertex_array(self.p["ground"], [(quad, "2f", "in_p")])
        self.meshes_gl, self.tex_gl, self.grids = {}, {}, {}
        self.sh_tex = c.depth_texture((2048, 2048 + 1364))  # the sun, and above it the six sides round one lamp that throws shadows
        self.sh_tex.compare_func = ""
        self.sh_fbo = c.framebuffer(depth_attachment=self.sh_tex)
        self.blank = c.texture((1, 1), 4, b"\xff" * 4)
        self.quads = None
        self.soft = self.soft_fbo = None

    # -- resources ---------------------------------------------------------------------------------------------------
    def _targets(self, w, h):
        if self.size == (w, h):
            return
        c, W, H = self.ctx, int(w * self.scale), int(h * self.scale)
        self.size, self.res = (w, h), (W, H)
        T = lambda s: c.texture(s, 4, dtype="f2")
        self.ms = c.framebuffer([c.renderbuffer((W, H), 4, samples=self.smooth, dtype="f2")], c.depth_renderbuffer((W, H), samples=self.smooth))
        self.hdr, self.depth = T((W, H)), c.depth_texture((W, H))
        self.depth.compare_func = ""
        self.one = c.framebuffer([self.hdr], self.depth)
        self.mirror = T((W // 2, H // 2))
        self.mirror_depth = c.depth_texture((W // 2, H // 2))
        self.mirror_depth.compare_func = ""
        self.mfbo = c.framebuffer([self.mirror], self.mirror_depth)
        self.bent = T((W, H))
        self.bfbo = c.framebuffer([self.bent])
        self.mirror.filter = (self.gl.LINEAR_MIPMAP_LINEAR, self.gl.LINEAR)
        self.mips = []
        for i in range(6):
            s = (max(2, W >> (i + 1)), max(2, H >> (i + 1)))
            a, b = T(s), T(s)
            for x in (a, b):
                x.repeat_x = x.repeat_y = False
            self.mips.append((s, a, c.framebuffer([a]), b, c.framebuffer([b])))
        for x in (self.hdr, self.mirror, self.bent):
            x.repeat_x = x.repeat_y = False
        self.out = c.framebuffer([c.texture((w, h), 3)])

    @staticmethod
    def _rifts(floor, t):
        """Places where the floor is torn open along a line: where from, which way, how long, how wide, at this moment."""
        at, size = [], []
        for r in floor.get("rifts", [])[-4:]:
            (x, z), (x1, z1), k = r["from"], r["to"], keyed(r["open"], t)
            L = math.hypot(x1 - x, z1 - z) or 1.0
            at.append((x, z, (x1 - x) / L, (z1 - z) / L))
            size.append((max(L * k, 1e-3), r["half"], k))
        return {"u_rift": (at + [(0, 0, 0, 1)] * 4)[:4], "u_riftAt": (size + [(1, 0, 0)] * 4)[:4]}

    def gltex(self, aid):
        if aid not in self.tex_gl:
            a = aid if isinstance(aid, np.ndarray) else worn.picture(*json.loads(aid[5:])) if aid.startswith("worn:") else flesh.picture(aid) if aid.startswith("flesh:") else classic.picture(aid) if aid.startswith(("classic:", "face:")) else self.texture(aid) if aid in self.built else {"~dot": _dot, "~cross": _cross, "~drop": _drop, "~cloth": people.cloth}[aid]() if str(aid).startswith("~") else None
            if a is None:
                self.tex_gl[aid] = None
            else:
                b = (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
                t = self.ctx.texture((b.shape[1], b.shape[0]), 4, b.tobytes())
                flip = self.built.get(aid, {}).get("kind") == "flipbook"
                t.build_mipmaps(max_level=2 if flip else 1000)
                t.filter = (self.gl.LINEAR_MIPMAP_LINEAR, self.gl.LINEAR)
                t.anisotropy = 8.0
                tiles = (self.built.get(aid, {}).get("info") or {}).get("tiles", "")
                t.repeat_x = tiles.endswith("u") or tiles in ("uv", "solid") or aid in ("~cross", "~cloth") or str(aid).startswith(("worn:", "flesh:gut", "flesh:lump"))
                t.repeat_y = tiles.endswith("v") or tiles == "solid" or aid == "~cloth" or str(aid).startswith(("worn:", "flesh:gut", "flesh:lump"))
                self.tex_gl[aid] = t
        return self.tex_gl[aid]

    def _supplied(self, key, name):
        """A picture of a realistic model: its colour, its bumps, its roughness and metal."""
        q = (key, name)
        if q not in self.tex_gl:
            with Image.open(Path(key) / name) as im:
                im = im.convert("RGBA")
                t = self.ctx.texture(im.size, 4, im.tobytes())
            t.build_mipmaps()
            t.filter = (self.gl.LINEAR_MIPMAP_LINEAR, self.gl.LINEAR)
            t.anisotropy = 8.0
            self.tex_gl[q] = t
        return self.tex_gl[q]

    def _one_colour(self, c):
        if c not in self.tex_gl:
            self.tex_gl[c] = self.ctx.texture((1, 1), 4, bytes(c))
        return self.tex_gl[c]

    def _wrecks(self, p, l, cf, t):
        """A thing of the buyer's game after the blast. Twin of runtime/roblox/Flame/VFX/Wreck.luau: the body goes one way, every loose part its own, all of it chars."""
        if l["gone"]:
            return
        base, tr = self.placed(l, t), l["tracks"]
        burnt, heat = value(tr["burnt"], t), value(tr["heat"], t)
        own = self.binding(p["binding"], t).inverse() * cf  # where the model hangs in its place
        if self.built.get(p.get("asset"), {}).get("kind") != "model":
            i = next((i for i, q in enumerate(l["loose"]) if any(w in (p.get("asset") or "") for w in q["names"])), None)
            soot = np.array(l["soot"][0]) * 1.3 + 0.03 + np.array([0.075, 0.016, 0.003]) * min(heat, 4) * burnt  # embers in it: a light of its own would put out the light on it
            col = np.array(rgb(p["color"])) * (1 - burnt) + soot * burnt if "color" in p else soot if burnt > 0.5 else None
            m = self.mesh(p["asset"]) if p.get("asset") else None
            q = l["loose"][i]["tracks"] if i is not None else tr
            move, R = np.array(sample(q["move"], t)), euler_yxz(sample(q["turn"], t))
            here = base * CF(move, R) * own
            if i is not None and m:
                V = np.vstack([np.asarray(x["vertices"], float) for x in m["parts"].values() if len(x["vertices"])]) * np.broadcast_to(p.get("scale", 1), 3) @ own.r.T + own.p
                c = (V.min(0) + V.max(0)) / 2
                here = base * CF(c + move, R) * CF(-c) * own
            if m:
                if burnt > 0.05:  # the lamps are out and the windows gone; every part chars in a tone of its own
                    m = {**m, "parts": {n: {**x, "color": tuple(np.array(x.get("color", (0.7,) * 3)) * (1 - burnt) + soot * burnt * (0.75 + 0.9 * ((j * 0.618) % 1)))} for j, (n, x) in enumerate(m["parts"].items()) if not n.startswith(("glow", "glass"))}}
                    col = None
                self._mesh(None, m, here, p.get("scale", 1), col, 0, 1.0, p["asset"], MATERIAL["Slate"] if burnt > 0.5 else MATERIAL[p.get("material", "SmoothPlastic")], None)
            return
        folder = str(self.built[p["asset"]]["files"]["model"].parent)
        k, bent = p.get("scale", 1), [l["dent"], list(p.get("rotation", (0, 0, 0))), l["seed"], *([l["crush"]] if l.get("crush") else [])] if l["dent"] or l.get("crush") else None
        words = ["|".join(re.escape(w).replace("_", "[_ .-]?") for w in q["names"]) for q in l["loose"]]
        info, arrays = model.load(folder)
        for i, q in enumerate([None, *l["loose"]]):
            if q is not None and q["gone"]:
                continue
            if q is not None and p.get("only"):  # this prop is only a part of it: a wheel
                mine = set(model.chosen(info, p["only"], p.get("without")))
                if not mine & set(model.chosen(info, words[i - 1])):
                    continue
            only, without = (p.get("only"), [*([p["without"]] if isinstance(p.get("without"), str) else p.get("without") or []), *words]) if q is None else (words[i - 1], p.get("without"))
            tq = tr if q is None else q["tracks"]
            move, R = np.array(sample(tq["move"], t)), euler_yxz(sample(tq["turn"], t))
            if q is None:
                here = base * CF(move, R) * own
            else:
                key = (folder, only, str(without))
                if key not in self.built_boxes:
                    P = [arrays[f"p{j}"][:, :3] for j in model.chosen(info, only, without)]
                    P = np.vstack(P) if P else None
                    self.built_boxes[key] = None if P is None else np.array([P.min(0), P.max(0)])
                box = self.built_boxes[key]
                if box is None:
                    continue
                ends = np.array([[x, y, z] for x in box[:, 0] for y in box[:, 1] for z in box[:, 2]]) * k @ own.r.T + own.p
                c = (ends.min(0) + ends.max(0)) / 2
                round_ = re.search(model.WHEEL, only, re.I)  # a wheel that has turned: the corners of its box would hang below it
                low = c[1] + move[1] - (np.ptp(box[:, 1]) * float(np.max(k)) / 2 * abs(R[1, 1]) + np.ptp(box[:, 0]) * float(np.max(k)) / 2 * abs(R[1, 0]) if round_ else -((ends - c) @ R.T)[:, 1].min())
                move = move + np.array([0, max(0.0, -low), 0])  # nothing sinks into the ground it stands on
                here = base * CF(c + move, R) * CF(-c) * own
            wheel = q is not None and re.search(model.WHEEL, only, re.I)
            draw = {**p, "only": only, "without": without, "burnt": burnt * (0.92 if wheel else 1), "heat": heat, "wheel": wheel, "bent": None if wheel else bent if q is None or not bent else [round(0.07 * min(l["dent"], 1.2), 3), *bent[1:3], bent[3] if bent[3:] else None, round((34 if re.search("hood|bonnet|trunk|lid", only, re.I) else 17) * min(l["dent"], 1.2), 1)], "bare": l["shatter"]}
            if q is None and only is None and burnt > 0.02:  # the wheels that stay on it: black rubber, not bare steel, and they do not bend with the body
                self._model({**draw, "without": [*without, model.WHEEL]}, here, t)
                draw = {**draw, "only": model.WHEEL, "burnt": burnt * 0.92, "wheel": True, "bent": ["tyres"] if burnt > 0.55 else None}
            self._model(draw, here, t)

    def _stands(self, lo, hi, cf):
        """Remembers what may stand on the ground, for the dark below it."""
        self.under.append((cf.at((lo + hi) / 2), np.abs(cf.r) @ ((hi - lo) / 2), cf.r, (hi - lo) / 2))

    def _model(self, p, cf, t):
        """A realistic model as a prop: every material with its own pictures; `burnt` 0 to 1 chars it, `heat` lets the charred parts glow."""
        folder = str(self.built[p["asset"]]["files"]["model"].parent)
        ask = json.dumps([p.get("only"), p.get("without"), p.get("bent")])
        if (folder, ask, "box") not in self.built_boxes:
            V = np.vstack([v[:, :3] for _, v in model.groups_cached(folder, ask)] or [np.zeros((1, 3))])
            self.built_boxes[folder, ask, "box"] = (V.min(0), V.max(0))
        lo, hi = (v * p.get("scale", 1) for v in self.built_boxes[folder, ask, "box"])
        self._stands(lo, hi, cf)
        for m, _ in model.groups_cached(folder, ask):
            q = model.load(folder)[0]["materials"][m]
            tint = lin(rgb(p["color"])) if "color" in p and (not p.get("paint") or re.search(p["paint"], q["name"], re.I)) else None
            col = tint if tint is not None else np.array(q["color"][:3])
            burnt, clear = keyed(p.get("burnt", 0), t), q["color"][3] if q["glass"] else 1.0
            if q["glass"] and (burnt > 0.5 or p.get("bare")):  # the windows burst first
                continue
            self.put(("real", folder, ask, m), cf, p.get("scale", 1), col ** (1 / 2.2), keyed(p.get("heat", 0), t), 20, min(clear, 0.99) if q["glass"] else 1.0, 1 if q["glass"] else 0, None, burnt + (2 if burnt and p.get("wheel") else 0), real=[folder, q.get("map"), q.get("shine"), q.get("bumps"), q["rough"], q["metal"], int(q["cut"]), *q["emits"]])

    def _corners(self, m, slots=None):
        V, C = np.asarray(m["vertices"], np.float32), np.asarray(m["corners"], np.float32)
        T = np.asarray(m["triangles"], int)
        if slots is not None:
            T = T[np.isin(np.asarray(m["slots"]), slots)]
        T = T.reshape(-1, 2)
        return np.hstack([V[T[:, 0]], C[T[:, 1]], V[T[:, 0], 2:3], hard_edges(V[T[:, 0]].astype(float).reshape(-1, 3, 3))]).astype(np.float32)  # the last number remembers where a vertex sat before it was bent

    def vao(self, key):
        """Mesh buffers by key: a primitive name, ("people", piece), (asset, part) or (asset, piece, slot)."""
        if key not in self.meshes_gl:
            if isinstance(key, str):
                data = PRIMS[key]()
            elif key[0] == "real":
                data = dict(model.groups_cached(key[1], key[2]))[key[3]]
            elif key[0] == "people":
                data = people.corners(key[1])
            elif len(key) == 2:
                data = self._corners(self.mesh(key[0])["parts"][key[1]])
            else:
                data = self._corners(next(p for p in self.mesh(key[0])["pieces"] if p["id"] == key[1]), [key[2]])
            self.meshes_gl[key] = self._make(data, material=20 if key[0] == "real" else 0) if len(data) else None
        return self.meshes_gl[key]

    def _make(self, data, dynamic=False, material=0):
        real = data.shape[1] == 8 and material == 20
        if real:
            data = np.hstack([data, np.zeros((len(data), 4), np.float32)]).astype(np.float32)
        elif data.shape[1] == 8:
            data = np.hstack([data, data[:, 2:3], hard_edges(data[:, :3].astype(float).reshape(-1, 3, 3))]).astype(np.float32)
        c = self.ctx
        vb, ib = c.buffer(data.tobytes(), dynamic=dynamic), c.buffer(reserve=80 * 256, dynamic=True)
        inst = (ib, "4f 4f 4f 4f 4f/i", "i0", "i1", "i2", "i_col", "i_par")
        shadow = lambda: c.vertex_array(self.p["shadow"], [(vb, "3f 36x", "in_pos"), (ib, "4f 4f 4f 32x/i", "i0", "i1", "i2")])
        if real:
            return {"vb": vb, "ib": ib, "main": c.vertex_array(self.p["real"], [(vb, "3f 3f 2f 16x", "in_pos", "in_nrm", "in_uv"), inst]), "shadow": shadow(), "n": len(data)}
        a, s = (c.vertex_array(self.p[k], [(vb, "3f 3f 2f 1f 3f", "in_pos", "in_nrm", "in_uv", "in_rest", "in_edge"), inst]) for k in ("mesh", "solid"))
        return {"vb": vb, "ib": ib, "main": a, "solid": s, "shadow": shadow(), "n": len(data)}

    # -- gathering what is on screen -------------------------------------------------------------------------------------
    def put(self, key, cf: CF, size, color, em=0.0, mat=0, op=1.0, mode=0, skin=None, seed=0.0, **extra):
        op = min(op, 0.99) if mat == 24 else op  # a window is never solid
        s = np.broadcast_to(np.asarray(size, float), (3,))
        M = cf.r * s
        row = [*M[0], cf.p[0], *M[1], cf.p[1], *M[2], cf.p[2], *[max(0.0, float(c)) for c in color], op, em, mat, seed, mode]
        blended = mode > 0 or op < 0.995
        if blended and mode == 0:
            row[-1] = 1
            row[16] = max(em, 0.0) if em else 0.0
        extra = {"cut": True} if mat == FROND and not extra else extra
        k = (key, skin, json.dumps(extra, sort_keys=True) if extra else "")
        self.batch[blended].setdefault(k, [[], extra, cf.p])[0].append(row)

    def _mesh(self, c, m, cf, scale, color, em, opacity=1.0, aid=None, mat=0, skin=None, mode=0, seed=0.0, glow=1.0, scroll=None, edge=None):
        k = np.broadcast_to(np.asarray(scale, float), (3,))
        for name, part in m["parts"].items():
            hot = name.startswith("glow")
            own = color if color is not None and not hot else part.get("color", (0.7,) * 3)
            e = {**({"scroll": scroll} if scroll and any(scroll) else {}), **(edge or {})}
            self.put((aid, name), cf, k, own, max(em, 2.6 * glow if hot else 0), mat, opacity, mode, skin if not hot else None, seed, **e)

    def _sheet_quads(self, tex, P, UV, col, add, bias=0.0, hard=False):
        """P (n,4,3), UV (n,4,2), col (n,4) or (n,4,4) in linear light with straight alpha."""
        n = len(P)
        if n:
            col = np.asarray(col, float)
            col = np.repeat(col[:, None], 4, 1) if col.ndim == 2 else col
            self.sprites.append((np.asarray(P, np.float32), np.asarray(UV, np.float32), col.astype(np.float32), tex, np.broadcast_to(np.asarray(add, np.float32), (n,)), np.broadcast_to(np.asarray(bias, np.float32), (n,)), hard))

    def lit(self, P):
        """What an ambient-lit sprite receives at each point: stage light plus every point light in range."""
        out = np.broadcast_to(self.amb, (len(P), 3)).copy()
        for p, r, c, _ in self.lights:
            a = np.clip(1 - np.linalg.norm(P - p, axis=1) / max(r, 1e-3), 0, 1) ** 2
            out += a[:, None] * c * 0.8
        return out

    def _strip(self, c, glow, pts, widths, tint, op, add, tex="~cross", uv=None, boost=1.0):
        P = np.asarray(pts, float)
        w = np.asarray(widths, float)
        keep = np.concatenate([[True], np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-5])
        P, w = P[keep], w[keep]
        if len(P) < 2:
            return
        T = np.gradient(P, axis=0)
        N = np.cross(T, self.cam.p - P)
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        for i in range(1, len(N)):
            if N[i] @ N[i - 1] < 0:
                N[i] = -N[i]
        thin = 1.5 * np.linalg.norm(P - self.cam.p, axis=1) / self.focal
        o = op * np.clip(w / thin, 0.12, 1) ** 0.8
        w = np.maximum(w, thin)
        A, B = P - N * w[:, None] / 2, P + N * w[:, None] / 2
        Q = np.stack([A[:-1], B[:-1], B[1:], A[1:]], 1)
        u = np.linspace(0, 1, len(P)) if uv is None else uv
        UV = np.stack([np.stack([u[:-1], np.ones(len(u) - 1)], 1), np.stack([u[:-1], np.zeros(len(u) - 1)], 1), np.stack([u[1:], np.zeros(len(u) - 1)], 1), np.stack([u[1:], np.ones(len(u) - 1)], 1)], 1)
        col = np.zeros((len(Q), 4, 4))
        col[..., :3] = lin(tint) * boost
        col[:, 0, 3] = col[:, 1, 3] = o[:-1]
        col[:, 2, 3] = col[:, 3, 3] = o[1:]
        self._sheet_quads(tex, Q, UV, col, add, 0.05)

    def _particle_table(self, l):
        k = ("table", l["id"])
        if k not in self.tex:
            q = self.particles[l["id"]]
            if not q:
                self.tex[k] = None
            else:
                born = np.array([x[0] for x in q])
                fr = [self.start_frames[l["id"]]] * len(q) if l["kind"] == "burst" else [self.frame(l, x[0]) for x in q]
                self.tex[k] = {"born": born, "life": np.array([x[1] for x in q]), "o": np.array([x[2] for x in q]), "v": np.array([x[3] for x in q]), "rot": np.array([x[4] for x in q]), "rs": np.array([x[5] for x in q]),
                               "wo": np.array([f.at(x[2]) for f, x in zip(fr, q)]), "wv": np.array([f.vec(x[3]) for f, x in zip(fr, q)])}
        return self.tex[k]

    def _burst(self, c, l, t, glow):
        q = self._particle_table(l)
        if q is None:
            return
        age = t - q["born"]
        m = (age >= 0) & (age < q["life"])
        if not m.any():
            return
        age, x = age[m], (age[m] / q["life"][m])
        o, v = q["wo"][m], q["wv"][m]
        if l["space"] == "local":
            f = self.frame(l, t)
            o, v = q["o"][m] @ f.r.T + f.p, q["v"][m] @ f.r.T
        k, acc = l["drag"] * choreo.LN2, np.array(l["acceleration"], float)
        if k < 1e-6:
            pos, vel = o + v * age[:, None] + acc * 0.5 * age[:, None] ** 2, v + acc * age[:, None]
        else:
            e = np.exp(-k * age)[:, None]
            pos, vel = o + v * (1 - e) / k + acc * ((age[:, None] - (1 - e) / k) / k), v * e + acc * (1 - e) / k
        size, op = life(l["size"], x)[:, 0], life(l["opacity"], x)[:, 0]
        sq = 2 ** (life(l["squash"], x)[:, 0] * 0.8)
        col = lin(life(l["color"], x)) * l["brightness"]
        em = l["lightEmission"]
        if l["lightInfluence"] > 0:
            col = col * (1 - l["lightInfluence"] + l["lightInfluence"] * self.lit(pos))
        R, U, Z = (self.cam.r[:, i] for i in range(3))
        n = len(pos)
        if l["orientation"].startswith("Velocity"):
            UP = vel / np.maximum(np.linalg.norm(vel, axis=1, keepdims=True), 1e-6)
            RT = np.cross(UP, self.cam.p - pos)
            RT /= np.maximum(np.linalg.norm(RT, axis=1, keepdims=True), 1e-6)
        else:
            a = np.radians(q["rot"][m] + q["rs"][m] * age)[:, None]
            RT, UP = R * np.cos(a) + U * np.sin(a), U * np.cos(a) - R * np.sin(a)
        seen = size * sq / np.maximum(np.linalg.norm(pos - self.cam.p, axis=1), 1e-3)  # a small drop right at the lens would be a white blob over half the picture
        size = size * np.minimum(1, (0.07 + 0.09 * size * sq) / np.maximum(seen, 1e-6))
        hw, hh = (size / 2 / sq)[:, None], (size / 2 * sq)[:, None]
        P = np.stack([pos - RT * hw - UP * hh, pos + RT * hw - UP * hh, pos + RT * hw + UP * hh, pos - RT * hw + UP * hh], 1)
        b = self.built.get(l.get("asset"), {})
        pb = b.get("info", {}).get("playback") if b.get("status") == "ready" else None
        UV = np.broadcast_to(np.array([(0, 1), (1, 1), (1, 0), (0, 0)], float), (n, 4, 2)).copy()
        if pb:
            g = pb["columns"]
            f = np.minimum(pb["frames"] - 1, (x * pb["frames"]).astype(int))
            UV = (UV + np.stack([f % g, f // g], 1)[:, None]) / g
            UV = np.clip(UV, 0, 1 - 1e-6)
        ready = self.texture(l.get("asset")) is not None
        self._sheet_quads(l["asset"] if ready else "~dot", P, UV, np.hstack([col, (op * (1 if ready else 0.6))[:, None]]), em, l["zOffset"])

    _stream = _burst

    def _card(self, c, l, t, glow):
        tr = l["tracks"]
        w, h = sample(tr["size"], t)
        f = self.placed(l, t) * CF(sample(tr["move"], t))
        op, col = value(tr["opacity"], t), lin(sample(tr["color"], t)) * value(tr["brightness"], t)
        if op < 0.003 or max(w, h) < 1e-3:
            return
        if "lit" in l:  # a picture of something real is as bright as the place it is in
            env = self.lit(f.p[None])[0] * 1.25
            most = float(env.max())
            if most > 1:  # smoke beside a flash gets brighter, not another colour
                env = env / most * (1 + 0.8 * (1 - math.exp(-(most - 1) * 0.5)))
            col = col * (1 - l["lit"] + l["lit"] * env)
        if l.get("axial") and "lit" in l:  # a cloud on a card: looked at along its axis there is nothing left of it, so it goes before it becomes a line
            look = unit(self.cam.p - f.p)
            q = min(1.0, max(0.0, (math.sqrt(max(0.0, 1 - float(f.r[:, 0] @ look) ** 2)) - 0.22) / 0.38))
            op *= q * q * (3 - 2 * q)
        if l["faceCamera"]:
            f = CF(f.p, np.column_stack([self.cam.r[:, 0], self.cam.r[:, 2], -self.cam.r[:, 1]]))
        elif l.get("axial"):  # it keeps its own X and rolls about it toward whoever looks, like the flash before a barrel
            X = f.r[:, 0]
            Y = self.cam.p - f.p
            Y = Y - X * (Y @ X)
            Y = Y / max(float(np.linalg.norm(Y)), 1e-6)
            f = CF(f.p, np.column_stack([X, Y, np.cross(X, Y)]))
        a = math.radians(value(tr["spin"], t))
        X, Z = f.r[:, 0] * math.cos(a) - f.r[:, 2] * math.sin(a), f.r[:, 0] * math.sin(a) + f.r[:, 2] * math.cos(a)
        n = 1 if l["faceCamera"] or l.get("axial") or max(w, h) < 3 else 6  # a flash that is cut into tiles shows straight seams in its smoke
        g = np.linspace(0, 1, n + 1)
        cell = [(u0, u1, v0, v1) for u0, u1 in zip(g, g[1:]) for v0, v1 in zip(g, g[1:])]
        UV = np.array([[(u0, v1), (u1, v1), (u1, v0), (u0, v0)] for u0, u1, v0, v1 in cell])
        P = f.p + (UV[..., :1] - 0.5) * w * X + (UV[..., 1:] - 0.5) * h * Z
        ready = self.texture(l.get("asset")) is not None
        UV = np.clip(UV, 0.001, 0.999)
        if ready and (q := choreo.cell(l, t)):
            UV = np.clip(UV, 0.01, 0.99) * q[0] + q[1:]
        self._sheet_quads(l["asset"] if ready else "~dot", P, UV, np.tile([*col, op], (len(P), 1)), 1.0 if l["blend"] == "additive" else 0.0, l["zOffset"] + 0.02,
                          "lit" in l and not l["faceCamera"] and not l.get("axial") and l["blend"] != "additive")  # soot on a road, a hole in a wall: it lies on something and does not fade where it touches it

    def _shape(self, c, l, t, glow):
        tr = l["tracks"]
        s = np.array(sample(tr["size"], t))
        op, col = value(tr["opacity"], t), sample(tr["color"], t)
        if op < 0.01 or s.max() < 0.01:
            return
        f = self.placed(l, t)
        f = (CF(f.p, self.cam.r) if l.get("faceCamera") else f) * CF(sample(tr["move"], t)) * CF((0, 0, 0), axis_angle(l["spinAxis"], math.radians(value(tr["spin"], t))))
        film = {"cell": [round(x, 5) for x in q]} if (q := choreo.cell(l, t)) else {}
        neon, br, mat = l["material"] in ("Neon", "ForceField"), value(tr["brightness"], t), MATERIAL[l["material"]]
        em, mode = (max(0.001, br * (1.0 if sum(col) < 0.1 else 1.6)) if neon else 0.0), 0
        if l.get("skin") and (l["blend"] == "additive" or neon):
            mode = 2 if l["blend"] == "additive" else 1
            em = max(br, 0.004) if neon else (0.0 if mode == 1 else 1.0)  # Neon art shines by itself at any brightness; plain art takes the light
        elif l.get("skin") and l["material"] == "SmoothPlastic" and not l.get("asset") is None and l["castShadow"] is False and self.built.get(l["skin"], {}).get("info", {}).get("measure", {}).get("meanAlpha", 1) < 0.9:
            mode, em = 1, 0.0
        m = self.mesh(l.get("asset"))
        if m and l["asset"] in self.halves:
            self._half(l["asset"], f, s, op)
            self._mesh(c, {"parts": {k: v for k, v in m["parts"].items() if k in ("glow-inside", "inside", "inside-deep")}}, f, s, None, em, op, l["asset"], mat, glow=br)
        elif m:
            self._mesh(c, m, f, s, col if neon or l.get("skin") or tuple(col) != (1, 1, 1) else None, em, op, l["asset"], mat, l.get("skin"), mode, 0.0, br, [round(x, 4) for x in sample(tr["scroll"], t)], {**self.edge(l, t), **film})
        else:
            self.put(l["shape"], f, s, col, em, mat, op, mode, l.get("skin"), **self.edge(l, t), **film)

    def edge(self, l, t) -> dict:
        """Glowing edges for any solid: how wide, how bright, what colour."""
        tr = l["tracks"]
        if "edgeGlow" not in tr or (g := value(tr["edgeGlow"], t)) < 0.004:
            return {}
        return {"edge": [round(float(x), 4) for x in (*lin(sample(tr["edgeColor"], t)), g, l.get("edgeWidth") or 0.12)]}

    def _piece(self, c, l, cf, size, color, mesh, em=0.0, op=1.0, i=0):
        near = choreo.clear(float(np.linalg.norm(cf.p - self.cam.p)), float(max(size)))
        if near < 0.02:
            return
        size = np.array(size) * near
        if mesh:
            aid = l["asset"]
            if l.get("variants"):
                aid = ([l["asset"]] + l["variants"])[i % (1 + len(l["variants"]))]
                mesh = self.mesh(aid)
            name, part = next(iter(mesh["parts"].items()))
            self.put((aid, name), cf, np.array(size) / np.maximum(part["size"], 1e-3), color, em * 2.2, MATERIAL[l["material"]], op, 0, l.get("skin"), i * 0.37, **self.edge(l, self.now))
        else:
            self.put(l.get("shape", "Block"), cf, size, color, em * 2.2, MATERIAL[l["material"]], op, 0, None, i * 0.37, **self.edge(l, self.now))

    def _orbit(self, c, l, t, glow):
        f, plane = self.placed(l, t), np.array(l["rotation"]).reshape(3, 3)
        base = CF(f.p, f.r @ plane.T)
        p, mesh, op = {**l, "plane": plane}, self.mesh(l.get("asset")), value(l["tracks"]["opacity"], t)
        for i, q in enumerate(l["pieces"]):
            pos, rot, k = choreo.eval_orbit(q, p, t)
            if k * op > 0.02:
                col = sample(l["tracks"]["color"], t) if "color" in l["tracks"] else l["tint"][q["c"]]
                self._piece(c, l, CF(base.at(pos), base.r @ rot), np.array(q["s"]) * k, col, mesh, 1.0 if l["material"] == "Neon" else 0, op, i)

    def _debris(self, c, l, t, glow):
        f, mesh = self.placed(l, t), self.mesh(l.get("asset"))
        for i, q in enumerate(l["pieces"]):
            r = choreo.eval_piece(q, l, t - l["start"])
            if r:
                pos, rot, _, k = r
                col = sample(l["tracks"]["color"], t) if "color" in l["tracks"] else l["tint"][q["c"]]
                self._piece(c, l, CF(f.at(pos), f.r @ rot), np.array(q["s"]) * k, col, mesh, 1.0 if l["material"] == "Neon" else 0, 1.0, i)

    def _fracture(self, c, l, t, glow):
        f, data, tr = self.placed(l, t), self.mesh(l["asset"]), l["tracks"]
        seam, body = sample(tr["seamColor"], t), sample(tr["color"], t) if "color" in tr else (0.13, 0.13, 0.16)
        hot, mat = value(tr["seamGlow"], t), MATERIAL[l["material"]]
        by, rim = {p["id"]: p for p in data["pieces"]} if data else {}, self.edge(l, t)
        for i, q in enumerate(l["pieces"]):
            r = choreo.eval_piece(q, {**l, "gravity": l["gravity"] * q["g"]}, t - l["start"])
            if r is None:
                r = (np.array(q["o"]), np.eye(3), 1.0, np.ones(3)) if t - l["start"] < q["d"] else None
            if r is None:
                continue
            pos, rot, _, k = r
            if "normal" in l:
                off, H = choreo.half_pose(q, l, t)
                pos, rot = H @ pos + off, H @ rot
            cf = CF(f.at(pos), f.r @ rot)
            if q["id"] in by:
                s = l["scale"] * k
                for slot in sorted(set(by[q["id"]]["slots"])):
                    key = (l["asset"], q["id"], slot)
                    if self.vao(key):
                        if slot == 0:
                            self.put(key, cf, s, body, -1.0 if l["material"] == "Neon" else 0, mat, 1, 0, l.get("skin"), **rim)
                        elif l.get("molten"):
                            self.put(key, cf, s, np.array(seam) * 0.25, max(0.02, hot * (1 if slot == 1 else 0.6)), 7, 1, 0, None, i * 0.37, **(rim or {"edge": [*[round(float(x), 4) for x in lin(seam)], 0.0, l.get("edgeWidth") or 0.3]}), hot=[round(float(x), 4) for x in lin(seam)])
                        else:
                            self.put(key, cf, s, seam if slot == 1 else np.array(seam) * 0.8, max(0.02, hot * (1 if slot == 1 else 0.45)), 0, 1, 0, l.get("seamSkin"))
            else:
                self.put("Block", cf, np.array(q["s"]) * k, body, 0, mat)

    def _bolt(self, c, l, t, glow):
        tr, f = l["tracks"], self.placed(l, t)
        to = self.binding(l["to"], choreo.wall(l, t)).p if l.get("to") else f.at(l["toOffset"])
        op, w, rev = value(tr["opacity"], t), value(tr["width"], t), value(tr["reveal"], t)
        if op < 0.01 or rev <= 0:
            return
        for s in range(l["strands"]):
            a0, roll = bolt_start(l, s, t, f, to)
            fr = choreo.bolt_frame(a0, to)
            if fr is None:
                continue
            for line in l["variants"][(int((t - l["start"]) * l["restrike"]) + s) % len(l["variants"])]:
                pts, ws, grow = choreo.eval_bolt(line, fr, roll, rev)
                if grow > 0:
                    self._strip(c, glow, pts, [x * w * l["haloWidth"] * choreo.halo_end(i, len(ws)) for i, x in enumerate(ws)], sample(tr["haloColor"], t), op * l["haloOpacity"], 1.0, boost=1.2)
                    self._strip(c, glow, pts, [x * w * max(0.15, choreo.halo_end(i, len(ws))) for i, x in enumerate(ws)], sample(tr["color"], t), op, 1.0, boost=3.0)

    def _band(self, l, P, W, C, U, aid, m=2):
        """A textured strip that faces the camera, as a beam does: places, widths, colours with opacity, and how many pictures lie before each place."""
        T = np.gradient(P, axis=0)
        N = np.cross(T, self.cam.p - P)
        size = np.linalg.norm(N, axis=1, keepdims=True)
        N = np.where(size > 1e-6, N / np.maximum(size, 1e-6), [[0.0, 1.0, 0.0]])
        for i in range(1, len(N)):
            if N[i] @ N[i - 1] < 0:
                N[i] = -N[i]
        g = np.linspace(-0.5, 0.5, m + 1)
        G = P[:, None] + N[:, None] * (W[:, None] * g)[..., None]
        cells = lambda X: np.stack([X[:-1, :-1], X[1:, :-1], X[1:, 1:], X[:-1, 1:]], 2).reshape(-1, 4, X.shape[-1])
        UV = np.stack(np.broadcast_arrays(U[:, None], np.clip(g + 0.5, 0.002, 0.998)[None]), 2)
        C = np.repeat(C[:, None], m + 1, 1).copy()
        if l["lit"]:
            C[..., :3] *= 1 - l["lit"] + l["lit"] * self.lit(P)[:, None]
        self._sheet_quads(aid if self.texture(aid) is not None else "~cross", cells(G), cells(UV), cells(C), 1.0 if l["blend"] == "additive" else 0.0, l["zOffset"])

    def _strand(self, c, l, t, glow):
        tr, f, op = l["tracks"], self.placed(l, t), value(l["tracks"]["opacity"], t)
        if op < 0.01:
            return
        to = self.binding(l["to"], choreo.wall(l, t)).p if l.get("to") else f.at(l["toOffset"])
        far, col = float(np.linalg.norm(to - f.p)), lin(sample(tr["color"], t)) * l["brightness"]
        for run in choreo.eval_strand(l, t, f.p, to):
            P, W, O, U = choreo.through(run["p"], run["w"], run["o"], run["u"])
            self._band(l, P, W, np.column_stack([np.tile(col, (len(P), 1)), O * op]), (U * far - l["flow"] * (t - l["start"])) / l["tile"] + l["phase"], l["asset"])

    def _river(self, c, l, t, glow):
        """What something that moves leaves behind, laid into the world: places at fixed moments, so the picture stays where it was laid."""
        step, stop = choreo.river_step(l), min(t, l["stop"])
        if stop - l["start"] < 1e-3:
            return
        k = ("laid", l["id"])
        if k not in self.tex:
            n = int((l["stop"] - l["start"]) / step) + 1
            laid = np.array([self.frame(l, l["start"] + i * step).p for i in range(n + 1)])
            self.tex[k] = laid, np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(laid, axis=0), axis=1))])
        laid, far = self.tex[k]
        i1 = min(len(laid) - 1, int((stop - l["start"]) / step + 1e-6))
        i0 = max(0, int(math.ceil((t - l["life"] - l["start"]) / step - 1e-6)))
        if i0 > i1:
            return
        ids = list(range(i0, i1 + 1))
        ts, P, S = [l["start"] + i * step for i in ids], [laid[i] for i in ids], [far[i] for i in ids]
        head = self.frame(l, stop).p
        gap = float(np.linalg.norm(head - P[-1]))
        if gap > 1e-3:
            ids, ts, P, S = [*ids, ids[-1] + 1], [*ts, stop], [*P, head], [*S, S[-1] + gap]
        if len(P) < 2:
            return
        age = t - np.array(ts)
        even = step * l["pieces"] / l["life"]  # neighbours sway together, however close they lie
        P = np.array([p + choreo.river_drift(l, i * even, a) for p, i, a in zip(P, ids, age)])
        q = np.clip(age / l["life"], 0, 1)
        P, S, q, age = choreo.through(P, S, q, age)
        C = np.column_stack([lin(life(l["color"], q)) * l["brightness"], life(l["opacity"], q)])
        wide = value(l["tracks"]["width"], t)
        W, U = wide * life(l["widthScale"], q)[:, 0] * (0.08 + 0.92 * np.clip(S / max(1.2 * wide, 1e-6), 0, 1)) * choreo.river_tip(l, t - age), (S - l["flow"] * (t - l["start"])) / l["tile"] + l["phase"]
        n = len(l["wear"])
        worn = np.minimum(n - 1, ((q[:-1] + q[1:]) / 2 * n).astype(int))
        for a in range(n):  # every stretch of it wears the picture of its age
            for j in np.split(np.flatnonzero(worn == a), np.flatnonzero(np.diff(np.flatnonzero(worn == a)) > 1) + 1):
                if len(j):
                    r = slice(j[0], j[-1] + 2)
                    self._band(l, P[r], W[r], C[r], U[r], l["wear"][a], 6)  # finer across: a bend is a fan, and a coarse one shows its seams as a comb

    def _swarm(self, c, l, t, glow):
        """Thousands of small neon parts, longer the faster they fly."""
        tr = l["tracks"]
        op, big = value(tr["opacity"], t), value(tr["size"], t)
        if op < 0.01 or big < 1e-3:
            return
        P, seen = choreo.eval_swarm(l, t, self.placed(l, t), self.figure)
        h = 1 / 60
        Q, _ = choreo.eval_swarm(l, max(l["start"], t - h), self.placed(l, max(l["start"], t - h)), self.figure)
        V = (P - Q) / h
        speed = np.linalg.norm(V, axis=1)
        b, (lo, hi) = choreo.unpack(l["bits"], choreo.SWARM_BITS), l["sizeRange"]
        beat = 1 - l["twinkle"] * (0.5 + 0.5 * np.sin(t * (5 + 9 * b[:, 2]) + 40 * b[:, 1]))
        size = (lo + (hi - lo) * b[:, 3] ** 3) * big * seen
        m = size > 1e-3
        if not m.any():
            return
        P, V, speed, size, beat, b = P[m], V[m], speed[m], size[m], beat[m], b[m]
        heat = np.clip(speed / l["hotSpeed"], 0, 1)[:, None]
        base = np.tile(np.array(sample(tr["color"], t)), (len(P), 1))
        if l["tint"]:
            base = np.array(l["tint"])[np.minimum((b[:, 2] * len(l["tint"])).astype(int), len(l["tint"]) - 1)]
        col = lin(base) * (1 - heat) + lin(np.array(sample(tr["hotColor"], t))) * heat
        col = col * (value(tr["brightness"], t) * beat * (1 + 0.8 * heat[:, 0]))[:, None]
        long = size * np.minimum(l["longest"], 1.6 + l["stretch"] * speed / np.maximum(size, 1e-6))
        UP = np.where(speed[:, None] > 0.5, V / np.maximum(speed, 1e-6)[:, None], np.stack([np.sin(20 * b[:, 1]), np.cos(20 * b[:, 1]), np.sin(13 * b[:, 2])], 1))
        UP /= np.maximum(np.linalg.norm(UP, axis=1, keepdims=True), 1e-6)
        RT = np.cross(UP, self.cam.p - P)
        RT /= np.maximum(np.linalg.norm(RT, axis=1, keepdims=True), 1e-6)
        far = np.linalg.norm(P - self.cam.p, axis=1)
        thin = 1.3 * far / self.focal  # never thinner than a pixel: what is too small to draw gets fainter instead
        o = op * np.clip(size / thin, 0.1, 1) * np.clip((far - 1.5) / 3, 0, 1)
        w, k = np.maximum(size, thin)[:, None] * 0.5, long[:, None] * 0.5
        k = np.maximum(k, w)
        UV = np.broadcast_to(np.array([(0, 1), (1, 1), (1, 0), (0, 0)], float), (len(P), 4, 2)).copy()
        for wide, power, add in ((1.5, 1.0, 0.75), (4.2, 0.16, 1.0)):
            a, e = RT * w * wide, UP * (k + w * (wide - 1))
            self._sheet_quads("~dot", np.stack([P - a - e, P + a - e, P + a + e, P - a + e], 1), UV, np.hstack([col, (o * power)[:, None]]), add, 0.05)

    def _ribbon(self, c, l, t, glow):
        P, UV = choreo.eval_ribbon({**l, "segments": l["segments"] * 2, "across": max(4, l["across"])}, t)
        f, tr = self.placed(l, t), l["tracks"]
        W = P @ f.r.T + f.p
        op, col, tex = value(tr["opacity"], t), lin(sample(tr["color"], t)) * l["brightness"], self.texture(l.get("asset"))
        for s in (0, 1):
            Q = np.stack([W[s, :-1, :-1], W[s, 1:, :-1], W[s, 1:, 1:], W[s, :-1, 1:]], 2).reshape(-1, 4, 3)
            U = np.stack([UV[s, :-1, :-1], UV[s, 1:, :-1], UV[s, 1:, 1:], UV[s, :-1, 1:]], 2).reshape(-1, 4, 2)
            N = np.cross(Q[:, 1] - Q[:, 0], Q[:, 3] - Q[:, 0])
            N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
            V = self.cam.p - Q.mean(1)
            V /= np.linalg.norm(V, axis=1, keepdims=True)
            sh = 0.5 + 0.8 * np.abs(np.sum(N * V, 1)) if l["blend"] != "additive" else np.ones(len(Q))
            self._sheet_quads(l["asset"] if tex is not None else "~cross", Q, U, np.hstack([col * sh[:, None], np.full((len(Q), 1), op)]), 1.0 if l["blend"] == "additive" else 0.0)
            if l["rimWidth"]:
                self._strip(c, glow, W[s, :, 0 if s == 0 else -1], [l["rimWidth"]] * W.shape[1], sample(tr["rimColor"], t), op, 1.0, boost=2)

    def _surface(self, c, l, t, glow):
        tr, f = l["tracks"], self.placed(l, t)
        if value(tr["opacity"], t) < 0.02:
            return
        first = min((p["release"] for p in l["patches"]), default=1e9)
        jobs = [(None, 0.0, 1.0)] if t < first else [(i, *choreo.patch_wear(p, t)) for i, p in enumerate(l["patches"])]
        N, M = max(24, l["segments"] * 2), max(8, l["across"] * 2)
        for me, wear, op in jobs:
            if op <= 0.01:
                continue
            b = l["patches"][me]["bounds"] if me is not None else [0, 1, 0, 1]
            n, m = max(6, int(N * (b[1] - b[0])) + 1), max(5, int(M * (b[3] - b[2])) + 1)
            u, v = np.linspace(b[0], b[1], n + 1), np.linspace(b[2], b[3], m + 1)
            P, strain = choreo.eval_surface(l, t, u, v, me)
            P = P @ f.r.T + f.p
            nr = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1))
            nr /= np.maximum(np.linalg.norm(nr, axis=2, keepdims=True), 1e-9)
            U, V = np.meshgrid(u, v, indexing="ij")
            data = np.concatenate([P, nr, U[..., None], V[..., None], strain[..., None]], 2).astype(np.float32)
            self.sheets.append((l, me, wear, op, n, m, data, t))

    def _spine(self, c, l, t, glow):
        m, tr = self.mesh(l["asset"]), l["tracks"]
        if m is None:
            return
        f, op = self.placed(l, t), value(tr["opacity"], t)
        ph, inked, drag = value(tr["sway"], t), 6 if l.get("inked") else 0, l.get("drag", 0.0)

        def pose(x):
            hp, hF = choreo.eval_spine(l, x, [0.0])
            return f * CF(hp[0], hF[0] @ euler_yxz(sample(tr["headTurn"], x)))
        head = pose(t)
        hinge = np.array(m["sockets"].get("jaw", (0, 0, 0)))
        jaw = head * CF(hinge) * CF((0, 0, 0), axis_angle((1, 0, 0), -math.radians(value(tr["jaw"], t)))) * CF(-hinge)
        pulse = [round(value(tr["pulse"], t), 3), l["pulseWidth"], round(value(tr["pulseStrength"], t), 3)]
        pc, tint = [round(x, 4) for x in lin(sample(tr["pulseColor"], t))], np.array(sample(tr["color"], t))
        marks, inner = value(tr["markGlow"], t), value(tr["mouthGlow"], t)
        mark, mouth = sample(tr["markColor"], t), sample(tr["mouthColor"], t)
        for name, part in m["parts"].items():
            hot, fin = name.startswith("glow"), "fin" in name or "tail" in name
            key, col = (l["asset"], name), np.array(part["color"]) * tint
            role = "finSkin" if fin else "bellySkin" if name in ("body-belly", "jaw-hide", "head-throat") else "mouthSkin" if name in ("head-palate", "jaw-inner") else "skin" if "plate" in name else None
            skin = l.get(role) if role else None
            if l.get("hide") and name in ("body-back", "head-hide", "head-horn-top"):
                col = np.array(l["hide"]) * tint * (1.0 if name != "head-horn-top" else 1.6)
            col = tint * (1.0 if role != "finSkin" else 1.25) if skin else col  # these pictures carry their own colour
            em = 0.0
            if hot:
                eye = name == "glow-head-eye"
                col, em = np.array(mark) * tint, marks * (1.25 if eye else 1.0)
            elif role == "finSkin":
                em = -l.get("finGlow", 0.5)
            elif role == "bellySkin":
                em = -0.42 if name == "jaw-hide" else -0.34
            elif name in ("head-horn", "head-teeth", "jaw-teeth"):
                em = -0.34  # bone stays pale in shadow
            elif name in ("head-palate", "jaw-inner", "jaw-tongue") and inner > 0.01:
                col, em = np.array(mouth) * (1.0 if name != "jaw-tongue" else 0.5), inner * (1.0 if name != "jaw-tongue" else 0.3)  # the tongue lies in front of the light
            share = {"body-belly": 1.0, "body-back": 0.30, "body-plate": 0.34, "jaw-hide": 0.55, "head-throat": 1.0, "head-plate": 0.10, "glow-body-line": 1.4}.get(name, 0.0)  # light inside shows through the belly, less through the armour
            glowing = {"pulse": [pulse[0], pulse[1], round(pulse[2] * share, 3)], "pulseColor": pc}
            if "body" not in name and not (drag and fin):
                self.put(key, jaw if name.startswith("jaw") else head, 1.0, col, em, inked, op, 0, skin, **glowing)
                continue
            k = ("rest", *key)
            if k not in self.tex:
                self.tex[k] = self._corners(part)
            D = self.tex[k]
            out = D.copy()
            late = [t] if not (drag and fin) else [t - drag * q for q in (0, 0.25, 0.5, 0.75, 1)]  # a fin's tip is where its root was a moment ago
            if "body" not in name:
                poses = [pose(x) for x in late]
                sets = [(D[:, :3] @ q.r.T + q.p, D[:, 3:6] @ q.r.T) for q in poses]
            else:
                z, x, y = D[:, 2].astype(float), D[:, 0].astype(float), D[:, 1:2].astype(float)
                if l.get("pulseSwell") and pulse[2] > 0:  # whatever it swallowed pushes the body outward as it goes down
                    fat = 1 + l["pulseSwell"] * min(1, pulse[2]) * np.exp(-((z - pulse[0]) / pulse[1]) ** 2)
                    x, y = x * fat, y * fat[:, None]
                if fin:
                    x = x + l["finLag"] * 0.35 * np.hypot(D[:, 0], D[:, 1]) * np.sin(2 * math.pi * (z / 16 - 1.5 * ph))
                grid = np.arange(math.floor(z.min()), math.ceil(z.max()) + 1.01, 0.5)
                q = np.clip((z - grid[0]) / 0.5, 0, len(grid) - 1.001)
                i, w = q.astype(int), (q % 1)[:, None]
                sets = []
                for when in late:
                    p, F = choreo.eval_spine(l, when, grid)
                    pp, FF = p[i] * (1 - w) + p[i + 1] * w, F[i] * (1 - w[..., None]) + F[i + 1] * w[..., None]
                    sets.append(((pp + FF[:, :, 0] * x[:, None] + FF[:, :, 1] * y) @ f.r.T + f.p, np.einsum("nij,nj->ni", FF, D[:, 3:6]) @ f.r.T))
            if len(sets) == 1:
                out[:, :3], out[:, 3:6] = sets[0]
            else:
                q = np.clip(D[:, 6], 0, 1) ** 1.3 * (len(sets) - 1)
                i, w, n = np.minimum(q.astype(int), len(sets) - 2), None, np.arange(len(D))
                w = (q - i)[:, None]
                P, N = np.stack([a for a, _ in sets]), np.stack([b for _, b in sets])
                move = P[i, n] * (1 - w) + P[i + 1, n] * w - P[0]
                far = np.linalg.norm(move, axis=1, keepdims=True)
                cap = l.get("dragLimit", 6.0) * np.clip(D[:, 6:7], 0, 1)
                out[:, :3] = P[0] + move * np.where(far > 1e-6, cap * np.tanh(far / np.maximum(cap, 1e-6)) / np.maximum(far, 1e-6), 0)
                out[:, 3:6] = N[0]
            if ("dyn", l["id"], *key) not in self.meshes_gl:
                self.meshes_gl[("dyn", l["id"], *key)] = self._make(out, True)
            self.meshes_gl[("dyn", l["id"], *key)]["vb"].write(out.tobytes())
            self.put(("dyn", l["id"], *key), CF(), 1.0, col, em, inked, op, 0, skin, **glowing)
        for q in l.get("whiskers", []):
            s = np.linspace(0, 1, 26)
            P = np.array([(jaw if q["jaw"] else head).at(w) if j == 0 else pose(t - q["lag"] * u ** 1.15).at(w) for j, (u, w) in enumerate(zip(s, choreo.whisker(q, t, s)))])
            w = q["width"] * (1 - 0.75 * s)
            self._strip(c, glow, P, w * 5, mark, 0.30 * op, 1.0, boost=marks)
            self._strip(c, glow, P, w * 1.6, mark, op, 0.35, boost=marks * 1.3)

    def _highlight(self, c, l, t, glow):
        self.marks[l.get("binding")] = (np.array(sample(l["tracks"]["color"], t)), value(l["tracks"]["opacity"], t))

    def _chain(self, c, l, t, glow):
        f, b = self.placed(l, t), self.binding(l["to"], choreo.wall(l, t)).p
        op, col = value(l["tracks"]["opacity"], t), sample(l["tracks"]["color"], t)
        for i, (pos, tan, roll, vis) in enumerate(choreo.eval_chain(l, t, f.p, b)):
            if vis and op > 0.02:
                self.put("Bevel", look_at(pos, pos + tan) * CF((0, 0, 0), axis_angle((0, 0, 1), roll)), l["linkSize"], col, 0, MATERIAL[l["material"]], op, seed=i)

    def _trail(self, c, l, t, glow):
        t0, t1 = max(l["start"], t - l["trail"]), min(t, l["stop"])
        if t1 - t0 < 1e-3:
            return
        ts = np.linspace(t0, t1, max(8, min(80, int((t1 - t0) * 300))))
        A, B = np.array([self.frame(l, x).p for x in ts]), np.array([self.binding(l["to"], choreo.wall(l, x)).p for x in ts])
        q = (t - ts) / l["trail"]
        ws = life(l["widthScale"], q)[:, :1]
        mid = (A + B) / 2
        if l.get("faceCamera"):
            along = np.gradient(mid, axis=0)
            across = np.cross(along, self.cam.p - mid)
            size = np.linalg.norm(across, axis=1, keepdims=True)
            across = np.where(size > 1e-6, across / np.maximum(size, 1e-6), [[0.0, 1.0, 0.0]]) * np.linalg.norm(B - A, axis=1, keepdims=True) / 2
            A, B = mid - across, mid + across
        A, B = mid + (A - mid) * ws, mid + (B - mid) * ws
        m = 4  # a few columns across keep the picture straight on a twisting strip
        g = np.linspace(0, 1, m + 1)
        G = A[:, None] * (1 - g[None, :, None]) + B[:, None] * g[None, :, None]
        Q = np.stack([G[:-1, :-1], G[1:, :-1], G[1:, 1:], G[:-1, 1:]], 2).reshape(-1, 4, 3)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(mid, axis=0), axis=1))])
        u = 1 - s / max(s[-1], 1e-6)
        UU, VV = np.meshgrid(np.clip(u, 0.002, 0.998), np.clip(g, 0.002, 0.998), indexing="ij")
        UV = np.stack([UU, VV], 2)
        UV = np.stack([UV[:-1, :-1], UV[1:, :-1], UV[1:, 1:], UV[:-1, 1:]], 2).reshape(-1, 4, 2)
        col = np.hstack([lin(life(l["color"], q)) * l["brightness"], life(l["opacity"], q)])
        C = np.repeat(col[:, None], m + 1, 1)
        C = np.stack([C[:-1, :-1], C[1:, :-1], C[1:, 1:], C[:-1, 1:]], 2).reshape(-1, 4, 4)
        ready = self.texture(l.get("asset")) is not None
        self._sheet_quads(l["asset"] if ready else "~cross", Q, UV, C, 1.0 if l["blend"] == "additive" else 0.0)

    def _light(self, c, l, t, glow):
        pass  # gathered first, because sprites need it

    def _acting(self, a, t):
        """The pose of a stand-in at a moment: from one pose to the next (`acts`), and jerked by what hits it (`jolts`). Also how far it is shoved."""
        from .curves import EASES, ease
        now, keys = a.get("pose", {}), a.get("acts", [])
        for i, (at, to, *how) in enumerate(keys):
            if t < at:  # an ease belongs to the pose that is reached; it is reached on its time, over at most the last 0.35 s before it
                since = max(keys[i - 1][0] if i else 0.0, at - 0.35)
                if t > since:
                    x = ease(EASES.index(how[0] if how else "ease-in-out"), (t - since) / max(1e-6, at - since))
                    now = {j: [p + (q - p) * x for p, q in zip(now.get(j, (0, 0, 0)), to.get(j, (0, 0, 0)))] for j in {*now, *to}}
                break
            now = to
        shove = np.zeros(3)
        for n, (at, power, way) in enumerate(a.get("jolts", [])):
            d = t - at
            if not 0 <= d < 0.7:
                continue
            swing = min(1.0, d / 0.04) * math.exp(-d / 0.17) * math.cos(d * 9.0) * min(1.4, 0.5 + 0.5 * power)
            side = 1 if n % 2 else -1
            for j, r in (("Waist", (-26, 16 * side, 9 * side)), ("Neck", (-30, -14 * side, 8 * side)), ("LeftShoulder", (24, 0, -34)), ("RightShoulder", (24, 0, 34)), ("LeftElbow", (-22, 0, 0)), ("RightElbow", (-22, 0, 0)), ("LeftHip", (20, 0, -5)), ("RightHip", (-14, 0, 5)), ("LeftKnee", (-18, 0, 0))):
                now = {**now, j: [p + q * swing for p, q in zip(now.get(j, (0, 0, 0)), r)]}
            shove = shove + np.array(way, float) * swing * 1.1 * power
        return {j: CF((0, 0, 0), euler_yxz(r)) for j, r in now.items()}, shove

    # -- the stand-in world ------------------------------------------------------------------------------------------------
    def _joints(self, a, t) -> dict:
        """Where the joints of somebody are at a moment."""
        if a.get("main"):
            return self.character(t)[1]
        from . import motion
        pose, shove = self._acting(a, t)
        for j, (r, amp, hz, ph) in a.get("idle", {}).items():
            pose[j] = pose.get(j, CF()) * CF((0, 0, 0), euler_yxz(np.array(r) * amp * math.sin(2 * math.pi * hz * choreo.own(self.still if not a.get("still") else {"hold": sorted([*self.still["hold"], *a["still"]])}, t) + ph)))
        root = self.binding(a["binding"], t) * CF(a.get("offset", (0, 0, 0)), euler_yxz(a.get("rotation", (0, 0, 0)))) if "binding" in a else CF(a.get("position", (0, 0, 0)), euler_yxz(a.get("rotation", (0, 0, 0))))
        k = a.get("scale", 1.0)
        P = motion.forward(pose)[1]
        return {j: CF(root.at((p.p + (0, 3 if a.get("standing", True) else 0, 0)) * k) + shove, root.r @ p.r) for j, p in P.items()}

    def _actor(self, a, t):
        """A block character. The main one follows the plan's motion layers; the rest hold a pose or ride a binding."""
        if "visible" in a and not a["visible"][0] <= t < a["visible"][1]:
            return
        P = self._joints(a, t)
        if a.get("eaten") and a["eaten"]["at"][0] <= t:
            return self._eaten(a, P, t)
        mark, amount = self.marks.get(a.get("binding", "character" if a.get("main") else None), (None, 0))
        marked = mark is not None and amount > 0.003
        for i, (key, data, cf, size, c, em, mat, skin, paint) in enumerate(self._on(a, P, t)):
            if data is not None:
                key = ("worn", a.get("binding", "character" if a.get("main") else str(a.get("position"))), i, key)
                data = np.hstack([data, np.zeros((len(data), 1)), np.ones((len(data), 3))]).astype(np.float32)
                if key not in self.meshes_gl:
                    self.meshes_gl[key] = self._make(data, True)
                self.meshes_gl[key]["vb"].write(data.tobytes())
            if not marked or amount < (0.5 if paint else 0.995):
                self.put(key, cf, size, c, em, mat, skin=skin)
            if marked and not paint:  # a highlight lies over the lit body, so a fading one gives the body back instead of passing through black
                self.put(key, cf, np.asarray(size, float) + 0.02 if isinstance(key, str) else np.asarray(size, float) * (1.02 if data is None else 1), mark, 0.9 + 1.7 * min(amount, 1.0), 0, min(amount, 1.0) ** 1.5)

    def _eaten(self, a, P, t):
        """Somebody who is coming apart: what is above (or under) a line that wanders over them is gone, and its edge glows."""
        e = a["eaten"]
        (t0, t1), up = e["at"], bool(e.get("up"))
        mid = P["Waist"].p if "Waist" in P else P["Root"].p
        q = min(1.0, (t - t0) / max(1e-3, t1 - t0)) * 6.4 - 3.4  # from below the soles to above the hair
        n = np.array([0.16 * math.sin(9 * t), 1.0 if up else -1.0, 0.16 * math.cos(7 * t)])
        n, edge, hot = n / np.linalg.norm(n), mid + np.array([0, (q if up else -q) * a.get("scale", 1.0), 0]), rgb(e["color"])
        for i, (key, data, f, size, c, em, mat, skin, _) in enumerate(self._on(a, P, t)):
            D = np.array(data if data is not None else people.corners(key[1]) if not isinstance(key, str) else PRIMS[key](), float)[:, :8]
            D[:, :3] = (D[:, :3] * np.broadcast_to(np.asarray(size, float), (3,))) @ f.r.T + f.p
            D[:, 3:6] = D[:, 3:6] @ f.r.T
            D = clipped(D.reshape(-1, 3, 8), n, edge)
            if not len(D):
                continue
            rim = clipped(D.reshape(-1, 3, 8), -n, edge + n * 0.28)
            for j, part in enumerate((D, rim)):
                if len(part):
                    name = ("eaten", a["binding"], i, j)
                    raw = np.hstack([part, np.zeros((len(part), 1)), np.ones((len(part), 3))]).astype(np.float32)
                    if name in self.meshes_gl:
                        for x in self.meshes_gl.pop(name).values():
                            getattr(x, "release", lambda: None)()
                    self.meshes_gl[name] = self._make(raw)
                    self.put(name, CF(), (1, 1, 1), *((c, em, mat, 1.0) if not j else (hot, 2.6, 0, 1.0)), **({"skin": skin} if not j else {}))

    def _on(self, a, P, t):
        """Everything one sees of somebody whose joints stand like P: the body, real clothes and hair if this computer has them, a face, and what Flame draws:
        (key, corners if they follow the bones, frame, size, colour, light, material, picture, is it a face)."""
        k, glow, body, (brought, left) = a.get("scale", 1.0), a.get("glow", 0), avatar.usual(), worn.dressed(a)
        mood = a.get("mood", "calm")
        for q in a.get("moods", []) if a.get("mood") else []:
            if q[0] <= t + 1e-6:
                mood = q[1]
        under = set().union(*(worn.load(x["worn"])["covers"] for x in brought)) if brought else ()
        for j, cf in P.items():
            zone = "head" if j == "Neck" else "torso" if j in ("Waist", "Root") else "arms" if any(x in j for x in ("Shoulder", "Elbow", "Wrist")) else "legs"
            hand = "hands" if "Wrist" in j else "feet" if "Ankle" in j else zone
            em = keyed(glow, t) if not isinstance(glow, dict) else keyed(glow.get(hand, 0), t)
            yield ("people", ("classic", j, json.dumps({"body": body}))), None, cf, (k * 0.93, k, k * 0.93) if j in under else (k, k, k), (1, 1, 1), -em, MATERIAL[a.get("material", "SmoothPlastic")], classic.names(a, j, mood), False  # lit, plus its own light, so a glowing body keeps its shape
        for x in brought:
            yield x["worn"], worn.posed(worn.load(x["worn"]), P, k), CF(), (1, 1, 1), (1, 1, 1), -float(x.get("glow", 0)), MATERIAL[x.get("material", "Fabric")], "worn:" + json.dumps([x["worn"], x.get("color")]), False
        for x in people.pieces({**a, "wears": left}, None, body):
            part = P[x["joint"]] * CF(np.array(x.get("offset", (0, 0, 0))) * k, euler_yxz(x.get("rotation", (0, 0, 0))))
            mat = MATERIAL[x.get("material", "SmoothPlastic")]
            if x.get("paint"):
                yield x["key"], None, part, (k, k, k), rgb(x["color"]), a.get("eyeGlow", 0) if x["eye"] else 0, mat, None, True
            elif "key" in x:
                yield x["key"], None, part, (k * x.get("scale", 1),) * 3, rgb(x["color"]), x.get("glow", 0), mat, "~cloth" if people.folded(x["key"][1]) else None, False
            else:
                yield x.get("shape", "Bevel"), None, part, np.array(x["size"], float) * k, rgb(x["color"]), x.get("glow", 0), mat, None, False

    def _half(self, aid, cf, scale, op):
        """One half of somebody who was cut in two, as they looked at that moment, clothes, hair and all. The game gets the simpler pieces of the asset itself; its burning inside is drawn from there."""
        cut = self.halves[aid]
        if aid not in self.halved:
            made = self.halved[aid] = []
            a = next(a for a in self.cfg["actors"] if a.get("binding") == cut["who"])
            t, n, mid = cut["t"] - 1e-3, np.array(cut["normal"]), np.array(cut["middle"])
            for i, (key, data, f, size, c, em, mat, skin, _) in enumerate(self._on(a, self._joints(a, t), t)):
                D = np.array(data if data is not None else people.corners(key[1]) if not isinstance(key, str) else PRIMS[key](), float)[:, :8]
                D[:, :3] = (D[:, :3] * np.broadcast_to(np.asarray(size, float), (3,))) @ f.r.T + f.p - cut["at"]
                D[:, 3:6] = D[:, 3:6] @ f.r.T
                D = clipped(D.reshape(-1, 3, 8), n, mid)
                if len(D):
                    self.meshes_gl[("half", aid, i)] = self._make(np.hstack([D, np.zeros((len(D), 1)), np.ones((len(D), 3))]).astype(np.float32))
                    made.append((("half", aid, i), c, em, mat, skin))
        for key, c, em, mat, skin in self.halved[aid]:
            self.put(key, cf, scale, c, em, mat, op, skin=skin)

    def _set(self, c, t):
        if "character" in self.cfg:
            a = self.cfg["character"]
            look = a if "colors" in a else {"colors": {"head": "#EDC78C", "arms": "#EDC78C", "hands": "#EDC78C", "torso": "#336B9E", "legs": "#383D4D"}}
            self._actor({**look, "main": True}, t)
        for a in self.cfg.get("actors", []):
            self._actor(a, t)
        for i, p in enumerate(self.cfg.get("props", [])):
            if "visible" in p and not p["visible"][0] <= t < p["visible"][1]:
                continue
            cf = self.binding(p["binding"], t) * CF(p.get("offset", (0, 0, 0)), euler_yxz(p.get("rotation", (0, 0, 0)))) if "binding" in p else CF(p.get("position", (0, 0, 0)), euler_yxz(p.get("rotation", (0, 0, 0))))
            if "sways" in p:
                cf = self._gust(p["sways"], t) * cf
            if "axle" in p:  # a wheel that belongs to a model of the buyer's
                own = CF(p.get("offset", (0, 0, 0)), euler_yxz(p.get("rotation", (0, 0, 0))))
                cf = cf * own.inverse() * CF(p["axle"], euler_yxz((keyed(p.get("spin", 0), t) % 360, keyed(p.get("steer", 0), t), 0))) * CF([-v for v in p["axle"]]) * own
            elif "spin" in p:  # a wheel: it turns about its own axle
                cf = cf * CF((0, 0, 0), euler_yxz((keyed(p["spin"], t) % 360, 0, 0)))
            broken = self.wrecked.get(p.get("binding"))
            if broken:
                self._wrecks(p, broken[0], cf, broken[1])
                continue
            if self.built.get(p.get("asset"), {}).get("kind") == "model":
                self._model(p, cf, t)
                continue
            mat, em = MATERIAL[p.get("material", "SmoothPlastic")], keyed(p.get("glow", 0), t)
            col = rgb(p["color"]) if "color" in p else None
            if p.get("asset") and (m := self.mesh(p["asset"])):
                self._mesh(c, m, cf, p.get("scale", 1), col, em, 1.0, p["asset"], mat, p.get("skin"))
                if (self.set.get("floor") or {}).get("kind") in ("asphalt", "concrete"):
                    if (p["asset"], "box") not in self.built_boxes:
                        V = np.vstack([np.asarray(x["vertices"], float) for x in m["parts"].values() if len(x["vertices"])])
                        self.built_boxes[p["asset"], "box"] = (V.min(0), V.max(0))
                    self._stands(*(v * np.broadcast_to(p.get("scale", 1), 3) for v in self.built_boxes[p["asset"], "box"]), cf)
            else:
                self.put(p.get("shape", "Block"), cf, p.get("size", (1, 1, 1)), col if col is not None else (0.5, 0.5, 0.55), em, mat, seed=i)

    def _gust(self, q, t) -> CF:
        """A palm of the preview's street in the wind and in the blasts of `set["gusts"]`: `q` = its foot, how much it leans there, and for a leaf also the crown it hangs on and how much it gives way."""
        foot, out = np.array(q[:3], float), CF()
        lean = np.array([0.012 * math.sin(1.25 * t + foot[2]), 0, 0.009 * math.sin(0.93 * t + foot[2] * 1.7)])
        for g in self.set.get("gusts", ()):
            d = (foot - g["from"]) * (1, 0, 1)
            far = max(float(np.linalg.norm(d)), 1.0)
            a = t - g["at"] - far / 420
            if 0 < a < 6:
                lean = lean + d / far * min(0.95, 0.95 * g["power"] * min(1.0, g["reach"] / far) ** 1.3) * min(1.0, a / 0.13) * math.exp(-0.85 * a) * math.cos(4.6 * max(0.0, a - 0.13))
        for spot, much in ((foot, q[3]), *(((np.array(q[4:7], float), q[7]),) if len(q) > 7 else ())):
            v = lean * much
            k = float(np.linalg.norm(v))
            if k > 1e-6:
                x, z = v[2] / k, -v[0] / k  # about the level axis across the wind
                c, s = math.cos(k), math.sin(k)
                R = np.array([[c + x * x * (1 - c), -z * s, x * z * (1 - c)], [z * s, c, -x * s], [x * z * (1 - c), x * s, c + z * z * (1 - c)]])
                out = out * CF(spot, R) * CF(-spot)
        return out

    # -- a frame -------------------------------------------------------------------------------------------------------------
    def common(self, name, vp, clip=(0, 0, 0, -1e9)):
        p, u = self.p[name], self.u
        for k, v in {**u, "u_vp": vp, "u_clip": clip}.items():
            if k in p:
                p[k].write(np.asarray(v, "f4").T.tobytes() if np.ndim(v) == 2 and np.shape(v) == (4, 4) else np.asarray(v, "i4" if k in ("u_nl", "u_lampAt") else "f4").tobytes())
        if "u_shadow" in p:
            self.sh_tex.use(15)
            p["u_shadow"].value = 15
        return p

    def uni(self, p, **kv):
        for k, v in kv.items():
            if k in p:
                p[k].value = v if np.ndim(v) == 0 else tuple(np.asarray(v, float).ravel().tolist()) if np.ndim(v) == 1 else [tuple(map(float, r)) for r in v]

    def draw(self, t: float, w=1280, h=720, view="cinematic") -> np.ndarray:
        c, gl, S = self.ctx, self.gl, self.set
        self._targets(w, h)
        W, H = self.res
        cam, fov = self.camera(t, view)
        self.now, self.built_boxes = t, self.__dict__.get("built_boxes", {})
        self.cam, self.focal = cam, H / 2 / math.tan(math.radians(fov) / 2)
        self.under = []
        self.batch, self.sprites, self.sheets, self.lights, self.marks, self.waters, self.lenses = ({}, {}), [], [], [], {}, [], []
        key, fill, rim, sk = S.get("key", {}), S.get("fill", {}), S.get("rim", {}), S.get("sky", {})
        kc = lin(rgb(key.get("color", "#FFFFFF"))) * keyed(key.get("strength", 1), t)
        fu, fd = lin(rgb(fill.get("sky", "#404858"))) * keyed(fill.get("strength", 1), t), lin(rgb(fill.get("ground", "#181818"))) * keyed(fill.get("strength", 1), t)
        self.amb = kc * 0.45 + (fu + fd) / 2
        mode = "cinematic" if view == "cinematic" else "gameplay"
        live = [(l, choreo.own(l, t)) for l in self.plan["layers"] if choreo.alive(l, t) and not (l.get("modes") and mode not in l["modes"])]
        scene, t = t, choreo.own(self.still, t)  # the world itself may stand still too
        post = {"brightness": 0.0, "contrast": 0.0, "saturation": 0.0, "tint": np.ones(3), "zoom": 0.0, "split": 0.0, "exposure": 1.0, "at": None}
        for l, t in live:
            if l["kind"] == "light":
                r, b = value(l["tracks"]["range"], t), value(l["tracks"]["brightness"], t)
                if r > 0.05 and b > 0.002:
                    self.lights.append((self.placed(l, t).p, r * 1.0, lin(sample(l["tracks"]["color"], t)) * b, b > 0.25 and l.get("shadows", False)))
            elif l["kind"] == "post":
                for k in ("brightness", "contrast", "saturation"):
                    post[k] += value(l["tracks"][k], t)
                post["tint"] = post["tint"] * np.array(sample(l["tracks"]["tint"], t))
                z = value(l["tracks"]["zoom"], t)
                post["zoom"], post["split"], post["exposure"] = post["zoom"] + z, post["split"] + value(l["tracks"]["split"], t), post["exposure"] * value(l["tracks"]["exposure"], t)
                if z > 0.0005 and l.get("binding"):
                    post["at"] = self.placed(l, t).p
            elif l["kind"] == "highlight":
                self._highlight(None, l, t, None)
        t = choreo.own(self.still, scene)
        for q in S.get("lamps", []):
            self.lights.append((np.array(q["at"], float), q["range"], lin(rgb(q["color"])) * keyed(q["strength"], t), False))
        self.lights = sorted(self.lights, key=lambda q: -float(q[2].max()) * q[1])[:16]
        post["saturation"] = max(-1.0, min(1.0, post["saturation"]))  # as in Roblox: grey twice is still grey
        self.wrecked = {l["binding"]: (l, u) for l, u in live if l["kind"] == "wreck"}
        self._set(None, scene)
        for l, self.now in live:
            fn = getattr(self, "_" + l["kind"], None)
            if fn and l["kind"] not in ("light", "post", "highlight", "camera", "pose", "reach", "path", "spring"):
                fn(None, l, self.now, None)
        near, far = 0.3, S.get("far", 2500.0)
        f = 1 / math.tan(math.radians(fov) / 2)
        proj = np.array([[f * H / W, 0, 0, 0], [0, f, 0, 0], [0, 0, (far + near) / (near - far), 2 * far * near / (near - far)], [0, 0, -1, 0]])
        look = np.eye(4)
        look[:3, :3], look[:3, 3] = cam.r.T, -cam.r.T @ cam.p
        vp = proj @ look
        moon = sk.get("moon", {})
        lp = np.zeros((16, 4))
        lc = np.zeros((16, 4))
        for i, (p, r, col, _) in enumerate(self.lights):
            lp[i], lc[i, :3] = (*p, r), col
        L = lambda d, k, dflt="#000000": lin(rgb(d.get(k, dflt)))
        self.u = {"u_eye": cam.p, "u_time": t, "u_keyDir": unit(key.get("dir", (0.4, 0.9, 0.3))), "u_keyCol": kc, "u_fillUp": fu, "u_fillDown": fd, "u_rimDir": unit(rim.get("dir", (0, 0.4, -1))), "u_rimCol": lin(rgb(rim.get("color", "#000000"))) * keyed(rim.get("strength", 1), t),
                  "u_fogCol": L(S.get("fog", {}), "color"), "u_fog": S.get("fog", {}).get("density", 0.0), "u_env": S.get("env", 0.6), "u_nl": len(self.lights), "u_lampAt": -1, "u_lp": lp, "u_lc": lc,
                  "u_skyTop": L(sk, "top"), "u_skyHor": L(sk, "horizon"), "u_skyGround": L(sk, "ground"), "u_moonDir": unit(moon.get("dir", (0, 0.4, -1))), "u_moonCol": L(moon, "color", "#DDE6FF") * moon.get("brightness", 1.2), "u_moonGlow": L(moon, "glow", "#3355AA"),
                  "u_moonSize": math.tan(math.radians(moon.get("size", 0) / 2)), "u_stars": sk.get("stars", 0.0), "u_clouds": sk.get("clouds", {}).get("cover", 0.0), "u_cloudCol": L(sk.get("clouds", {}), "color"), "u_cloudLit": L(sk.get("clouds", {}), "light"),
                  "u_cloudT": t * sk.get("clouds", {}).get("speed", 0.02), "u_cloudScale": sk.get("clouds", {}).get("scale", 1.0), "u_horizonGlow": sk.get("glow", 0.0), "u_moonRim": moon.get("rim", 0.0), "u_moonHeat": moon.get("heat", 0.0), "u_painted": 1.0 if sk.get("style") == "painted" else 0.0, "u_shadowOn": 0.0, "u_beyond": float(key.get("beyond", 1.0)), "u_lift": float(key.get("lift", 0.0)), "u_least": float(key.get("least", 0.0)), "u_day": S.get("day", 1.0), "u_shadowVP": np.eye(4)}
        self.sh_fbo.viewport = (0, 0, 2048, 2048 + 1364)
        self.sh_fbo.use()
        self.sh_fbo.clear(depth=1.0)
        self._shadow(key, S)
        self._lamp_shadow()
        water, floor = S.get("water"), S.get("floor")
        y0 = (water or floor or {}).get("y", 0.0)
        refl = (water or floor or {}).get("reflect", 0.0)
        c.enable(gl.DEPTH_TEST)
        self.mfbo.use()
        self.mfbo.clear(0, 0, 0, 0, 1)
        if refl > 0:
            m = np.diag([1.0, -1, 1, 1])
            m[1, 3] = 2 * y0
            self._world(vp @ m, (0, 1, 0, y0 + 0.02), t, None, mirrored=True)
            self.mirror.build_mipmaps()
        self.ms.use()
        self.ms.clear(0, 0, 0, 0, 1)
        self._world(vp, (0, 0, 0, -1e9), t, (water, floor, y0, refl), near=near, far=far)
        return self._post(post, S, t, vp)

    def _shadow(self, key, S):
        if not key.get("shadow"):
            return
        d, at, r = unit(key.get("dir", (0.4, 0.9, 0.3))), np.array(key.get("center", (0, 0, 0)), float), key.get("radius", 40)
        if key.get("follow"):  # the shadows are where the camera looks, however long the street is; in steps, so that their edges stand still
            look = -self.cam.r[:, 2]
            at = np.round((self.cam.p * (1, 0, 1) + unit((look[0], 0, look[2])) * r * 0.72) / 8) * 8
        cf = look_at(at + d * r * 2, at)
        M = np.eye(4)
        M[:3, :3], M[:3, 3] = cf.r.T, -cf.r.T @ cf.p
        O = np.diag([1 / r, 1 / r, -1 / (2 * r), 1.0])
        O[2, 3] = -1.0
        VP = O @ M
        self.u |= {"u_shadowVP": VP}
        c = self.ctx
        c.enable(self.gl.DEPTH_TEST)
        self.sh_fbo.use()
        self.sh_fbo.viewport = (0, 0, 2048, 2048)
        self._casts(VP)
        self.u |= {"u_shadowOn": 1.0}

    def _casts(self, VP, fill=True):
        self.common("shadow", VP)
        for (k, skin, _), (rows, extra, _p) in self.batch[0].items():
            v = self.vao(k)
            if v and rows[0][16] <= 0:
                if fill:
                    self._instances(v, rows)
                v["shadow"].render(instances=len(rows))

    def _lamp_shadow(self):
        """A flash, a blast, a fire that is marked `shadows`: the strongest of them throws the shadows of everything round it, as a PointLight with Shadows does in the game. Six pictures of 90 degrees."""
        at = next((i for i, q in enumerate(self.lights) if q[3]), None)
        if at is None:
            return
        p, far = self.lights[at][:2]
        near = 0.25
        self.ctx.enable(self.gl.DEPTH_TEST)
        self.sh_fbo.use()
        for side in range(6):
            k, s = side // 2, 1.0 if side % 2 == 0 else -1.0
            a, b = ((2, 1), (0, 2), (0, 1))[k]
            M = np.zeros((4, 4))
            M[0, a], M[1, b], M[2, k], M[3, k] = 1, 1, s * (far + near) / (far - near), s
            M[2, 3] = -2 * far * near / (far - near)
            T = np.eye(4)
            T[:3, 3] = -np.asarray(p, float)
            self.sh_fbo.viewport = (side % 3 * 682, 2048 + side // 3 * 682, 682, 682)
            self._casts(M @ T)
        self.u |= {"u_lampAt": at}

    def _instances(self, v, rows):
        if v.get("filled"):  # it never moves, so it stays on the card
            return
        a = np.array(rows, np.float32)
        if a.nbytes > v["ib"].size:
            v["ib"].orphan(a.nbytes * 2)
        v["ib"].write(a.tobytes())

    def _meshes(self, items, vp, clip, solid=False):
        items = list(items)
        ps = {"mesh": self.common("mesh", vp, clip), **({"real": self.common("real", vp, clip)} if any("real" in q[1][1] for q in items) else {}), **({"solid": self.common("solid", vp)} if solid else {})}
        for (k, skin, _), (rows, extra, _p) in items:
            v = self.vao(k)
            if not v:
                continue
            way = "solid" if solid and not skin and "real" not in extra and rows[0][17] not in (GRASS, FROND) else "mesh"
            p = ps[way]
            tx = self.gltex(skin) if skin else None
            if not extra.get("real"):
                (tx or self.blank).use(0)
            pu, re_ = extra.get("pulse"), extra.get("real")
            if re_:
                way, p = "real", ps["real"]
                for i, (name, blank) in enumerate(zip(re_[1:4], ((255, 255, 255, 255), (255, 255, 255, 255), (128, 128, 255, 255)))):
                    (self._supplied(re_[0], name) if name else self._one_colour(blank)).use((0, 5, 6)[i])
                tx = True if re_[1] else None
                self.uni(p, u_shine=5, u_bumps=6, u_real=(re_[4], re_[5], 1.0 if re_[3] else 0.0, float(re_[6])), u_emits=tuple(re_[7:10]))
            self.uni(p, u_ink=self.set.get("ink", 0.0), u_dark=self.set.get("windows", 0.0), u_skin=0, u_hasSkin=1 if tx else 0, u_scroll=extra.get("scroll", (0.0, 0.0)), u_cell=extra.get("cell", (0.0, 0.0, 0.0)), u_pulseOn=1.0 if pu and pu[2] > 0.001 else 0.0, u_pulse=(*pu, 0.0) if pu else (0, 1, 0, 0), u_pulseCol=extra.get("pulseColor", (0, 0, 0)),
                     u_edgeCol=extra.get("edge", (0, 0, 0, 0, 0.1))[:4], u_edgeW=extra.get("edge", (0, 0, 0, 0, 0.1))[4], u_hot=extra.get("hot", (0, 0, 0)))
            self._instances(v, rows)
            v["solid" if way == "solid" else "main"].render(instances=len(rows))

    def _world(self, vp, clip, t, ground, mirrored=False, near=0.3, far=2500.0):
        c, gl = self.ctx, self.gl
        c.disable(gl.BLEND)
        c.depth_func = "<="
        self.sky_vp = vp
        self._sky(vp)
        if not mirrored:
            self._depths(vp)
        self._meshes(self.batch[0].items(), vp, clip, not mirrored)
        for s in self.sheets:
            if not s[0].get("glass"):
                self._sheet(s, vp, clip)
        for q in self.waters:
            self._water(q, vp, clip)
        if ground:
            self._ground(vp, t, *ground)
        src = self.mirror_depth
        if not mirrored:
            c.copy_framebuffer(self.one, self.ms)
            self._focus(t, near, far)
            self.ms.use()
            src = self.depth
        c.enable(gl.BLEND)
        c.blend_func = gl.ONE, gl.ONE_MINUS_SRC_ALPHA
        c.fbo.depth_mask = False
        if not mirrored:
            self._air(vp, near, far)
        order = sorted(self.batch[1].items(), key=lambda q: -float(np.linalg.norm(q[1][2] - self.cam.p)))
        self._meshes(order, vp, clip)
        for s in self.sheets:
            if s[0].get("glass"):
                self._sheet(s, vp, clip)
        if self.sprites:
            self._sprites(vp, clip, src, mirrored, near, far)
        c.fbo.depth_mask = True
        c.disable(gl.BLEND)

    def _depths(self, vp):
        """How far away everything solid is, before anything is painted: then what stands behind something else is not painted for nothing. In a room full of things
        this halves the time a picture takes and changes nothing in it."""
        todo = [(k, rows) for (k, skin, _), (rows, extra, _p) in self.batch[0].items() if not skin and extra.get("seen", True) and rows[0][17] not in (GRASS, FROND)]
        if len(todo) < 12:
            return
        c = self.ctx
        self.common("shadow", vp)
        c.fbo.color_mask = False, False, False, False
        c.enable_direct(0x8037)  # GL_POLYGON_OFFSET_FILL: a hair further back, so that the painted surface always wins
        c.polygon_offset = 1.0, 2.0
        for k, rows in todo:
            v = self.vao(k)
            if v:
                self._instances(v, rows)
                v["shadow"].render(instances=len(rows))
        c.polygon_offset = 0.0, 0.0
        c.disable_direct(0x8037)
        c.fbo.color_mask = True, True, True, True

    def _focus(self, t, near, far):
        """The lens is sharp at one distance and what stands in front of it or behind it is out of focus: set["focus"] = [[second, a place or a distance, how much, how deep the sharp part is]]. Fire and smoke are drawn over it and stay sharp."""
        now = [q for q in self.set.get("focus", []) if q[0] <= t + 1e-6]
        if not now or now[-1][2] <= 0.01:
            return
        _, what, much, deep = now[-1]
        far_ = float(what) if isinstance(what, (int, float)) else max(0.5, float(np.dot(np.asarray(what, float) - self.cam.p, -self.cam.r[:, 2])))
        c, gl, (W, H) = self.ctx, self.gl, self.res
        if self.soft_fbo is None or self.soft.size != (W // 2, H // 2):
            self.soft = c.texture((W // 2, H // 2), 4, dtype="f2")
            self.soft_fbo = c.framebuffer([self.soft])
        c.disable(gl.DEPTH_TEST)
        self.soft_fbo.use()
        self.hdr.build_mipmaps(max_level=2)  # the points of a disc lie some pixels apart: each takes what is round it, or lamps become grids of dots
        self.hdr.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
        self.hdr.use(0)
        self.depth.use(1)
        px = H / 720 * 0.5
        self.uni(self.p["focus"], u_src=0, u_depth=1, u_px=(2 / W, 2 / H), u_nf=(near, far), u_lens=(far_, float(deep) if deep is not None else 0.3 * far_, 30 * px, 26 * px * much))
        self.full["focus"].render()
        self.hdr.filter = (gl.LINEAR, gl.LINEAR)
        self.ms.use()
        c.enable(gl.BLEND)
        c.blend_func = gl.ONE, gl.ONE_MINUS_SRC_ALPHA
        self.soft.use(0)
        self.uni(self.p["focused"], u_src=0)
        self.full["focused"].render()
        c.enable(gl.DEPTH_TEST)

    def _air(self, vp, near, far):
        """Dark lines round whatever stands in front of something, and beams of light through the haze: set["lines"] and set["beams"]."""
        c, L, B = self.ctx, self.set.get("lines"), self.set.get("beams")
        if not L and not B:
            return
        c.disable(self.gl.DEPTH_TEST)
        self.depth.use(0)
        if L:
            self.uni(self.p["line"], u_depth=0, u_px=(1 / self.res[0], 1 / self.res[1]), u_nf=(near, far), u_wide=L.get("width", 1.0) * self.res[1] / 720, u_dark=L.get("dark", 0.8), u_far=L.get("far", 70.0), u_line=lin(rgb(L.get("color", "#05060A"))))
            self.full["line"].render()
        if B:
            p = self.common("shaft", vp)
            self.depth.use(0)
            p["u_ivp"].write(np.linalg.inv(vp).astype("f4").T.tobytes())
            self.uni(p, u_depth=0, u_nf=(near, far), u_reach=B.get("reach", 90.0), u_power=B.get("power", 1.0), u_low=B.get("low", 0.0), u_beam=lin(rgb(B.get("color", "#9FB8FF"))))
            self.full["shaft"].render()
        c.enable(self.gl.DEPTH_TEST)

    def _sky(self, vp):
        """What stands behind everything."""
        c, p = self.ctx, self.common("sky", vp)
        p["u_ivp"].write(np.linalg.inv(vp).astype("f4").T.tobytes())
        c.fbo.depth_mask = False
        self.full["sky"].render()
        c.fbo.depth_mask = True

    def _sheet(self, s, vp, clip):
        l, me, wear, op, n, m, data, t = s
        c, tr = self.ctx, l["tracks"]
        if (n, m) not in self.grids:
            i, j = np.meshgrid(np.arange(n), np.arange(m), indexing="ij")
            a = (i * (m + 1) + j).ravel()
            ix = np.stack([a, a + m + 1, a + m + 2, a, a + m + 2, a + 1], 1).astype("i4")
            vb = c.buffer(reserve=(n + 1) * (m + 1) * 36, dynamic=True)
            self.grids[(n, m)] = (vb, c.vertex_array(self.p["surf"], [(vb, "3f 3f 2f 1f", "in_pos", "in_nrm", "in_uv", "in_strain")], c.buffer(ix.tobytes())))
        vb, vao = self.grids[(n, m)]
        vb.write(data.tobytes())
        p = self.common("surf", vp, clip)
        (self.gltex(l["asset"]) or self.blank).use(0)
        acc = self.gltex(l["accent"]) if l.get("accent") else None
        (acc or self.blank).use(1)
        sm = l["seams"]
        edge = 0.0
        if me is not None:
            age = t - l["patches"][me]["release"]
            edge = max(0.0, 1 - age / sm["edgeSeconds"]) * min(1.0, age / 0.05) + 0.12
        reach = [1.0] * 14
        if l["patches"]:
            k = ("reach", l["id"])
            if k not in self.tex:
                U, V = np.meshgrid(np.linspace(0, 1, 121), np.linspace(0, 1, 121), indexing="ij")
                self.tex[k] = [max(1e-3, float(d.max())) for d in choreo.seam_distance(l, U, V)]
            reach = self.tex[k]
        seeds = [(*q["at"], r, 0.0) for q, r in zip(l["patches"], reach)]
        self.uni(p, u_paint=0, u_accent=1, u_hasAccent=1 if acc else 0, u_np=len(l["patches"]), u_me=-1 if me is None else me, u_seed=seeds + [(0, 0, 0, 0)] * (14 - len(seeds)), u_stretch=sm["stretch"], u_rough=sm["roughness"],
                 u_col=sample(tr["color"], t), u_accCol=sample(tr["accentColor"], t), u_rimC=sample(tr["rimColor"], t), u_edgeCol=lin(sm["edgeColor"]), u_accB=value(tr["accentBrightness"], t), u_bright=l["brightness"] * value(tr["opacity"], t), u_flow=value(tr["flow"], t),
                 u_rimW=l["rimWidth"], u_op=op * (value(tr["opacity"], t) if l.get("glass") else 1), u_glass=l.get("glass", 0), u_fold=value(tr["foldGlow"], t), u_burn=value(tr["burn"], t), u_burnC=sample(tr["burnColor"], t), u_burnAt=l.get("burnFrom", (0.5, 0.5)), u_wear=wear, u_edge=edge, u_tension=value(tr["tension"], t), u_accT=l["accentTiles"])
        p["u_phase"].write(np.array(sm["phases"], "f4").tobytes())
        vao.render()

    def _ground(self, vp, t, water, floor, y0, refl):
        c = self.ctx
        self.mirror.use(2)
        if water:
            if "sea" not in self.grids:
                n = 260
                g = np.linspace(-1, 1, n + 1)
                X, Z = np.meshgrid(g, g, indexing="ij")
                X, Z = np.sign(X) * np.abs(X) ** 1.35, np.sign(Z) * np.abs(Z) ** 1.35
                i, j = np.meshgrid(np.arange(n), np.arange(n), indexing="ij")
                a = (i * (n + 1) + j).ravel()
                ix = np.stack([a, a + n + 2, a + n + 1, a, a + 1, a + n + 2], 1).astype("i4")
                self.grids["sea"] = c.vertex_array(self.p["sea"], [(c.buffer(np.stack([X, Z], 2).astype("f4").tobytes()), "2f", "in_p")], c.buffer(ix.tobytes()))
            p = self.common("sea", vp)
            rings, ring2, bumps = [], [], []
            for r in water.get("rings", []):
                age = t - r["from"]
                if 0 <= age < r.get("seconds", 3) and len(rings) < 24:
                    q = age / r.get("seconds", 3)
                    rings.append((*r["at"], r.get("radius", 1) + r.get("grow", 4) * (1 - math.exp(-age * r.get("slow", 0.6))) / r.get("slow", 0.6), r.get("strength", 1) * min(1, age / 0.12) * (1 - q) ** 1.2))
                    ring2.append((0, r.get("width", 1.5), r.get("fill", 0.6), r.get("squash", 1.0)))
            for b in water.get("bumps", []):
                bumps.append((*b["at"], keyed(b["height"], t), b.get("width", 6)))
            pad = lambda a, k: (a + [(0, 0, 0, 1)] * k)[:k]
            self.uni(p, u_wave=water_waves(water), u_y=y0, u_center=water.get("center", (0, 0)), u_waveT=t + water.get("phase", 0), u_deep=lin(rgb(water["deep"])), u_mid=lin(rgb(water["mid"])), u_light=lin(rgb(water["light"])), u_foamCol=lin(rgb(water.get("foam", "#CFEFFF"))),
                     u_mirror=2, u_res=self.res, u_ring=pad(rings, 24), u_ring2=pad(ring2, 24), u_nr=len(rings), u_reflect=refl, u_bump=pad(bumps, 8), u_brush=water.get("brush", 0.0), u_glowCol=lin(rgb(water.get("glow", water["light"]))), u_glowAt=pad([(*g["at"], g.get("radius", 20), keyed(g["strength"], t)) for g in water.get("glows", [])], 8)[:8],
                     u_swell=(self._swells(water, t) + [(0, 0, -1e4, 0)] * 12)[:12])
            self.grids["sea"].render()
        elif floor and floor.get("kind") != "none":
            p = self.common("ground", vp)
            self.uni(p, u_y=y0, u_ext=floor.get("extent", 900.0), u_mirror=2, u_res=self.res, u_kind={"mirror": 0, "tiles": 1, "matte": 2, "studs": 3, "asphalt": 4, "concrete": 5}[floor["kind"]], u_a=rgb(floor["color"]), u_b=rgb(floor.get("color2", floor["color"])), u_tile=floor.get("tile", 4.0), u_reflect=refl, u_gloss=floor.get("gloss", 0.5), u_blur=floor.get("blur", 0.012), u_spill=floor.get("spill", 1.0) if refl > 0 else 0.0, u_hole=([(*h["at"], keyed(h["radius"], t)) for h in floor.get("holes", [])] + [(0, 0, 0)] * 4)[:4], **self._rifts(floor, t))
            U, D = np.zeros((16, 4)), np.zeros((16, 4))
            low = sorted((q for q in self.under if q[0][1] - q[1][1] - y0 < 3.0 and max(q[1][0], q[1][2]) > 0.25), key=lambda q: -q[1][0] * q[1][2])[:16]
            for i, (at, half, R, own) in enumerate(low):  # its longest side on the ground is the way it lies
                k = max(range(3), key=lambda j: own[j] * math.hypot(R[0, j], R[2, j]))
                dx, dz = unit((R[0, k], R[2, k], 0))[:2]
                long = own[k] * math.hypot(R[0, k], R[2, k])
                wide = max(own[j] * abs(R[0, j] * dz - R[2, j] * dx) for j in range(3) if j != k)
                gap = max(0.0, at[1] - half[1] - y0)
                U[i], D[i] = (at[0], at[2], wide * 0.94, long * 0.96), (dz, dx, 0.86 * math.exp(-gap * 0.55), 0.22 + min(1.6, 0.16 * min(wide, long)) + 0.6 * gap)
            self.uni(p, u_under=U, u_underT=D)
            self.vg.render()

    def _swells(self, water, t) -> list:
        """Ripple waves with real height that travel outward and die."""
        out = []
        for s in water.get("swells", []):
            for i in range(int(s.get("count", 3))):
                age = t - s["from"] - i * s.get("every", 0.28)
                q = age / s.get("seconds", 3.0)
                if 0 < q < 1:
                    out.append((*s["at"], s.get("radius", 1.0) + s.get("speed", 14) * age, s.get("height", 1.0) * 0.8 ** i * min(1, age / 0.18) * (1 - q) ** 1.5))
        return sorted(out, key=lambda r: -abs(r[3]))[:12]

    def _liquid(self, c, l, t, glow):
        """One moment of a simulated splash. Between baked moments every point keeps the speed the solver gave it."""
        D, tr = self.liquid(l["asset"]), l["tracks"]
        if D is None or value(tr["opacity"], t) < 0.01:
            return
        x = value(tr["time"], t) * D["fps"]
        i = int(math.floor(x + 1e-6))
        if 0 <= i < len(D["frames"]):
            self.waters.append((l, D, i, (x - i) / D["fps"], t))
        q, at, k = D["drops"], self.placed(l, t), l.get("size", 1.0)
        if len(q):
            age = x / D["fps"] - q[:, 0]
            m = (age > 0) & (age < q[:, 1])
            if m.any():
                m &= bool(D.get("thick")) | ((np.arange(len(q)) * 0.6180339887) % 1 < 0.55)  # thinner than the solver's own spray, and of very different sizes
                a, q, mixed = age[m][:, None], q[m], ((np.arange(len(q)) * 0.754877666) % 1)[m][:, None]
                g = np.array([0, -D["gravity"], 0])
                P, v = at.p + (q[:, 2:5] + q[:, 5:8] * a + g * a * a / 2) * k @ at.r.T, (q[:, 5:8] + g * a) * k @ at.r.T
                sp = np.linalg.norm(v, axis=1, keepdims=True)
                d = v / np.maximum(sp, 1e-6)
                N = np.cross(d, self.cam.p - P)
                N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
                s = q[:, 8:9] * k * (1.0 if D.get("thick") else 0.22 + 0.95 * mixed ** 5) * np.minimum(1, 3 * (1 - a / q[:, 1:2]))
                if D.get("thick"):  # one that flies past the camera is not a plate
                    s = np.minimum(s, 0.005 * np.linalg.norm(self.cam.p - P, axis=1, keepdims=True))
                L = d * np.minimum(s * 0.9 + sp * 0.008, s * 7)
                Q = np.stack([P - L - N * s, P - L + N * s, P + L + N * s, P + L - N * s], 1)
                col = lin(sample(tr["foamColor"], t)) * 0.9 + lin(sample(tr["glowColor"], t)) * 0.25
                self._sheet_quads("~drop", Q, np.broadcast_to(np.array([(0, 1), (0, 0), (1, 0), (1, 1)], float), (len(Q), 4, 2)), np.tile([*col, value(tr["opacity"], t)], (len(Q), 1)), 0.0)

    def _volume(self, c, l, t, glow):
        """A cloud: every piece a picture of simulated smoke with its bright side to the light, plus the light that stands in it."""
        k = ("born", l["id"])
        laid = self.tex.setdefault(k, {})

        def frame(b):
            b = round(float(b), 6)
            if b not in laid:
                laid[b] = self.frame(l, b)
            return laid[b]
        places = []
        for a in l["lamps"]:
            f = self.binding(a["binding"] or self.plan.get("anchor"), choreo.wall(l, t)) * CF(a["offset"])
            D = f.r @ np.array(a["toward"])
            if a.get("to"):
                D = unit(self.binding(a["to"], choreo.wall(l, t)).p - f.p)
            places.append((f.p, D))
        q = volume.pieces(l, t, frame if l["mode"] == "trail" else (lambda b: self.placed(l, t)) if l["mode"] == "fog" else (lambda b: self.start_frames[l["id"]]), self.cam.p, places)
        if q is None:
            return
        keep = q["op"] > 0.004
        if not keep.any():
            return
        q = {k: v[keep] for k, v in q.items()}
        S = self.set.get("key", {})
        e = volume.lit(l, t, q, self.cam.p, (self.cam.r[:, 0], self.cam.r[:, 1]), unit(S.get("dir", (0.4, 0.9, 0.3))), places)
        P, axis, size = q["P"], e["axis"], q["size"][:, None]
        side = np.cross(axis, self.cam.r[:, 2])
        A, B, W = P - axis * size / 2, P + axis * size / 2, side * size / 2
        Q = np.stack([A + W, A - W, B - W, B + W], 1)
        col, row, n = q["cell"] % volume.CELLS, q["cell"] // volume.CELLS, volume.CELLS
        UV = np.stack([np.stack([(col + u) / n, (row + v) / n], 1) for u, v in ((0.01, 0.01), (0.01, 0.99), (0.99, 0.99), (0.99, 0.01))], 1)
        tint, dark = lin(sample(l["tracks"]["color"], t)), lin(np.array(l["shade"]))
        env = (self.lit(P) + 0.5 * lin(rgb(S.get("color", "#FFFFFF"))) * keyed(S.get("strength", 1), t)) * l["sunlit"] + (1 - l["sunlit"])  # smoke takes the light of the sun from all sides, a card only what faces it
        C = np.zeros((len(P), 4, 4))
        C[..., 3] = q["op"][:, None]
        for i, (L, _) in enumerate(e["ends"]):
            C[:, 2 * i:2 * i + 2, :3] = ((dark + (1 - dark) * np.minimum(L, 1)[:, None]) * np.maximum(L, 1)[:, None] * tint * env)[:, None]
        C[..., 3] *= l["body"]
        self._sheet_quads(l["asset"], Q, UV, C, 0.0)
        G = np.stack([g for _, g in e["ends"]], 1)
        most = np.maximum(G.max((1, 2)), 1e-6)[:, None, None]
        G, shines = lin(G / most) * most, most[:, 0, 0] > 0.01
        if shines.any():  # light in the smoke is added over it: one more picture of the same piece
            C2 = np.zeros((int(shines.sum()), 4, 4))
            C2[:, 0:2, :3], C2[:, 2:4, :3] = G[shines, 0][:, None], G[shines, 1][:, None]
            C2[..., 3] = q["op"][shines][:, None]
            self._sheet_quads(l["asset"], Q[shines], UV[shines], C2, 1.0, 0.05)

    def _water(self, q, vp, clip):
        l, D, i, dt, t = q
        k, c, tr = ("liquid", l["id"], i), self.ctx, l["tracks"]
        if k not in self.meshes_gl:
            for old in [x for x in self.meshes_gl if x[0] == "liquid" and x[1] == l["id"]]:  # one moment at a time is enough
                for b in self.meshes_gl.pop(old)[1:]:
                    b.release()
            V, T = D["frames"][i]
            if D["own"]:  # of size 1: it gets its size and its turn here
                r = self.placed(l, t).r.T.astype(np.float32)
                V = np.hstack([V[:, :3] @ r * l["size"], V[:, 3:6] @ r, V[:, 6:9] @ r * l["size"], V[:, 9:]]).astype(np.float32)
            if l.get("facets") == "cubes" and len(T):
                from .game import cubes
                q, n, w, T = cubes(V[:, :3].astype(float), T, V[T][:, :, 6:10].astype(float), cube(l["size"]))
                V = np.hstack([q, n, w]).astype(np.float32)
            vb, ib = c.buffer(V.astype("f4").tobytes()), c.buffer(T.astype("i4").tobytes())
            self.meshes_gl[k] = (c.vertex_array(self.p["liquid"], [(vb, "3f 3f 3f 1f", "in_pos", "in_nrm", "in_vel", "in_foam")], ib), vb, ib)
        at = self.placed(l, t).p
        S = np.eye(4)
        S[:3, 3] = at
        p = self.common("liquid", vp @ S, (*clip[:3], clip[3] - float(np.dot(clip[:3], at))))
        p["u_eye"].value = tuple(map(float, self.cam.p - at))
        lp = np.array(self.u["u_lp"])
        lp[:, :3] -= at
        if "u_lp" in p:
            p["u_lp"].write(lp.astype("f4").tobytes())
        C = lambda n: lin(sample(tr[n], t))
        self.uni(p, u_dt=dt, u_deep=C("deepColor"), u_mid=C("midColor"), u_light=C("lightColor"), u_foamCol=C("foamColor"), u_glowCol=C("glowColor"), u_glow=value(tr["glow"], t), u_foam=l["foam"], u_op=value(tr["opacity"], t), u_level=float(l["size"]) if D.get("void") else 0.0, u_lt=t, u_thick=2.0 if D.get("void") else 1.0 if D.get("thick") else 0.0, u_fine=min(4.0, max(1.9 if l["size"] > 24 else 1.0, 26 / l["size"])) if D["own"] else 1.0, u_box=(D["low"][0] + 0.6, D["low"][2] + 0.6, D["high"][0] - 0.6, D["high"][2] - 0.6) if not D["own"] else (-1e4, -1e4, 1e4, 1e4), u_shadowOn=0.0, u_flat=1.0 if l.get("facets") == "flat" else 0.0)
        p["u_phase"].write(np.array([3.7, 19.1], "f4").tobytes())
        face, tear = self._face(l, D, t)
        self.uni(p, u_face=(*(face[0] - at), face[1]), u_tear=tear)
        self.meshes_gl[k][0].render()

    def _face(self, l, D, t):
        """Where the face is that this water must not hide, how big it is, and how far the water has torn open in front of it."""
        host = self.layers.get(l.get("around"))
        m = self.mesh(host["asset"]) if host and host["kind"] == "spine" else None
        if not m or not l.get("tear") or not host["start"] <= t < host["finish"]:
            return (np.zeros(3), 1.0), 0.0
        long = m.get("face")
        if long is None:
            long = m["face"] = max((-min(v[2] for v in q["vertices"]) for n, q in m["parts"].items() if n.startswith("head") and q["vertices"]), default=0.0)
        if "leap" not in D:
            D["leap"] = next((i / D["fps"] for i, f in enumerate(D["frames"]) if f[0][:, 1].max() > 1.5), 0.0)
        x = choreo.own(host, t)
        p, F = choreo.eval_spine(host, x, [0.0])
        head = self.placed(host, t) * CF(p[0], F[0] @ euler_yxz(sample(host["tracks"]["headTurn"], x)))
        at = (head * CF((0, -0.12 * long, -0.5 * long))).p
        since, up = value(l["tracks"]["time"], t) - D["leap"], (at[1] - self.placed(l, t).p[1]) / max(1.0, long)
        s = lambda q: (lambda k: k * k * (3 - 2 * k))(min(1.0, max(0.0, q)))
        return (at, 0.62 * long), l["tear"] * s((since - 0.14) / 0.22) * s((up - 0.05) / 0.35)

    def _lens(self, c, l, t, glow):
        tr = l["tracks"]
        s, r = value(tr["strength"], t), value(tr["radius"], t)
        if abs(s) > 1e-3 and r > 1e-3:
            self.lenses.append((self.placed(l, t).p, r, s, l["shape"], value(tr["width"], t), value(tr["twist"], t)))

    def _sprites(self, vp, clip, depth, mirrored, near, far):
        c = self.ctx
        P, UV, C = (np.concatenate([s[i] for s in self.sprites]) for i in range(3))
        names = []
        tid = []
        for s in self.sprites:
            if s[3] not in names:
                names.append(s[3])
            tid.append(np.full(len(s[0]), names.index(s[3])))
        tid, add, bias = np.concatenate(tid), np.concatenate([s[4] for s in self.sprites]), np.concatenate([s[5] for s in self.sprites])
        order = np.argsort(-(np.linalg.norm(P.mean(1) - self.cam.p, axis=1) - bias), kind="stable")
        tid = tid[order]
        draws, slots, slot = [[0, {}]], {}, np.zeros(len(order), int)  # what is further away is always painted first; with more pictures than one draw can hold, the next draw goes on from there
        edges = np.flatnonzero(np.diff(tid, prepend=-1))
        for i, e in zip(edges.tolist(), [*edges[1:].tolist(), len(tid)]):
            k = int(tid[i])
            if k not in slots:
                if len(slots) == UNITS:
                    slots = {}
                    draws.append([i, slots])
                slots[k] = len(slots)
                draws[-1][1] = slots
            slot[i:e] = slots[k]
        n = len(order)
        data = np.zeros((n, 4, 12), np.float32)
        data[..., :3], data[..., 3:5], data[..., 5:9] = P[order], UV[order], C[order]
        data[..., 9], data[..., 10], data[..., 11] = (slot + 0.25 * np.concatenate([np.full(len(s[0]), s[6]) for s in self.sprites])[order])[:, None], add[order][:, None], bias[order][:, None]
        if self.quads is None or self.quads[2] < n:
            k = max(4096, n * 2)
            a = np.arange(k)[:, None] * 4
            vb = c.buffer(reserve=k * 4 * 48, dynamic=True)
            self.quads = (vb, c.vertex_array(self.p["sprite"], [(vb, "3f 2f 4f 3f", "in_pos", "in_uv", "in_col", "in_par")], c.buffer((a + [0, 1, 2, 0, 2, 3]).astype("i4").tobytes())), k)
        self.quads[0].write(data.tobytes())
        p = self.common("sprite", vp, clip)
        depth.use(UNITS)
        res = self.res if not mirrored else (self.res[0] // 2, self.res[1] // 2)
        self.uni(p, u_depth=UNITS, u_res=res, u_nf=(near, far), u_soft=0.0 if mirrored else self.set.get("soft", 0.8))
        for (start, slots), end in zip(draws, [q[0] for q in draws[1:]] + [n]):
            held = list(slots)
            for i in range(UNITS):
                ((self.gltex(names[held[i]]) if i < len(held) else None) or self.blank).use(i)
                if f"u_t{i}" in p:
                    p[f"u_t{i}"].value = i
            self.quads[1].render(vertices=(end - start) * 6, first=start * 6)

    def _streak(self, vp):
        """The picture with what the open shutter blurs, or None: `flame.over` has the camera of the picture before."""

    def _post(self, post, S, t, vp):
        c = self.ctx
        c.copy_framebuffer(self.one, self.ms)
        c.disable(self.gl.DEPTH_TEST)
        b = S.get("bloom", {})
        hdr = self._streak(vp) or self.hdr
        flat = lambda P: (lambda q: (q[0] / q[3] * 0.5 + 0.5, q[1] / q[3] * 0.5 + 0.5, q[3]))(vp @ np.array([*P, 1.0]))
        lens, lens2 = [], []
        for P, r, s, shape, width, twist in self.lenses[:6]:
            u, v, d = flat(P)
            if d > 0.5:
                k = self.focal / d / self.res[1]
                lens.append((u, v, r * k, s * (1 if shape == "hole" else r * k)))
                lens2.append((0 if shape == "hole" else 1, twist if shape == "hole" else max(0.004, width * k), 0, 0))
        if lens or post["zoom"] > 0.0005 or post["split"] > 0.0002:
            self.bfbo.use()
            hdr.use(0)
            at = flat(post["at"])[:2] if post["at"] is not None else (0.5, 0.5)
            fill = [(0, 0, 0, 0)] * (6 - len(lens))
            self.uni(self.p["warp"], u_src=0, u_lens=lens + fill, u_lens2=lens2 + fill, u_n=len(lens), u_aspect=self.res[0] / self.res[1], u_zoom=post["zoom"], u_split=post["split"], u_at=at)
            self.full["warp"].render()
            hdr = self.bent
        src = hdr
        for i, (s, a, fa, _, _) in enumerate(self.mips):
            fa.use()
            src.use(0)
            self.uni(self.p["down"], u_src=0, u_px=(1 / src.width, 1 / src.height), u_first=1.0 if i == 0 else 0.0, u_thr=b.get("threshold", 0.75))
            self.full["down"].render()
            src = a
        c.enable(self.gl.BLEND)
        c.blend_func = self.gl.ONE, self.gl.ONE
        for i in range(len(self.mips) - 1, 0, -1):
            self.mips[i - 1][2].use()
            self.mips[i][1].use(0)
            self.uni(self.p["up"], u_src=0, u_px=(1 / self.mips[i][0][0], 1 / self.mips[i][0][1]), u_gain=b.get("spread", 0.85))
            self.full["up"].render()
        c.disable(self.gl.BLEND)
        self.out.use()
        hdr.use(0)
        self.mips[0][1].use(1)
        self.uni(self.p["grade"], u_src=0, u_bloom=1, u_strength=b.get("strength", 0.16), u_exposure=S.get("exposure", 1.0) * post["exposure"], u_br=post["brightness"], u_ct=post["contrast"], u_sat=post["saturation"], u_tint=post["tint"], u_vig=S.get("vignette", 0.25), u_seed=(t * 60) % 97)
        self.full["grade"].render()
        w, h = self.size
        return np.frombuffer(self.out.read(components=3), np.uint8).reshape(h, w, 3)[::-1].copy()


def water_waves(w) -> list:
    """Eight wind waves: (kx, kz, height, speed). Shared with anything that must sit on the surface."""
    a0, H, L = math.radians(w.get("wind", 20)), w.get("height", 0.7), w.get("length", 34)
    out = []
    for i in range(8):
        k = 2 * math.pi / (L * 0.72 ** i)
        a = a0 + math.sin(i * 2.4) * 0.62
        out.append((math.cos(a) * k, math.sin(a) * k, H * 0.66 ** i, math.sqrt(9.8 * k) * w.get("speed", 0.8)))
    return out


def water_level(w, x, z, t) -> float:
    q = t + w.get("phase", 0)
    return w.get("y", 0.0) + sum(h * math.sin(kx * x + kz * z - s * q) for kx, kz, h, s in water_waves(w))
