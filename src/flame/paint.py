"""Art made for one effect with real shader code, baked down to an ordinary picture any engine can show.

A painting is a small GLSL file. It defines one of two functions and Flame does the rest:

    float ink(vec2 uv, vec2 p)    brightness 0..1 (over 1 stays white hot). The asset's palette colours it.
    vec4 paint(vec2 uv, vec2 p)   the exact display colour and opacity, when a palette is not enough.

`uv` runs 0..1, `p` runs -1..1 with y up. `T` is the frame time 0..1 of a flipbook, `SEED` changes with the asset's seed.
Declare `uniform float name; // = 0.5` to make a knob; the asset's "values" can set it.
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
from PIL import Image

from .core import Diagnostic, FlameError, inside
from .game import finish, soften

LIBRARY = Path(__file__).parent / "art"
PAINT_VERSION = 1

PRELUDE = """#version 330
uniform float T, SEED; uniform vec3 u_ramp[8]; uniform int u_stops; uniform vec2 u_px; in vec2 v_uv; out vec4 o_col;
const float PI=3.14159265, TAU=6.2831853;
float hash(float n){return fract(sin(n*12.9898+SEED*.137)*43758.5453);}
float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7))+SEED*.731)*43758.5453);}
vec2 hash2(vec2 p){return vec2(hash(p),hash(p+37.7));}
vec2 _g(vec2 i){float a=hash(i)*TAU;return vec2(cos(a),sin(a));}
// smooth noise -1..1. per: how many cells before it repeats on x (0 = never), so it can wrap a ring or a ribbon
float noise(vec2 p,float per){vec2 i=floor(p),f=fract(p),u=f*f*f*(f*(f*6.-15.)+10.);
  #define _W(o) vec2(per>0.?mod(i.x+o.x,per):i.x+o.x,i.y+o.y)
  float a=dot(_g(_W(vec2(0,0))),f),b=dot(_g(_W(vec2(1,0))),f-vec2(1,0)),c=dot(_g(_W(vec2(0,1))),f-vec2(0,1)),d=dot(_g(_W(vec2(1,1))),f-vec2(1,1));
  return mix(mix(a,b,u.x),mix(c,d,u.x),u.y)*1.5;}
float noise(vec2 p){return noise(p,0.);}
float fbm(vec2 p,float per,int oct){float s=0.,a=.5,n=0.;for(int i=0;i<oct;i++){s+=a*noise(p+float(i)*vec2(0.,17.3),per);n+=a;p*=2.;per*=2.;a*=.52;}return s/n;}
float fbm(vec2 p){return fbm(p,0.,5);}
float ridged(vec2 p,float per,int oct){float s=0.,a=.5,n=0.;for(int i=0;i<oct;i++){float r=1.-abs(noise(p+float(i)*vec2(0.,11.7),per));s+=a*r*r;n+=a;p*=2.;per*=2.;a*=.5;}return s/n;}
float ridged(vec2 p){return ridged(p,0.,5);}
float cells(vec2 p,out vec2 id){vec2 g=floor(p),f=fract(p);float d=9.,e=9.;for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec2 o=vec2(x,y),c=o+hash2(g+o)-f;float q=dot(c,c);if(q<d){e=d;d=q;id=g+o;}else if(q<e)e=q;}return sqrt(e)-sqrt(d);}
float band(float x,float c,float w){return exp(-pow((x-c)/w,2.));}
float line(float d,float w){return smoothstep(w,w*.35,abs(d));}
float cut(float x,float at){float w=max(fwidth(x)*.8,1e-4);return smoothstep(at-w,at+w,x);} // a hard painted edge that is still smooth to look at
vec2 polar(vec2 p){return vec2(length(p),fract(atan(p.y,p.x)/TAU+1.));}
mat2 turn(float a){float c=cos(a),s=sin(a);return mat2(c,s,-s,c);}
float segment(vec2 p,vec2 a,vec2 b,out float t){vec2 d=b-a;t=clamp(dot(p-a,d)/dot(d,d),0.,1.);return length(p-a-d*t);}
float edge(vec2 p){vec2 q=abs(p);return smoothstep(1.,.93,max(q.x,q.y));} // nothing may touch the border of a sprite
float disc(vec2 p){return smoothstep(1.,.88,length(p));}
float light(float d,float size){return pow(size/(size+max(d,0.)),2.);}
vec3 ramp(float v){float x=clamp(v,0.,1.)*float(u_stops-1);int i=min(int(x),u_stops-2);return mix(u_ramp[i],u_ramp[i+1],x-float(i));}
"""
_INK = """
void main(){ vec2 p=v_uv*2.-1.; float v=max(ink(v_uv,p),0.); vec3 c=ramp(v); float a=max(c.r,max(c.g,c.b)); o_col=vec4(c*a,a); }
"""  # premultiplied, so the shrink to the final size cannot bleed colour out of the empty parts
_PAINT = """
void main(){ vec4 c=clamp(paint(v_uv,v_uv*2.-1.),0.,1.); o_col=vec4(c.rgb*c.a,c.a); }
"""
_VS = "#version 330\nin vec2 a; out vec2 v_uv; void main(){v_uv=a*.5+.5;gl_Position=vec4(a,0,1);}"
_KNOB = re.compile(r"uniform\s+float\s+(\w+)\s*;\s*(?://\s*=\s*(-?[\d.]+))?")
_NOTE = re.compile(r"^//\s*(.+)$", re.M)
_ctx = None


def _context():
    global _ctx
    if _ctx is None:
        try:
            import moderngl
        except ImportError:
            raise FlameError("Painting textures with shader code needs the moderngl package.", "missing-tool", fix="pip install 'flame-engine[render]'", status="unsupported") from None
        try:
            _ctx = moderngl.create_standalone_context(backend="egl")
        except Exception:
            _ctx = moderngl.create_standalone_context()
    return _ctx


def catalog() -> dict[str, dict]:
    """The paintings that ship with Flame: what each is for, its knobs, and how it wraps."""
    out = {}
    for f in sorted(LIBRARY.glob("*.glsl")):
        text = f.read_text()
        note = _NOTE.findall(text)
        out[f.stem] = {"about": note[0] if note else "", "values": knobs(text), "wraps": wraps(text)}
    return out


def knobs(text: str) -> dict[str, float]:
    return {n: float(v or 0) for n, v in _KNOB.findall(text)}


def wraps(text: str) -> str:
    m = re.search(r"//\s*wraps:\s*(\w+)", text)
    return m[1] if m else ""


def source_of(a: dict, project) -> tuple[Path, str]:
    """`"source": "flame:torn-ring"` is one of the shipped paintings; anything else is a file of the project."""
    s = a.get("source", "")
    if s.startswith("flame:"):
        p = LIBRARY / f"{Path(s[6:]).name}.glsl"
        if not p.is_file():
            import difflib
            near = difflib.get_close_matches(s[6:], list(catalog()), 1)
            raise FlameError(f"Flame has no painting called '{s[6:]}'.", "missing-file", "source", f"Did you mean 'flame:{near[0]}'?" if near else "Run: flame paint")
    else:
        p = inside(project.root, s, "source")
        if not p.is_file():
            raise FlameError(f"'{s}' is not in the project.", "missing-file", "source", "Write the shader file, or use one of: flame paint")
    text = p.read_text()
    if len(text) > 200_000:
        raise FlameError("A painting's source is limited to 200 KB.", "file-too-large", "source")
    return p, text


def check(a: dict, where: str, project) -> list[Diagnostic]:
    err = lambda msg, f, fix="", code="schema": Diagnostic("error", code, msg, f"{where}.{f}", fix)
    try:
        _, text = source_of(a, project)
    except FlameError as e:
        return e.diagnostics or [err(str(e), "source", getattr(e, "fix", ""), "missing-file")]
    out = []
    ink = re.search(r"\bfloat\s+ink\s*\(", text)
    if not ink and not re.search(r"\bvec4\s+paint\s*\(", text):
        out.append(err("The painting must define `float ink(vec2 uv, vec2 p)` or `vec4 paint(vec2 uv, vec2 p)`.", "source"))
    have = knobs(text)
    for k in a.get("values", {}):
        if k not in have:
            out.append(err(f"The painting has no knob called '{k}'.", f"values.{k}", "It has: " + (", ".join(have) or "none"), "unknown-field"))
    return out


def rgb(h: str) -> tuple[float, float, float]:
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


DEFAULT_RAMP = ["#000000", "#808080", "#ffffff"]


class Painting:
    def __init__(self, text: str, palette: list[str] | None, values: dict[str, float], seed: int, brush: dict | None = None):
        self.ctx, self.brush = _context(), brush or {}
        ink = re.search(r"\bfloat\s+ink\s*\(", text)
        body = (soften(PRELUDE, self.brush["soft"]) if self.brush.get("soft") else PRELUDE) + "#line 1\n" + text + (_INK if ink else _PAINT)
        try:
            self.prog = self.ctx.program(vertex_shader=_VS, fragment_shader=body)
        except Exception as e:
            raise FlameError("The painting's shader code does not compile:\n" + str(e).strip()[:1500], "shader-error", "source", "Line numbers count from the top of the painting's own file.") from None
        ramp = [rgb(c) for c in (palette or DEFAULT_RAMP)]
        self._set("u_ramp", np.array(ramp + [ramp[-1]] * (8 - len(ramp)), "f4").tobytes(), raw=True)
        self._set("u_stops", len(ramp))
        self._set("SEED", float(seed % 9973))
        for k, v in {**knobs(text), **values}.items():
            self._set(k, float(v))
        self.vao = self.ctx.vertex_array(self.prog, [(self.ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], "f4").tobytes()), "2f", "a")])

    def _set(self, name, value, raw=False):
        if name in self.prog:
            self.prog[name].write(value) if raw else setattr(self.prog[name], "value", value)

    def frame(self, size: int, t: float = 0.0, ss: int = 2) -> Image.Image:
        """One finished picture, straight opacity, `ss` times oversampled on each axis."""
        n = size * ss
        tex = self.ctx.texture((n, n), 4, dtype="f2")
        fbo = self.ctx.framebuffer([tex])
        fbo.use()
        self.ctx.disable(self.ctx.BLEND)
        fbo.clear(0, 0, 0, 0)
        self._set("T", float(t))
        self._set("u_px", (1 / n, 1 / n))
        self.vao.render(self._strip())
        a = np.frombuffer(fbo.read(components=4, dtype="f2"), np.float16).reshape(n, n, 4)[::-1].astype(np.float32)
        for x in (fbo, tex):
            x.release()
        if not np.isfinite(a).all():
            raise FlameError("The painting produced broken numbers (a division by zero or the root of a negative).", "shader-error", "source")
        a = a.reshape(size, ss, size, ss, 4).mean((1, 3))
        alpha = a[..., 3:4]
        return finish(Image.fromarray((np.concatenate([np.clip(a[..., :3] / np.maximum(alpha, 1e-5), 0, 1), alpha.clip(0, 1)], -1) * 255 + 0.5).astype(np.uint8), "RGBA"), self.brush)

    def _strip(self):
        return self.ctx.TRIANGLE_STRIP


def render(text: str, palette, values, seed: int, size: int, t: float = 0.0, brush: dict | None = None) -> Image.Image:
    return Painting(text, palette, values, seed, brush).frame(size, t)


def frames(text: str, palette, values, seed: int, count: int, size: int, loop: bool = False, brush: dict | None = None) -> list[Image.Image]:
    p = Painting(text, palette, values, seed, brush)
    return [p.frame(size, i / count if loop else i / max(1, count - 1)) for i in range(count)]
