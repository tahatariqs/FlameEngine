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


def make(project, scene, ctx=None, tier: str = "high") -> Over:
    """Bakes what a kit Scene needs (kept in the project's cache) and gets it ready to be drawn. Nothing is written into the project."""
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
    return Over(eff.data, compile_tier(eff, tier, project, art), art, ctx)
