"""Effects drawn over pictures that something else made: a fight of Flame Motion, for example. The other renderer hands over its picture, how
deep every pixel is and where the camera stood; the effect then stands in that room, goes behind who is in front of it, and glows."""
from __future__ import annotations


import math

import numpy as np

from . import choreo
from .cinema import Cinema, lin
from .curves import sample, value
from .xform import CF

BACK_FS = """#version 450
in vec2 uv; out vec4 o; uniform sampler2D u_src,u_deep; uniform vec2 u_was,u_is;
void main(){ vec3 c=pow(texture(u_src,uv).rgb,vec3(2.2)); float m=max(c.r,max(c.g,c.b)); if(m>.62) c*=(.62-.62*log(max(1.-(m-.62)/.38,.02)))/m; // what the grade at the end will bend back
  float z=texture(u_deep,uv).r*2.-1.; float d=2.*u_was.x*u_was.y/(u_was.y+u_was.x-z*(u_was.y-u_was.x)); // studs from the camera
  gl_FragDepth=clamp(((u_is.y+u_is.x)/(u_is.y-u_is.x)-2.*u_is.y*u_is.x/((u_is.y-u_is.x)*max(d,u_is.x)))*.5+.5,0.,1.); o=vec4(c,1); }"""


class Over(Cinema):
    def __init__(self, data: dict, plan: dict, built: dict, ctx=None):
        super().__init__(data, plan, built, True, None, 1.0, ctx)
        from . import glsl
        self.p["back"] = self.ctx.program(vertex_shader=glsl.FULL_VS, fragment_shader=BACK_FS)
        tri = self.ctx.buffer(np.array([-1, -1, 3, -1, -1, 3], "f4").tobytes())
        self.full["back"] = self.ctx.vertex_array(self.p["back"], [(tri, "2f", "in_p")])
        self.view = None
        self.bright = 1.0
        self.set = {"bloom": {"strength": 0.11, "threshold": 0.98, "spread": 0.62}, "vignette": 0.0, "far": 900.0, "env": 0.0, "soft": 0.6, "sky": {}}

    def lights_at(self, t: float) -> list[tuple]:
        """What shines at a time, for the other renderer: (place, how far, colour in linear light)."""
        out = []
        for l in self.plan["layers"]:
            if l["kind"] == "light" and choreo.alive(l, t):
                u = choreo.own(l, t)
                r, b = value(l["tracks"]["range"], u), value(l["tracks"]["brightness"], u)
                if r > 0.05 and b > 0.01:
                    out.append((self.placed(l, u).p, r, lin(sample(l["tracks"]["color"], u)) * b))
        return sorted(out, key=lambda q: -float(q[2].max()) * q[1])[:6]

    def camera(self, t, view):
        return self.view[:2]

    def _set(self, c, t):
        pass  # the other renderer has drawn everybody

    def _sky(self, vp):
        src, deep, near, far = self.view[2:]
        src.use(0), deep.use(1)
        self.uni(self.p["back"], u_src=0, u_deep=1, u_was=(near, far), u_is=(0.3, self.set["far"]))
        self.ctx.depth_func = "1"
        self.ctx.fbo.depth_mask = True
        self.full["back"].render()
        self.ctx.depth_func = "<="

    def over(self, t: float, cam: CF, fov: float, src, deep, size: tuple[int, int], bright: float = 1.0, near: float = 0.12, far: float = 900.0) -> np.ndarray:
        """The finished picture: `src` and `deep` are textures of the same context, `fov` is up and down in degrees."""
        self.view = (cam, fov, src, deep, near, far)
        up = 0.62 * bright
        self.set |= {"key": {"color": "#FFF6EA", "strength": 0.75 * bright, "dir": [0.28, 1.0, 0.2]}, "fill": {"sky": "#FFFFFF", "ground": "#8A8078", "strength": up}}
        return self.draw(t, *size)


def make(project, scene, ctx=None, tier: str = "high", stage=None) -> Over:
    """Bakes what a kit Scene needs (kept in the project's cache) and gets it ready to be drawn. Nothing is written into the project. With a `stage`
    (a name of `STAGES` or a set of its own) it draws the place and everybody in it too, see `Whole`."""
    from .assets import Builder
    from .build import build_assets
    from .compile import compile_tier
    from .core import FlameError
    from .project import Effect, validate
    eff = Effect(scene.data(), project.root / "effects" / scene.id / "effect.json")
    errors = [d for d in validate(eff, project) if d.severity == "error"]
    if errors:
        raise FlameError(f"'{scene.id}' has {len(errors)} problem(s): {errors[0].path}: {errors[0].message}", diagnostics=errors)
    art = build_assets(project, eff, (tier,), Builder(project, quiet=True))[tier]
    if ctx is not None:
        ctx.__enter__()  # painting may have used a context of its own
    plan = compile_tier(eff, tier, project, art)
    return Over(eff.data, plan, art, ctx) if stage is None else Whole(eff.data, plan, art, stage, ctx)


def whole(project, scene, stage="moon") -> "Whole":
    """A picture maker for a scene that somebody else directs, with the effects of `scene` (None = no effects)."""
    return make(project, scene, stage=stage) if scene else Whole({"preview": {}}, {"layers": [], "rig": {}}, {}, stage)


# How a place is lit: what flame.cinema calls a set. `stage` of a fight picks one, and `f.look(...)` changes single values.
STAGES = {
    "moon": {"sky": {"top": "#050A1C", "horizon": "#0E2148", "ground": "#04070F", "stars": 0.7, "style": "painted", "moon": {"dir": [0.10, 0.36, -1.0], "size": 9, "color": "#EAF2FF", "glow": "#3E74D8", "brightness": 1.5, "rim": 0.5}, "clouds": {"cover": 0.42, "color": "#0B1730", "light": "#5C86C8", "speed": 0.02, "scale": 1.1}},
             "key": {"dir": [0.42, 0.80, -0.62], "color": "#A9C6FF", "strength": 1.05, "shadow": True, "lift": 0.15, "least": 0.7, "radius": 34}, "fill": {"sky": "#1B2C55", "ground": "#0A0D18", "strength": 0.9}, "rim": {"dir": [0.1, 0.35, -1.0], "color": "#8FBCFF", "strength": 2.6},
             "fog": {"color": "#0B1A3A", "density": 0.0115}, "env": 0.5, "hero": {"color": "#E2E6F2", "strength": 1.45}, "vignette": 0.42, "bloom": {"strength": 0.17, "threshold": 0.9, "spread": 0.8}, "beams": {"color": "#7FA8FF", "power": 1.1, "reach": 90}, "lines": {"width": 1.1, "dark": 0.85, "far": 60}, "ink": 0.75, "soft": 0.6, "far": 900.0},
    "indoors": {"sky": {"top": "#27407E", "horizon": "#F0935A", "ground": "#1A1420", "glow": 0.5, "style": "painted", "clouds": {"cover": 0.5, "color": "#5A3A62", "light": "#FFB27A", "speed": 0.02, "scale": 1.3}},
                "key": {"dir": [0.80, 0.50, -0.34], "color": "#FFB765", "strength": 2.8, "shadow": True, "lift": 0.15, "least": 0.35, "radius": 38, "beyond": 0.25}, "fill": {"sky": "#5C5796", "ground": "#352A4A", "strength": 0.78},
                "rim": {"dir": [0.5, 0.5, -0.8], "color": "#FFC48A", "strength": 1.5}, "fog": {"color": "#5E3A3C", "density": 0.0045}, "env": 0.6, "hero": {"color": "#FFD9B0", "strength": 0.55}, "vignette": 0.34, "bloom": {"strength": 0.18, "threshold": 0.9, "spread": 0.8}, "beams": {"color": "#FFB870", "power": 1.5, "reach": 60},
                "lines": {"width": 1.1, "dark": 0.85, "far": 60}, "ink": 0.75, "soft": 0.5, "far": 900.0},
    "day": {"sky": {"top": "#2F6FD0", "horizon": "#A9D4F5", "ground": "#6C7F86", "style": "painted", "clouds": {"cover": 0.45, "color": "#9DB9DA", "light": "#FFFFFF", "speed": 0.02, "scale": 0.9}}, "key": {"dir": [0.45, 0.85, 0.3], "color": "#FFF0D2", "strength": 1.7, "shadow": True, "lift": 0.15, "least": 0.5, "radius": 34}, "fill": {"sky": "#7FA6DA", "ground": "#5A5148", "strength": 0.8},
            "rim": {"dir": [0.1, 0.4, -1.0], "color": "#FFFFFF", "strength": 0.6}, "fog": {"color": "#A9C8E6", "density": 0.003}, "env": 0.6, "vignette": 0.25, "bloom": {"strength": 0.15, "threshold": 0.95, "spread": 0.8}, "lines": {"width": 1.1, "dark": 0.8, "far": 60}, "ink": 0.75, "soft": 0.6, "far": 900.0},
}
STAGES["dusk"] = {**STAGES["moon"], "sky": {"top": "#1A1440", "horizon": "#E0705A", "ground": "#120E1C", "glow": 0.6, "style": "painted", "clouds": {"cover": 0.45, "color": "#3A2350", "light": "#FF9A70", "speed": 0.02, "scale": 1.0}}, "key": {"dir": [0.5, 0.45, -0.7], "color": "#FFB080", "strength": 1.4, "shadow": True, "lift": 0.15, "least": 0.6, "radius": 34},
                  "fill": {"sky": "#4A3A70", "ground": "#1C1424", "strength": 0.9}, "rim": {"dir": [0.1, 0.3, -1.0], "color": "#FF9A60", "strength": 1.3}, "fog": {"color": "#4A2A4A", "density": 0.006}, "beams": {"color": "#FFA070", "power": 0.9, "reach": 90}}
STAGES["night"] = {**STAGES["moon"], "key": {**STAGES["moon"]["key"], "strength": 0.7}, "beams": None}
MADE = {"wood": "Wood", "stone": "Slate", "metal": "Metal", "carpet": "Carpet", "cloth": "Fabric", "grass": "Ground", "dirt": "Ground", "bark": "Bark", "leaves": "Leaves", "blades": "Blades", "skin": "Skin", "hair": "Hair", "glass": "Glass", "view": "View", "plaster": "Plaster", "paint": "SmoothPlastic", "steel": "Metal", "wet": "Wet"}


class Whole(Over):
    """The effects and everything round them in one picture: bodies, clothes, weapons and the place stand in the same light, throw shadows on each other,
    and are lit by the effects. shapes = (frame, (points, normals, triangles), colour, own light, what it is made of), see `MADE`."""

    def __init__(self, data: dict, plan: dict, built: dict, stage: str | dict = "moon", ctx=None):
        super().__init__(data, plan, built, ctx)
        own = STAGES.get(stage, STAGES["moon"]) if isinstance(stage, str) else stage
        self.own = own
        self.set = {**own, "key": dict(own["key"])}
        self.lamps = list(own.get("lamps", []))  # as many as a place has: a picture is lit by the nearest
        self.kept: dict = {}
        self.fixed: list = []
        self.was: tuple | None = None
        self.blur = None
        self.sight = 230.0  # studs, where the haze has taken everything
        self.moving: list = []

    _sky = Cinema._sky

    def _own(self, mesh) -> tuple:
        k = ("own", id(mesh))
        if k not in self.meshes_gl:
            V, N, T = mesh[:3]
            T = np.asarray(T, int).ravel()
            uv = np.asarray(mesh[3], np.float32) if len(mesh) > 3 else np.zeros((len(V), 2), np.float32)
            self.meshes_gl[k] = self._make(np.hstack([np.asarray(V, np.float32)[T], np.asarray(N, np.float32)[T], uv[T]]).astype(np.float32))
            self.kept[k] = mesh  # its number stays its own as long as it is kept
        return k

    def stand(self, pieces, cell: float = 34.0) -> None:
        """The place, once and for all: [(mesh or "Block" / "Ball" / "Cylinder", frame, size, colour, made, own light)]. It is kept on the card in cells, and only the cells in the picture are drawn."""
        from .cinema import MATERIAL, rgb
        for _, v in self.fixed:
            for q in v:
                v[q].release() if hasattr(v[q], "release") else None
        rows: dict = {}
        for i, (mesh, f, size, col, made, glow) in enumerate(pieces):
            s = np.broadcast_to(np.asarray(size, float), (3,))
            M = f.r * s
            key = mesh if isinstance(mesh, str) else self._own(mesh)
            em = float(glow) * 2.2 if glow >= 1 else -float(glow)
            where = (key, em > 0, int(f.p[0] // cell), int(f.p[2] // cell))  # what shines throws no shadow, so it stays apart
            rows.setdefault(where, []).append([*M[0], f.p[0], *M[1], f.p[1], *M[2], f.p[2], *(max(0.0, float(c)) for c in rgb(col)), 1.0, em, MATERIAL.get(MADE.get(made, "SmoothPlastic"), 0), (i * 7 % 23) / 23, 0])
        self.fixed = []
        for (key, *_), r in rows.items():
            shape = self.vao(key)
            r = np.array(r, np.float32)
            far = max(float(np.abs(self.reach_of(key)).max()) * float(np.abs(r[:, [0, 1, 2, 4, 5, 6, 8, 9, 10]]).max()) * 1.8, 0.5)
            at = r[:, [3, 7, 11]]
            mid = (at.min(0) + at.max(0)) / 2
            ib = self.ctx.buffer(r.tobytes())
            inst = (ib, "4f 4f 4f 4f 4f/i", "i0", "i1", "i2", "i_col", "i_par")
            v = {"vb": shape["vb"], "ib": ib, "n": shape["n"], "filled": True, **{q: self.ctx.vertex_array(self.p[n], [(shape["vb"], "3f 3f 2f 1f 3f", "in_pos", "in_nrm", "in_uv", "in_rest", "in_edge"), inst]) for q, n in (("main", "mesh"), ("solid", "solid"))},
                 "shadow": self.ctx.vertex_array(self.p["shadow"], [(shape["vb"], "3f 36x", "in_pos"), (ib, "4f 4f 4f 32x/i", "i0", "i1", "i2")])}
            name = ("fixed", len(self.fixed))
            self.meshes_gl[name] = v
            self.fixed.append(((name, r, mid, float(np.linalg.norm(at - mid, axis=1).max()) + far), {}))

    def reach_of(self, key) -> np.ndarray:
        return np.array([0.9]) if isinstance(key, str) else np.asarray(self.kept[key][0])

    def _set(self, c, t):
        from .cinema import MATERIAL, rgb
        from .people import Loose
        for k in [k for k in self.meshes_gl if isinstance(k, tuple) and k[0] == "loose"]:  # what moved for the last picture
            for q in self.meshes_gl.pop(k).values():
                q.release() if hasattr(q, "release") else None
        for i, (cf, mesh, col, glow, made, *size) in enumerate(self.moving):
            em = float(glow) * 2.2 if glow >= 1 else -float(glow) - self.set.get("lift", 0.16)
            if isinstance(mesh, Loose):
                key = ("loose", i)
                T = np.asarray(mesh[2], int).ravel()
                if mesh.picture:  # corner by corner already, and it needs no search for its hard edges
                    self.meshes_gl[key] = self._make(np.hstack([mesh[0], mesh[1], mesh.uv, np.zeros((len(T), 1)), np.ones((len(T), 3))]).astype(np.float32))
                    self.put(key, cf, 1.0, mesh.tint, em, MATERIAL.get(MADE.get(made, "SmoothPlastic"), 0), skin=mesh.picture)
                    continue
                self.meshes_gl[key] = self._make(np.hstack([mesh[0][T], mesh[1][T], np.zeros((len(T), 2))]).astype(np.float32))
                self.kept[key] = mesh
            else:
                key = mesh if isinstance(mesh, str) else self._own(mesh)
            self.put(key, cf, size[0] if size else 1.0, rgb(col), em, MATERIAL.get(MADE.get(made, "SmoothPlastic"), 0))
        look, wide = -self.cam.r[:, 2], math.hypot(1, self.view[2]) * math.tan(math.radians(self.view[1]) / 2)
        focus, r = np.array(self.set["key"].get("center", (0, 0, 0))), self.set["key"].get("radius", 30)
        for (name, rows, mid, far), _ in self.fixed:
            d = mid - self.cam.p
            deep = float(d @ look)
            seen = deep > -far and np.linalg.norm(d - look * deep) < max(deep, 0) * wide + far * math.hypot(1, wide) and deep - far < self.sight
            if seen or np.linalg.norm((mid - focus)[[0, 2]]) < r + far:
                self.batch[0][(name, None, "")] = [rows, {"seen": bool(seen)}, mid]

    def _meshes(self, items, vp, clip, solid=False):
        super()._meshes([q for q in items if q[1][1].get("seen", True)], vp, clip, solid)

    def _streak(self, vp):
        """The shutter stays open for half of the time between two pictures: whatever crossed the picture meanwhile is drawn out. was = (camera, field
        of view, [(place, how far it came since, how big)]) of the picture before."""
        if not self.was or not self.set.get("shutter", 0.45):
            return None
        from . import glsl
        c, (cam, fov, bodies) = self.ctx, self.was
        if self.blur is None or self.blur[0].size != self.res:
            tri = c.buffer(np.array([-1, -1, 3, -1, -1, 3], "f4").tobytes())
            self.p["streak"] = c.program(vertex_shader=glsl.FULL_VS, fragment_shader=glsl.STREAK_FS)
            self.full["streak"] = c.vertex_array(self.p["streak"], [(tri, "2f", "in_p")])
            a = c.texture(self.res, 4, dtype="f2")
            a.repeat_x = a.repeat_y = self.hdr.repeat_x = self.hdr.repeat_y = False
            self.blur = a, c.framebuffer([a])
        near, far, f = 0.3, self.set.get("far", 2500.0), 1 / math.tan(math.radians(fov) / 2)
        look, proj = np.eye(4), np.array([[f * self.res[1] / self.res[0], 0, 0, 0], [0, f, 0, 0], [0, 0, (far + near) / (near - far), 2 * far * near / (near - far)], [0, 0, -1, 0]])
        look[:3, :3], look[:3, 3] = cam.r.T, -cam.r.T @ cam.p
        p, bodies = self.p["streak"], bodies[:64]
        self.blur[1].use()
        self.hdr.use(0), self.depth.use(1)
        p["u_ivp"].write(np.linalg.inv(vp).astype("f4").T.tobytes())
        p["u_was"].write((proj @ look).astype("f4").T.tobytes())
        rest = [(0.0, 0.0, 0.0, 1.0)] * (64 - len(bodies))
        self.uni(p, u_src=0, u_depth=1, u_nf=(near, far), u_n=len(bodies), u_at=[(*map(float, a), float(r)) for a, _, r in bodies] + rest, u_go=[(*map(float, g), 0.0) for _, g, _ in bodies] + rest, u_open=self.set.get("shutter", 0.45), u_most=0.10)
        self.full["streak"].render()
        return self.blur[0]

    def scene(self, t: float, cam: CF, fov: float, shapes, size: tuple[int, int], focus=(0, 0, 0), light: float = 1.0, was=None, day: float = 1.0) -> np.ndarray:
        """day = how much of the sun and the sky there is: 0 is a tunnel, in which only lamps and effects give light."""
        self.was = was
        if day != self.set.get("day", 1.0):
            own, k = self.own, 0.16 + 0.84 * day
            self.set |= {"day": day, "key": {**self.set["key"], "strength": own["key"]["strength"] * day}, "fill": {**own["fill"], "strength": own["fill"]["strength"] * k}, "rim": {**own["rim"], "strength": own["rim"]["strength"] * (0.35 + 0.65 * day)},
                         "beams": {**own["beams"], "power": own["beams"]["power"] * day} if own.get("beams") else None}
        self.view = (cam, fov, size[0] / size[1])
        self.moving = [(*s, None)[:5] for s in shapes]
        self.set["key"]["center"] = [round(float(x), 2) for x in focus]
        self.set["exposure"] = light
        at = np.asarray(focus, float)
        near = at * 0.7 + cam.p * 0.3
        self.set["lamps"] = sorted(self.lamps, key=lambda q: float(np.linalg.norm(np.asarray(q["at"], float) - near)))[:8]
        if day < 1:  # the lamps in there go down with it to an ember, or it would only be the windows that turn dark
            self.set["lamps"] = [{**q, "strength": q["strength"] * (0.26 + 0.74 * day)} for q in self.set["lamps"]]
        if self.set.get("hero"):  # as on a film set: a soft light from beside the camera follows the fighters, so that a face never sinks into the dark
            to = (cam.p - at) / max(1e-6, float(np.linalg.norm(cam.p - at)))
            self.set["lamps"].append({"at": tuple(at + to * 6.5 - cam.r[:, 0] * 4.5 + np.array([0, 4.0, 0])), "range": 17.0, **self.set["hero"], "strength": self.set["hero"]["strength"] * (0.45 + 0.55 * day)})
        return self.draw(t, *size)
