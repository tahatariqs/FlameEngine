# Art of your own

Stock art looks like stock. The most striking moves have two to five pictures or shapes made for them.

## Painting a texture

`flame paint` lists Flame's paintings; `flame paint torn-ring whip --palette "#000000,#8E0516,#FF1E2E,#FFB08A,#FFFFFF"` draws them. To make your own, write `art/<name>.glsl` in the project, look at it with `flame paint <name>`, and use it with `s.paint("art/<name>.glsl", 1024)`.

```glsl
// A claw mark: three torn white-hot strokes.
uniform float gap;   // = 0.28
vec4 paint(vec2 uv, vec2 p){              // uv 0..1, p -1..1 with the middle at 0
  float heat = 0.0;
  for (int i = 0; i < 3; i++) {
    float x = p.x + (float(i) - 1.0) * gap + 0.12 * p.y * p.y;                 // three bent lines
    float w = 0.09 * (1.0 - p.y * p.y) * (1.0 + 0.6 * fbm(vec2(p.y * 6.0, float(i)))); // thick middle, torn sides
    heat = max(heat, 1.0 - abs(x) / max(w, 0.001));
  }
  heat *= 0.8 + 0.4 * fbm(vec2(p.x * 3.0, p.y * 14.0));                         // streaks inside
  return vec4(ramp(heat), smoothstep(0.0, 0.12, heat) * edge(p));              // colour from the palette, clean border
}
```

What you can use: `ramp(v)` palette colour, dark 0 to hot 1 · `noise`, `fbm(p)`, `fbm(p, period, octaves)`, `warp`, `ridged` · `cells(p, id)` for stones, flakes, scales · `cut(v, at)` one crisp painted step · `strokes(uv, along, across)` brush streaks · `disc(p)`, `edge(p)` fade to a clean border · `turn(a)` a rotation, `hash` · `SEED`, `T` (0..1 through a moving picture), `PI`, `TAU`. A `uniform float x; // = 0.5` line becomes a value you can pass: `s.paint(..., x=0.8)`. Add `// wraps: u` (or `uv`) on a line of its own if it must repeat (streams, ribbons, threads and rings do), `// wraps: solid` if it fills its square.

What makes a painting look designed:
- **Bend the space first** (`p += 0.3 * vec2(fbm(p*2.), fbm(p*2.+9.))`), then draw. Straight and even is what looks generated.
- **Flat tones with crisp steps** (`cut`), three to five of them, instead of one smooth blur.
- **Torn, uneven edges**, thick to thin, with a few pieces that have come loose.
- **White-hot lines on dark**, not mid-tones everywhere. Most of the square is dark or empty.
- Put one or two tiny surprises in: gold flakes, a hole, a second colour in the cracks.

`s.flipbook("art/x.glsl", 1024, 4, 1.0)` plays a painting that uses `T` as a moving picture. Play it once and big with `s.film(at, seconds, where, art, size)`, put it on a mesh as `skin=`, or give it to a `burst` with 8 to 20 large slow pieces. **Let it die by being eaten, not by fading:** `float gone = smoothstep(T*1.3-.2, T*1.3, fbm(p*3.)+.3*length(p));` and multiply the shape with it, so that holes open and pieces come loose.

For fire, smoke, ink, blood and energy do not paint the movement at all: `s.fluid("burst", palette, 1024, 4, seconds)` simulates it. Kinds: burst, flame, smoke, ink, swirl, jet; `steps=4` gives flat anime tones, `wild` more curls, another `seed` another one.

## Sculpting a mesh

```python
from flame.sculpt import Model
m = Model(seed=3)
m.part("blade", "#2A2E44").spike((0, 0, 0), (0, 9, 0), radius=.7, sides=4, bend=(.6, 0, 0))
m.part("glow-edge", "#FFB43C").spike((.1, .4, 0), (.1, 8.6, 0), radius=.2, sides=4, bend=(.6, 0, 0))   # parts named glow... shine
with m.place(at=(0, -.4, 0)):
    for i in m.around(6, .8): m.feather((0, 0, 0), (0, .4, -1), (0, 1, 0), length=2.4, width=.6)
s.thing("sword", s.sculpt("my-sword", m), 0, 5, C, keys=[...])
```

Shapes: `box`, `rock`, `gem`, `spike`, `plate`, `feather`, `fin`, `tube` (tails, horns, handles), `revolve` (vases, rings, towers), `sheet` (cloth, shells, wings), `rough`. Build a strong silhouette from 5 to 20 shapes, then give it one glowing part. Check it from two sides with `flame look`.

Everything here ends up as ordinary pictures and meshes, so it runs in Roblox as it is. Keep textures at 1024 or below unless one fills the screen, and a mesh under 20,000 triangles.
