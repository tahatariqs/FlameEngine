"""What a power is made of. `s.element("fire")` gives one element that knows how to cut, hit, charge, fly and end a fight, all in its own moving art:
fire streams and tears, water curls and foams, blood runs in ropes and beads, lightning jumps, ice grows, shadow licks. `Element.of("a guy with a
fire sword")` finds the elements in somebody's words. Fights use the same elements: give a fighter one and every blow of theirs answers in it.
"""
from __future__ import annotations

import math
import re

from .rng import stream

# art = the painting that streams (all take `eat` 0..1: how far it has died), look = how the fluid simulation is coloured, black = it takes light away
ELEMENTS = {
    "fire": {"palette": "ember", "art": "fire-river", "look": "fire", "words": "fire|fireballs?|flames?|flaming|burn|burning|blaze|blazing|ember|inferno|lava|magma|phoenix|hell|sun|solar|explosion", "about": "streams of fire with tongues that tear open, embers, rolling explosions"},
    "water": {"palette": "sea", "art": "water-river", "look": "ink", "words": "water|waterballs?|waves?|ocean|sea|tide|tidal|rain|river|aqua|flood|tsunami", "about": "blue bodies with white crests that curl, foam, splashes"},
    "blood": {"palette": "blood", "art": "blood-river", "look": "ink", "words": "blood|bloody|gore|vampire|crimson|spider", "about": "wet ropes that tear into beads, threads and webs, clouds that bloom as in water"},
    "lightning": {"palette": "void", "art": "bolt-river", "look": "glow", "words": "lightning|thunder|electric|electricity|storm|shock|bolt|volt|plasma", "about": "broken white lines that jump, cages of bolts, cracks of light on the floor"},
    "ice": {"palette": "frost", "art": "ice-river", "look": "ink", "words": "ice|icy|frost|frozen|freeze|snow|cold|crystal|winter|glacier", "about": "long crystals that shoot out of the cut and out of the ground, frost"},
    "shadow": {"palette": "violet", "art": "shadow-river", "look": "ink", "black": True, "words": "shadow|dark|darkness|void|curse|cursed|demon|demonic|night|death|abyss|evil|ghost|black", "about": "black bodies with a burning rim, ink, splinters that take the light away"},
    "wind": {"palette": ("#0E2A2A", "#4FA08C", "#A8E8D4", "#F0FFFA", "#FFFFFF"), "art": "wind-river", "look": "smoke", "words": "wind|air|storm wind|tornado|gust|breeze|hurricane|cyclone", "about": "long pale strokes that overtake each other, dust, rings"},
    "light": {"palette": "holy", "art": "light-ribbon", "look": "glow", "words": "light|holy|angel|angelic|divine|heaven|god|golden|gold|star|moon|lunar|cosmic", "about": "silk-fine threads of light, stars, shafts from above"},
    "poison": {"palette": "toxic", "art": "blood-river", "look": "ink", "words": "poison|toxic|venom|acid|insect|slime|snake|serpent", "about": "slime that runs and drips, clouds that bloom, bubbles"},
    "blossom": {"palette": "blossom", "art": "petal-river", "look": "smoke", "words": "flower|petal|petals|cherry|blossom|sakura|love|rose|spring", "about": "streams of whirling petals"},
}
# The colour of the sky each of them stands out from (`s.sky`).
AGAINST = {"fire": "#1C6CB4", "blood": "#3454C8", "lightning": "#9A2A8C", "ice": "#8E3A8A", "shadow": "#C0203A", "poison": "#7A2AC4"}
PETAL = """
// One petal, notched at the tip.
vec4 paint(vec2 uv, vec2 p){ float y=p.y*.9; float w=.62*pow(max(0.,1.-y*y),.5)*(.55+.35*y); float notch=.16*smoothstep(.14,.0,abs(p.x))*smoothstep(.55,.9,y); float a=smoothstep(.02,-.02,abs(p.x)-w+notch*2.); float v=.50+.32*uv.y+.10*smoothstep(.05,.0,abs(p.x-.06*y))-.18*smoothstep(.2,.0,w-abs(p.x)); return vec4(ramp(v),a); }
"""


def heard(text: str) -> list[tuple[str, str]]:
    """The elements in somebody's words, in the order they said them: [(element, the word)]. "a guy with a fire sword fighting a blood web woman" is fire, then blood."""
    from .core import spoken
    found, text = [], spoken(text)
    for name, e in ELEMENTS.items():
        for m in re.finditer(rf"\b(?:{e['words']})\b", text.lower()):
            found.append((m.start(), name, m.group(0)))
    out: list = []
    for _, name, word in sorted(found):
        if name not in [q[0] for q in out]:
            out.append((name, word))
    return out


def _round_off(path, most=48) -> list:
    """The same way without corners: a few points become a curve through all of them, or a stream of water would look like bent tape."""
    n = len(path)
    each = most // max(1, n - 1)
    if n < 3 or each < 2:
        return path
    out = []
    for i in range(n - 1):
        (t0, a), (t1, b) = path[i], path[i + 1]
        before, after = path[max(0, i - 1)][1], path[min(n - 1, i + 2)][1]
        for j in range(each):
            u = j / each
            out.append((t0 + (t1 - t0) * u, tuple(round(0.5 * (2 * p1 + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (3 * p1 - p0 - 3 * p2 + p3) * u ** 3), 3) for p0, p1, p2, p3 in zip(before, a, b, after))))
    return out + [path[-1]]


class Element:
    """One element on one scene. Places are as everywhere: (x, y, z), a name, or (name, (x, y, z))."""

    def __init__(self, s, name: str, palette=None):
        if name not in ELEMENTS:
            said = heard(name)
            if not said:
                from .core import FlameError
                raise FlameError(f"There is no element '{name}'.", "unknown-element", fix="Use one of " + ", ".join(ELEMENTS) + ".")
            name = said[0][0]
        self.s, self.name, self.kind = s, name, ELEMENTS[name]
        self.pal = s.palette(palette or self.kind["palette"])
        self.black = self.kind.get("black", False)

    of = staticmethod(heard)

    # -- its art ---------------------------------------------------------------------------------------------------------
    def _ramp(self, dark=0.0) -> list:
        from .kit import mix
        p = self.pal
        if self.name == "blood" and p is self.s.palette("blood"):
            return ["#120003", "#3A0209", "#7E0415", "#B8081E", "#E8222F", "#FFD8CE"]
        if self.black:
            return ["#000000", "#07030F", mix(p.dark, "#000000", 0.5), p.main, p.hot]
        return [mix(p.dark, "#000000", 0.45 + dark * 0.4), mix(p.dark, "#000000", dark * 0.5), p.main, mix(p.main, p.hot, 0.6), p.hot, "#FFFFFF"]

    def stream_art(self, eats=(0.05, 0.30, 0.55, 0.78), seed=3) -> list:
        """The pictures of its body from fresh to dying, for a `river` (asset and wear), a `strand` or a `ribbon`."""
        if self.name == "fire":
            return self.s._fire(self.pal, eats=tuple(max(0.08, e) for e in eats), seed=seed)
        if self.name == "light":
            return [self.s.paint("light-ribbon", 512, list(self.pal.ramp), seed=seed, threads=9)] * 2
        return [self.s.paint(self.kind["art"], 512, self._ramp(), seed=seed, eat=e) for e in eats]

    @property
    def shine(self) -> float:
        """How bright its body is drawn: what glows by itself more, black with a burning rim so much that the rim burns."""
        return {"lightning": 2.4, "light": 2.4, "shadow": 2.6, "blood": 1.05, "poison": 1.1}.get(self.name, 1.3)

    def cloud_art(self, seconds=0.8, seed=3, kind="burst") -> str:
        """Its explosion, simulated."""
        look = "liquid" if self.name in ("shadow", "blood", "poison") and kind == "burst" else self.kind["look"]
        return self.s.fluid(kind, self._ramp(), 1024, 4, seconds, seed=seed, look=look if look != "glow" else "fire", steps=4 if self.kind["look"] != "smoke" else 0, power=1.0)

    def splat(self, seconds=0.9, seed=3) -> str:
        """Its liquid flung apart: thick ropes that bead and tear, with a wet light on them."""
        return self.s.flipbook("liquid-burst", 1024, 4, seconds, self._ramp(), seed=seed)

    @property
    def wet(self) -> bool:
        """Water, blood and poison are liquids: their hits, finishes and throws are simulated in three dimensions."""
        return self.name in ("water", "blood", "poison")

    def pour(self, at, where, kind="burst", size=16, **k) -> str:
        """Real 3D liquid of this element: `s.liquid` in its own colours and as thick as it is. Every element has it; blood is thicker than water, poison is slime, fire is lava."""
        thick, glow = {"water": (0.0, 0.24), "blood": (0.3, 0.08), "poison": (0.5, 0.5), "fire": (0.6, 2.6), "shadow": (0.3, 0.6), "light": (0.1, 3.0), "lightning": (0.0, 2.2)}.get(self.name, (0.0, 0.3))
        return self.s.liquid(at, where, kind, size, **{"palette": self.pal, "thick": thick, "glow": glow, **k})

    # -- what it does ----------------------------------------------------------------------------------------------------
    def trail(self, at, path, power=1.0, width=None, lasts=0.5, rise=None) -> None:
        """Its body streams where something went, in the world: a sword, a fist, a flying thing. path = [(seconds from `at`, place)] or, for a blade,
        [(seconds, inner place, outer place)]."""
        s, p, t0 = self.s, self.pal, self.s.time(at)
        blade = len(path[0]) > 2
        w = width or (max(1.8, 1.05 * sum(math.dist(k[1], k[2]) for k in path) / len(path)) if blade else 3.0)
        if self.name == "fire":
            return s.fire_river(t0, path, power, p, w, lasts, 2.5 if rise is None else rise, tip=round(min(0.35, 0.4 * max(0.05, path[-1][0] - path[0][0])), 3))
        from .kit import _thin
        T = max(0.05, path[-1][0] - path[0][0])
        q = _thin(_round_off([(k[0], tuple(k[1]) if not blade else tuple(a + (b - a) * 0.62 for a, b in zip(k[1], k[2]))) for k in path]), 60)
        head, far = s.point(s._name("flow"), (0, 0, 0)), sum(math.dist(a[1], b[1]) for a, b in zip(q, q[1:]))
        s.move(head, t0, [(round(k[0] - path[0][0], 4), k[1], "linear") for k in q])
        life = round(max(0.06, min(lasts, s.seconds - 0.02 - t0 - T)), 3)
        arts = self.stream_art()
        fall = {"water": -5.0, "blood": -9.0, "poison": -7.0}.get(self.name, 0.6) if rise is None else rise
        glow = self.name in ("lightning", "light")
        w *= {"lightning": 1.5, "wind": 1.5, "blossom": 1.5, "light": 1.2}.get(self.name, 1.1)
        n = max(8, min(24, round(far / (w * 0.8)) + 6))
        base = {"tile": round(w * (4.2 if self.name == "water" else 2.6), 2), "tipSeconds": round(min(0.35, 0.45 * T), 3), "pieces": n, "importance": 9, "widthScale": [[0, 0.12], [0.07, 0.6], [0.2, 1], [0.6, 1.05], [0.86, 0.7], [1, 0.12]], "opacity": [[0, 1], [0.8, 1], [1, 0]], "drift": [0, fall, 0]}
        s.add("river", t0, T, head, f"{self.name}-body", asset=arts[0], wear=arts[1:], width=round(w, 2), lifeSeconds=life, flow=round(-w * (6 if glow else 2.2), 2), sway=round(w * (0.12 if glow else 0.04), 3), brightness=self.shine * (0.8 + 0.2 * power), blend="additive" if glow else "alpha", **base)
        again = self.stream_art(seed=8)
        s.add("river", t0, T, head, f"{self.name}-under", asset=again[0], wear=again[1:], width=round(w * (0.6 if glow else 1.35), 2), lifeSeconds=round(life * 0.8, 3), flow=round(-w * 3.4, 2), sway=round(w * 0.08, 3), brightness=self.shine * (0.9 if glow else 0.62), blend="additive" if glow else "alpha", zOffset=round((0.1 if glow else -0.35) * min(8.0, w), 2), low=False, **{**base, "tile": round(w * (5.6 if self.name == "water" else 3.5), 2), "importance": 6})
        self.bits(t0, T, head, w, power, min(1.0, life * 1.6))
        s.light(t0, T + life * 0.8, head, 3.5 * power, min(60, 14 + 5 * w), p.main, [[0, 1.5 * power], [T, 3.5 * power], [T + life * 0.8, 0]])

    def bits(self, at, seconds, where, size=3.0, power=1.0, life=0.8, burst=0, grain=1.0) -> None:
        """What it throws off: embers, drops, petals, splinters, sparks. `burst` = that many at once instead of a stream, `grain` = how big each is."""
        s, p = self.s, self.pal
        art, look, fall, z = {
            "fire": (s.fleck_art, "glow", 7, 0.07), "water": (None, "drop", -34, 0.09), "blood": (None, "drop", -46, 0.09), "poison": (None, "drop", -26, 0.09), "lightning": (s.streak_art, "streak", 0, 0.05), "light": (s.fleck_art, "glow", 3, 0.06), "ice": (None, "leaf", -20, 0.10), "shadow": (None, "leaf", 3, 0.13), "wind": (s.streak_art, "streak", 0, 0.04), "blossom": (None, "petal", -4, 0.12)}[self.name]
        if look == "drop":
            from .strands import DROP
            art = s.paint(DROP, 128, self._ramp())
        elif look == "leaf":
            art = s.paint("ink-leaf", 256, self._ramp() if self.black else [p.dark, p.main, p.hot, "#FFFFFF", "#FFFFFF"])
        elif look == "petal":
            art = s.paint(PETAL, 128, [p.dark, p.main, p.hot, "#FFFFFF"])
        shine, z = look in ("glow", "streak"), z * grain
        k = dict(asset=art, lifetimeSeconds=[life * 0.5, life * 1.4], speed=[size * 1.2, size * (9 if burst else 4)], spreadDegrees=[180, 180], acceleration=[0, fall, 0], drag=2.6 if look != "petal" else 3.5, space="world", emitter={"shape": "Sphere", "size": [size * 0.6] * 3, "partial": 1}, size=[[0, round(size * z, 3)], [0.6, round(size * z * 0.8, 3)], [1, 0]],
                 opacity=[[0, 1], [0.8, 1], [1, 0]], importance=5, lightInfluence=0, low=False)
        k |= {"orientation": "VelocityParallel", "squash": 0.9} if look in ("drop", "leaf", "streak") else {"rotationDegrees": [-180, 180], "rotationSpeed": [-300, 300]}
        k |= {"color": [[0, "#FFFFFF"], [0.3, p.hot], [1, p.main]], "brightness": 3.0, "lightEmission": 1} if shine else {"color": "#FFFFFF", "brightness": 1.25, "lightEmission": 0.1}
        if burst:
            s.add("burst", at, None, where, f"{self.name}-bits", count=min(400, int(burst)), **k)
        else:
            s.add("stream", at, seconds, where, f"{self.name}-bits", rate=min(220, round(34 * power * (1.6 if look == "petal" else 1))), **k)

    def cut(self, at, where, size=24, angle=0.0, seconds=0.5, power=1.0, flip=False, sweep=205) -> None:
        """A sword cut in this element, facing the viewer: a hard inked crescent, and the element itself racing along the same arc, thrown off and dying
        slowly after it. `angle` turns it on the screen (0 = an arch, 90 = upright, 180 = a bowl)."""
        s, t, S = self.s, self.s.time(at), size
        torn = {"fire": 1.0, "lightning": 1.0, "ice": 1.0, "wind": 0.8, "light": 0.7, "blossom": 0.4, "water": 0.25, "poison": 0.2, "blood": 0.1}.get(self.name)
        s.ink_slash(t, where, S, angle, seconds, self.pal if not self.black else "violet", power, flip, thick=0.17 if torn is not None else 0.18, shards=self.black, front=0.5, torn=torn, bend=0.62 if torn is None else 0.90)
        c, a0, w = s._spot(where), math.radians(angle), -1 if flip else 1
        R, n = S * 0.46, 14
        low, tall = (0.24, 0.80) if torn is None else (0.36, 0.88)  # the stream runs along the back of the drawn cut
        mid = (c[0] + math.sin(a0) * S * low, c[1] - math.cos(a0) * S * low)
        T = min(0.16, seconds * 0.4)
        path = []
        for i in range(n + 1):
            q = i / n
            a = math.radians(90 + angle) + w * math.radians(sweep) * (0.5 - q)
            path.append((round(T * q, 4), (mid[0] + math.cos(a) * R * 1.04, mid[1] + math.sin(a) * R * tall, c[2] + 1.0 + 1.4 * math.sin(math.pi * q))))
        self.trail(t + 0.02, path, power, S * 0.20, max(0.35, seconds * 1.1))

    def hit(self, at, where, power=1.0, size=None, floor=None, way=None, early=0.0) -> None:
        """It lands: its own simulated burst, what it throws off, light, and what it leaves on the ground."""
        s, p, t = self.s, self.pal, self.s.time(at)
        S = size or 7 + 6 * power
        c = s._spot(where)
        s._hurts(t, where, S * 0.7, power)
        if self.name == "fire":
            s.explosion(t, where, S, power, p, floor=floor)
        else:
            T = 0.50 + 0.02 * S
            self.jets(t, where, S * 1.25, round(9 + 4 * power), T, floor)
            if self.wet:  # a real one, simulated: it flies apart in fingers and sheets, falls and runs out over the floor
                self.pour(max(0.0, t - early), where, "burst", S * 1.45 if S < 18 else 26 + 0.25 * (S - 18), power=min(1.3, 0.85 + 0.15 * power))
            if self.name in ("blood", "poison"):  # and the fine splash round it
                s.film(t, T * 1.45, where, self.splat(0.9, 5), S * 2.0, angle=40, brightness=1.1, grow=1.2, front=-2.0, name=f"{self.name}-splat", importance=5)
            elif self.name == "shadow":  # and a cloud that blooms behind them
                s.film(t + 0.03, T * 1.5, where, self.cloud_art(0.8, 5, "ink"), S * 1.7, angle=40, brightness=1.8 if self.black else 1.0, begin=0.34, grow=1.35, front=-0.8, opacity=[[0, 0], [0.05, 0.9], [T, 0.8], [T * 1.5, 0]], name=f"{self.name}-cloud", importance=6, low=False)
            s.star(t, where, S * 1.25, 0.16, p, power=2.2)
            s.glow(t, T, where, S * 2.0, p.main, (0.18 if self.name in ("lightning", "light") and S > 18 else 0.7) * power, 0.5, behind=S * 0.3)  # a big bright one on top of its own bolts is only a cyan sheet
            s.rays(t, where, int(20 * power), S * 0.35, (S * 3, S * 8), (0.10, 0.24), p.hot, 2.0)
            s.light(t, T, where, 7 * power, min(60, S * 3), p.main)
        self.bits(t, None, where, S * 0.42, power, 0.9, burst=int(34 * power) + 8)
        if self.name == "lightning":
            s.bolts(t, 0.45, where, S * 1.6, 6, p)
        ground = (c[0], floor + 0.05, c[2]) if floor is not None else None
        if ground and self.name == "ice":
            s.crystals(t, ground, S * 1.6, 14, 2.2, S * 0.45, palette=p)
            s.frost(t, 2.4, ground, S * 2.4, p)
        elif ground and self.name in ("lightning", "light", "shadow"):
            s.veins(t, 1.0, ground, S * 2.8, p, accent=False)
        elif ground and self.name == "water":
            s.splash(t, ground, S * 1.6, S * 0.8, 1.0, palette=p)
        elif ground and self.name in ("wind", "blossom"):
            s.dust(t, ground, S * 0.6, 12, (S, S * 3), 1.0)
            s.ring(t, ground, S * 2.6, 0.5, p)
        s.shake(t, 0.5 * power, 0.35)

    def jets(self, at, where, size=12, count=11, seconds=0.6, floor=None, seed=1) -> None:
        """Fingers of it that shoot out to all sides, bend down and die: what makes a burst of water look like water and not like a coloured cloud."""
        s, t, (x, y, z), arts = self.s, self.s.time(at), self.s._spot(where), self.stream_art()
        r, glow = stream(s.seed + seed, "jets", str(len(s.layers))), self.name in ("lightning", "light")
        heavy = {"water": 0.50, "blood": 0.62, "poison": 0.55}.get(self.name, 0.10)
        for i in range(count):
            a, lift = 6.283 * (i + r.uniform(-0.35, 0.35)) / count, r.uniform(-0.25, 1.2) if floor is None or y - floor > size * 0.3 else r.uniform(0.15, 1.2)
            far, L = size * r.uniform(0.55, 1.05), seconds * r.uniform(0.32, 0.5)
            bend = r.uniform(-0.5, 0.5)
            path = []
            for k in range(9):
                q = 1 - (1 - k / 8) ** 2.2
                b = a + bend * q
                path.append((round(L * k / 8, 4), tuple(round(v, 3) for v in (x + math.cos(b) * far * q * math.cos(lift), max(y + math.sin(lift) * far * q - heavy * far * q * q, (floor if floor is not None else -1e9) + 0.3), z + math.sin(b) * far * q * math.cos(lift) * 0.8)), "linear"))
            head = s.point(s._name("jet"), (0, 0, 0))
            s.move(head, t, path)
            w = size * r.uniform(0.14, 0.26) * (1.5 if glow or self.name in ("wind", "blossom") else 1.15)
            s.add("river", t, L, head, f"{self.name}-jet", asset=arts[0], wear=arts[1:], width=round(w, 2), lifeSeconds=round(max(0.08, min(seconds * 0.5, s.seconds - t - L - 0.03)), 3), widthScale=[[0, 0.06], [0.22, 0.9], [0.7, 1], [1, 0.12]], opacity=[[0, 1], [0.8, 1], [1, 0]], drift=[0, round(-size * heavy * 0.35, 2), 0], tipSeconds=round(L * 0.5, 3), tile=round(w * 2.6, 2), flow=0, pieces=9, brightness=self.shine, blend="additive" if glow else "alpha",
                  zOffset=0.4, importance=8 if i < 6 else 5, low=None if i < 5 else False)

    def charge(self, at, seconds, who="caster", power=1.0, radius=5.0, height=8.0) -> None:
        """It gathers round somebody: streams of it wind up around the body, bits of it are drawn in, it turns under their feet and lights them from
        below. For a power-up, a stance before the blow, a transformation."""
        s, p, t, T = self.s, self.pal, self.s.time(at), seconds
        home, o = s._where(who)["binding"], list(s._where(who).get("offset", (0, 0, 0)))
        home = home if any(q["id"] == home for q in s.bindings) else "root"
        if any(a["binding"] == home for a in s.actors):  # the place of a victim is the middle of their body
            o[1] -= 3.0
        near = lambda y, z=0.0: (home, (round(o[0], 3), round(o[1] + y, 3), round(o[2] + z, 3)))
        arts, r = self.stream_art(), stream(s.seed, "charge", str(t))
        ahead = -1 if who == "caster" else 1  # nothing may cross their face: in front of them it stays low, behind them it climbs
        glow = self.name in ("lightning", "light")
        for i in range(3):
            n, d = max(14, min(40, round(T * 16))), T - 0.10 * i - 0.02
            first, up = r.uniform(0, 6.28), r.uniform(0, 0.4)
            keys = []
            for j in range(n + 1):
                q = j / n
                a = first + (1 if i % 2 else -1) * 6.283 * (0.9 + T * 0.55) * q ** 1.15
                R = radius * (1.15 - 0.45 * q) * (0.8 + 0.2 * i)
                keys.append((round(q * d, 4), (round(o[0] + math.cos(a) * R, 3), round(o[1] + 0.4 + height * min(1.1, (q * 1.15 + up * (1 - q))) * (1 - 0.72 * max(0.0, math.sin(a) * ahead) ** 0.5), 3), round(o[2] + math.sin(a) * R, 3)), "linear"))
            head = s.point(s._name("wound"), (0, 0, 0), parent=home)
            s.move(head, t + 0.1 * i, keys)
            w = radius * (0.42 - 0.07 * i) * (1.4 if self.name in ("wind", "blossom", "lightning") else 1)
            life = round(max(0.1, min(0.62, s.seconds - t - T - 0.03)), 3)
            s.add("river", t + 0.1 * i, d, head, f"{self.name}-coil", asset=arts[0], wear=arts[1:], width=[[0, 0], [min(0.3, d * 0.3), round(w, 2)], [d, round(w * 1.15, 2)]], lifeSeconds=life, widthScale=[[0, 0.1], [0.1, 0.6], [0.25, 1], [0.8, 0.7], [1, 0.1]], opacity=[[0, 1], [0.8, 1], [1, 0]], tipSeconds=round(min(0.4, d * 0.3), 3), tile=round(w * (4.2 if self.name == "water" else 2.6), 2), flow=round(-w * 2, 2), pieces=22, brightness=self.shine * power, blend="additive" if glow else "alpha", importance=9 - i, low=None if i < 2 else False)
        ground = near(0.08)
        s.whirlpool(t, T, ground, radius * 4.4, self._ramp() if self.black else p, 0.7 * power)
        s.pool(t, T, ground, radius * 3, p, (0.45 if self.name == "fire" else 1.0) * power, 0.8)
        s.pull(t, T, near(height * 0.4), radius * 3, 34 * power, p.hot)
        self.bits(t, T, near(2.0), radius * 0.8, 1.2 * power, 0.9)
        if self.name == "lightning":
            s.bolts(t, T, near(3.5, -2.6 * ahead), radius * 2.2, 5, p)
        if self.name == "fire":
            s.fire(t, T, near(0.1), height * 0.62, p, 0.7 * power, wide=2.4, behind=3.6)  # low and broad behind them, whichever side the camera is on: a tall one grows out of their head
        s.light(t, T, near(2.5, radius * 0.6), 4 * power, min(60, radius * 7), _pale(p.main))  # half white, or a coloured light paints their clothes in another colour
        s.shake(t, 0.25 * power, T)

    def in_hand(self, at, seconds, hand="right", size=2.4, power=1.0) -> None:
        """A little of it in somebody's hand: it curls round the fist, throws off bits and lights them. `hand` = "right" or "left" of the caster, or the name of any point. For a threat before the
        blow, a stance, and the last picture of a film: whoever has won still has it in them."""
        s, p, t = self.s, self.pal, self.s.time(at)
        T, h = min(seconds, s.seconds - t - 0.05), s.hand(hand) if hand in ("right", "left") else hand
        if self.name in ("lightning", "light"):
            s.bolts(t, T, h, size * 1.5, 4, p)
        n, r = max(10, round(T * 14)), stream(s.seed, "in-hand", str(t))
        for i in range(3):
            a0 = r.uniform(0, 6.28)
            head = s.point(s._name("wound"), (0, 0, 0), parent=h)
            s.move(head, t + 0.05 * i, [(round((T - 0.1) * j / n, 4), (round(math.cos(a0 + 9.0 * T * j / n * (1 - 2 * (i % 2))) * size * (0.55 - 0.08 * i), 3), round((0.55 - 0.45 * i) * size * math.sin(2.1 * j / n * T + a0) * 0.6, 3), round(math.sin(a0 + 9.0 * T * j / n * (1 - 2 * (i % 2))) * size * (0.55 - 0.08 * i), 3)), "linear") for j in range(n + 1)])
            arts = self.stream_art()
            s.add("river", t + 0.05 * i, T - 0.1, head, f"{self.name}-curl", asset=arts[0], wear=arts[1:], width=[[0, 0], [min(0.2, T * 0.3), round(size * 0.24, 2)], [T - 0.1, round(size * 0.24, 2)]], lifeSeconds=round(max(0.1, min(0.34, s.seconds - t - T)), 3), widthScale=[[0, 0.1], [0.3, 1], [0.8, 0.7], [1, 0.1]],
                  opacity=[[0, 1], [1, 0.9]], brightness=round(self.shine * 1.1 * power, 3), blend="alpha" if self.black else "additive" if self.name in ("fire", "lightning", "light") else "alpha", importance=6)
        self.bits(t, T, h, size * 0.4, 1.1 * power, 0.6, grain=0.8)
        s.glow(t, T, h, size * 2.6, p.main, 0.8 * power, 0.6, behind=0.6)
        s.light(t, T, h, 3 * power, 16, _pale(p.main), [[0, 0], [min(0.2, T * 0.3), 3 * power], [T, 3 * power]])

    def unmake(self, who, at, seconds=1.6, power=1.0, way=(6, 3, -4), up=False) -> None:
        """Somebody comes apart into this element: into petals, embers, drops of water or blood, sparks, smoke; ice shatters them. It eats them from the head down (`up=True`: from the feet, their
        face last) behind a glowing edge for half of `seconds`, while the wind takes along `way` what is gone. The stand-in is gone from then on (in the game, hide your real character at that moment)."""
        s, p, t = self.s, self.pal, self.s.time(at)
        if self.name == "ice":
            return s.shatter_body(who, t, p, power)
        T = min(seconds, s.seconds - t - 0.05)
        E = 0.5 * T
        for a in s.actors:
            if a["binding"] == who:
                a["visible"][1] = min(a["visible"][1], t + E)
                a["eaten"] = {"at": [round(t, 3), round(t + E, 3)], "up": bool(up), "color": p.hot}
        c = s._place_at(who, t) if who != "caster" else s._spot((who, (0, 3, 0)))
        r, grain = stream(s.seed, "unmake", str(who), str(round(t, 3))), {"blossom": 4.0, "ice": 2.0, "shadow": 2.0}.get(self.name, 1.6)
        for y in (2.0, 1.2, 0.3, -0.7, -1.7, -2.6):  # each part flies off when its turn comes
            d = E * ((y + 3.4) if up else (3.0 - y)) / 6.4
            spot = (round(c[0], 3), round(c[1] + y, 3), round(c[2], 3))
            self.bits(t + d, None, spot, 1.4, power, T * 0.75, burst=int(20 * power), grain=grain)
            self.bits(t + d, max(0.1, T * 0.25), spot, 1.7, 1.2 * power, T * 0.7, grain=grain)
        for i in range(3):  # and streams of it carry them away
            a, y = r.uniform(-1, 1), (1.6 - 1.7 * i) * (-1 if up else 1)
            path = [(T * 0.50 * k / 8, (c[0] + way[0] * (k / 8) ** 1.3 * 1.6 + 1.2 * math.sin(k * 0.9 + 2 * i), c[1] + y + way[1] * (k / 8) * (1.4 + 0.3 * a) + 0.8 * math.sin(k * 1.3 + i), c[2] + way[2] * (k / 8) * 1.4 + 1.2 * math.cos(k * 0.8 + 2 * i))) for k in range(9)]
            self.trail(t + E * (0.25 + 0.25 * i), path, 0.8 * power, 1.5, T * 0.42, 1.5)
        s.light(t, T * 0.7, (c[0], c[1], c[2] + 2), 8 * power, 34, p.main)

    def sever(self, who, at, open=0.5, angle=28, eye=None, power=1.0, lasts=1.7, high=0.5) -> None:
        """The cut that is only felt later: a white line through somebody, a pause of `open` seconds, then they slide apart along it, and this element pours out of the wound and takes both halves
        with it. "He gets cut after a pause", "one slash, he falls in two". Show it close (see `s.cut_body`); a `screen_cut` or `finish` may follow, never cover it."""
        s, t = self.s, self.s.time(at)
        s.cut_body(who, t, open, angle, eye, self.pal, power, lasts, high)
        c = s._place_at(who, t)
        grain = {"blossom": 4.0, "ice": 2.0, "shadow": 2.0}.get(self.name, 1.4)
        T, spot = t + open, (round(c[0], 3), round(c[1] + high, 3), round(c[2] - 0.6, 3))
        left = min(lasts, s.seconds - T - 0.05)
        q, side = math.radians(angle), 1 if (eye is None or eye[2] > c[2]) else -1
        look = (c[0], c[1], c[2] + 14) if eye is None else eye  # what sprays goes behind them: two halves with a gap between them are the picture, nothing may lie over it
        away = [(c[0] - look[0]), (c[2] - look[2])]
        far = math.hypot(*away) or 1.0
        away = [2.2 * x / far for x in away]
        self.bits(T, None, (round(spot[0] + away[0], 3), spot[1], round(spot[2] + away[1], 3)), 1.6, power, min(0.9, left), burst=int(30 * power), grain=grain)
        if left > 0.7:
            self.bits(T + 0.40, max(0.1, left * 0.5), (round(spot[0] + away[0], 3), spot[1], round(spot[2] + away[1], 3)), 1.4, 1.2 * power, min(1.0, left * 0.6), grain=grain)
        s.light(T - 0.12, min(1.1, left + 0.1), (round(c[0] - away[0] * 1.8 + 2.5, 3), round(c[1] + 3.5, 3), round(c[2] - away[1] * 1.8, 3)), 4.0, 15, "#FFF0E2")  # so that it can be read on a dark night
        s.light(T - 0.12, min(1.1, left + 0.1), (round(c[0] + away[0] * 1.6, 3), round(c[1] + 4.0, 3), round(c[2] + away[1] * 1.6, 3)), 6.0, 13, self.pal.hot)
        spot = (round(spot[0] + 0.45 * away[0], 3), spot[1], round(spot[2] + 0.45 * away[1], 3))
        for i in range(2):  # it shoots out along the cut, to both sides, and falls
            k, w = (1, -1, 1, -1)[i] * side, 0.6 + 0.25 * i
            path = [(0.030 * j, (spot[0] + k * math.cos(q) * j * 0.95 * w, spot[1] + k * side * math.sin(q) * j * 0.95 * w + 0.24 * j * (1 + 0.5 * i) - 0.040 * j * j, spot[2] - 0.12 * j * (i - 1.5))) for j in range(11)]
            self.trail(T + 0.03 * i, path, 0.9 * power, 1.5 - 0.2 * i, min(0.55, left * 0.5))
        gone = T + min(0.95, left * 0.62)  # and what fell is taken apart by it
        if s.seconds - gone > 0.3:
            for dx, dy in ((-math.copysign(2.6, math.sin(q) or 1) * side, -2.0), (0.4, -2.2)):
                self.bits(gone, min(0.7, s.seconds - gone - 0.05), (round(c[0] + dx, 3), round(c[1] + dy, 3), c[2]), 2.2, 1.6 * power, 0.9, grain=grain)

    def throw(self, at, a, b, width=6.0, seconds=0.9, power=1.0) -> None:
        """A roaring stream of it from one place to another, that ends in a hit."""
        s, t = self.s, self.s.time(at)
        if self.name in ("blood", "blossom"):  # neither burns nor shines: thick gushes, one after the other, each on a way of its own
            A, B, n, r = s._spot(a), s._spot(b), 8, stream(s.seed, "gush")
            L = math.dist(A, B) or 1.0
            side = ((B[2] - A[2]) / L, 0.0, -(B[0] - A[0]) / L)
            fly = min(0.24, 0.06 + L / 160)
            count = max(4, round(seconds / 0.11))
            for i in range(count):
                k, out, up = i * (seconds - fly) / count, r.uniform(-0.55, 0.55) * width, r.uniform(-0.35, 0.60) * width
                path = [(round(fly * q / n, 4), tuple(A[j] + (B[j] - A[j]) * q / n + (side[j] * out + (up if j == 1 else 0)) * math.sin(math.pi * q / n) for j in range(3))) for q in range(n + 1)]
                self.trail(t + k, path, power * (1.2 - 0.1 * (i % 3)), width * (0.95 - 0.13 * (i % 4)), 0.34)
            self.bits(t, seconds, a, width * 0.35, power)
        elif self.name in ("fire", "poison", "ice", "shadow", "wind", "water"):
            s.breath(t, seconds, a, b, width, self.pal if not self.black else self._ramp(), power)
        else:
            s.ray(t, seconds, a, b, width * 0.7, self.pal, power)
        if self.wet:
            self.pour(t, a, "jet", toward=b, who=b if isinstance(b, str) and b != "caster" else None)
        self.hit(t + 0.22, b, 0.8 * power, width * 1.7)

    def ball(self, at, hold, to, hit, size=16, fly=0.7, power=1.0, arc=0.16, who=None, bursts=True, press=0.0) -> float:
        """A big ball of this element: it gathers at `hold` (a place, or the name of a point such as a hand) from `at`, is thrown and bursts on `to` exactly at `hit`. `size` = its width in studs:
        3 in a hand, 9 over the head, 20 as big as a house. Water, blood and poison are one body of real simulated liquid; fire, light, lightning, shadow, ice and wind a boiling ball. `fly` =
        seconds in the air. `press` = 0.13: it stands still on them for that long after the hit, then it bursts (the same `press` for `send_flying`). `who` = the one it hits, who is lit so that everybody sees them in it. Its streams, wake and blow are included; `power.finish` at `hit` adds the crater and the
        impact frame: for a last blow give `bursts=False` here and call `power.finish(hit, to, ...)`. Returns the moment it leaves the hand: the throwing pose, a shake and a cut belong there."""
        s, p, t, h = self.s, self.pal, self.s.time(at), self.s.time(hit)
        go = h - fly
        if self.wet:
            thick, glow = {"blood": (0.3, 0.08), "poison": (0.5, 0.7)}.get(self.name, (0.0, 0.6))
            s.ball(t, hold, to, h, size, fly, p, power, arc, thick, glow, who, bursts, press=press)
        else:
            s.ball(t, hold, to, h, size, fly, p, power, arc, who=who, bursts=False, liquid=False, press=press)
            s.sun(t, h + press - t, s._ball["body"], [(0, size * 0.1, "back-out"), (0.4, size * 1.0), ((go - t) * 0.7, size * 1.62, "ease-in-out"), (go - t, size * 1.8), (h - t, size * 1.8), *([(h + press - t, size * 1.9, "expo-out")] if press else [])], p, power)
            next(l for l in reversed(s.layers) if l["id"].startswith("sun") and l["kind"] == "card")["opacity"] = [[0, 0], [0.06, 1], [round(h + press - t, 3), 1]]  # whole until it lands
            h += press
            if press and s.seconds - h > 0.7:  # and it goes up in one great light that fills the picture, behind whoever is thrown out of it
                c = s._ball["way"][-1][1]
                L2 = min(1.0, s.seconds - h - 0.12)
                s.sun(h - 0.03, L2, c, [(0, size * 2.3), (0.16, size * 3.8, "expo-out"), (L2, size * 4.6, "ease-out")], p, (0.75 if self.name in ("lightning", "light") else 1.0) * power, behind=round(size * 0.9, 2))  # far behind them: they stay a dark shape before it
                next(l for l in reversed(s.layers) if l["id"].startswith("sun") and l["kind"] == "card")["opacity"] = [[0, 1], [0.12, 1], [0.32 * L2, 0.75], [0.56 * L2, 0.3], [0.85 * L2, 0], [L2, 0]]
                s.ring(h - 0.02, c, size * 5, 0.5, p, flat=False)
                s.ring(h + 0.26, c, size * 6.5, 0.6, p, flat=False)
                s.feathers(h - 0.01, (c[0], c[1] * 0.6, c[2]), size * 3.0, 0.85, 11, 200, p, 1.7 * power, second=False)  # it is not the same ball, only larger: it is torn open into tongues that leave the picture
                foot = (c[0], 0.0, c[2])  # and it stands up as a column, long after the flash: the blow has to last
                if self.name == "fire":
                    s.fire(h + 0.14, min(1.5, s.seconds - h - 0.2), foot, size * 2.4, p, 1.2 * power, wide=1.1, behind=4)
                elif self.name == "lightning":
                    for d, k in ((0.42, 0.9), (0.68, 0.6)):
                        s.strike(h + d, foot, size * 4.4, k * power, p, size * k, 2, crack=False)
                else:
                    s.beam(h + 0.12, min(1.3, s.seconds - h - 0.2), foot, size * 5, size * 0.9, p, 1.9 * power)
        way = s._ball["way"]
        r = stream(s.seed, "ball", str(t))
        A, back = way[0][1], (go - t)
        for i in range(max(2, min(5, round(back / 0.4)))):  # streams climb out of the ground and wind up into it
            t1, T1 = t + 0.06 + 0.36 * i, 0.62
            if t1 + T1 > go:
                break
            a0, side, path = r.uniform(0, 6.28), 1 if i % 2 else -1, []
            for j in range(25):
                q = j / 24
                a, R = a0 + side * 4.4 * q, size * (1.05 - 0.62 * q)
                path.append((round(T1 * q, 4), (A[0] + math.cos(a) * R, max(0.4, A[1] * (0.05 + 0.95 * q ** 1.3)), A[2] + math.sin(a) * R)))
            self.trail(t1, path, 0.8 * power, size * 0.13, 0.35)
        h = s._ball["hit"] + press  # the moment it goes off
        flight = [k for k in way if go - 0.001 <= k[0] <= s._ball["hit"] + 0.001]
        for dx, dy, w in ((0, 0, 0.42), (0.24, 0.20, 0.2), (-0.24, -0.16, 0.2)):  # what it drags behind it
            L = math.hypot(flight[-1][1][0] - flight[0][1][0], flight[-1][1][2] - flight[0][1][2]) or 1.0
            n = (-(flight[-1][1][2] - flight[0][1][2]) / L, (flight[-1][1][0] - flight[0][1][0]) / L)
            lag = 0.42 * size  # it hangs behind the ball, never in front of it
            self.trail(go, [(round(k[0] - go, 4), (k[1][0] + n[0] * dx * size - n[1] * lag, k[1][1] + dy * size, k[1][2] + n[1] * dx * size + n[0] * lag)) for k in flight], power, size * w, 0.32)
        self.bits(go, fly, s._ball["body"], size * 0.6, 1.2 * power, 0.7)
        s.shake(go, 0.7 * power, 0.35)
        if bursts:
            B = way[-1][1]
            s.star(h, B, size * 2.2, 0.2, p, power=2.4)
            if self.wet:
                s.shake(h, 1.6 * power, 0.8)
                s.splash(h + 0.03, (B[0], 0.0, B[2]), size * 2.6, size * 1.2, 1.1, 1.1 * power, palette=p)
                self.bits(h, None, B, size * 0.5, 1.6 * power, 1.2, burst=120)
                s.ring(h + 0.03, (B[0], max(0.4, B[1] - size), B[2]), size * 4, 0.55, p)
            else:
                self.hit(h, B, 1.4 * power, size * 1.8, 0.0 if B[1] < size else None)
        return go

    def send_flying(self, who, at, **k) -> tuple:
        """The one who is hit, thrown out of the blow in plain sight, with a wake of this element: `s.send_flying` in its colours. Film it with `s.flying_shot(who)`. Returns (when they land, where)."""
        return self.s.send_flying(who, at, **{"element": self, "side": 1, **k})

    # -- fast moves: nobody walks, everybody is simply somewhere else ------------------------------------------------------
    def blink(self, who, at, to, seconds=0.07, face=None, bends=2, power=1.0, ghost=0.10, arc=0.0) -> float:
        """GONE, AND THERE: a flash step. At `at` somebody is not where they were; `seconds` later they stand at `to` (studs, their feet for the caster, their middle for a victim) and look at
        `face` (a name or a place). This element jumps along the way with `bends` corners in it, and a body of light stays behind for `ghost` seconds where they were, in the pose they had.
        For teleports, dashes, "he is suddenly behind them", "too fast to see". Several in a row, each sooner than the last, with a `cut` at every end, and somebody is hit from
        all sides at once. Call `act` and `react` first. `arc` = studs the way rises in its middle. Returns the moment they are there."""
        from .kit import np_unit
        s, p, t = self.s, self.pal, self.s.time(at)
        caster = who == "caster"
        a = s._place_at(who, max(0.0, t - 0.002))
        home, up = s._spot(who), 3.0 if caster else 0.0
        b = tuple(s._place_at(to, t) if isinstance(to, str) else to)
        r, far = stream(s.seed, "blink", who, str(t)), math.dist(a, b)
        side = np_unit((-(b[2] - a[2]), 0.0, b[0] - a[0] + 1e-6))
        road = [a]
        for i in range(bends):  # left, right, left: lightning does not go straight, and the eye follows corners better than a line
            f, w = (i + 1) / (bends + 1), (1 if i % 2 else -1) * far * float(r.uniform(0.10, 0.17))
            road.append(tuple(a[k] + (b[k] - a[k]) * f + side[k] * w + (arc * math.sin(math.pi * f) if k == 1 else 0.0) for k in range(3)))
        road.append(b)
        turn = None
        old = self._yaw(who, t)
        if face is not None:
            f = s._place_at(face, t + seconds) if isinstance(face, str) else face
            yaw = math.degrees(math.atan2(b[0] - f[0], b[2] - f[2]))
            yaw = old + (yaw - old + 180) % 360 - 180
            base = 0.0 if caster else float(s._stand_in(who)["rotation"][1])
            turn = [(0, (0, old - base, 0)), (seconds * 0.5, (0, yaw - base, 0), "linear"), (seconds, (0, yaw - base, 0), "linear")]
            s.__dict__.setdefault("_yaws", {}).setdefault(who, []).append((t, yaw))
        if ghost:
            self._ghost(who, t, a, up, old, ghost)
        if caster:
            s._caster()
            next(q for q in s.bindings if q["id"] == "caster")["allowDrive"] = True
        n = len(road) - 1
        s.move(who, t, [(seconds * i / n, tuple(round(q[k] - home[k], 3) for k in range(3)), "linear") for i, q in enumerate(road)], turn=turn, hover={})
        high = [(q[0], q[1] + up, q[2]) for q in road]
        if far > 1.5:
            T = max(0.05, seconds * 0.8)
            self._dash(t, [(T * i / n, q) for i, q in enumerate(high)], power, 2.6, 0.20)
        for q, when, k in ((high[0], t, 0.8), (high[-1], t + seconds, 1.0)):
            s.star(when, q, 8 * power * k, 0.12, p, power=2.0)
            self.bits(when, None, q, 2.0, 0.9 * power, 0.45, burst=int(26 * power * k))
        if b[1] < 4 + up and a[1] < 4 + up:
            s.dust(t, (a[0], 0.2, a[2]), 2.2, 5, (8, 20), 0.5)
            s.dust(t + seconds, (b[0], 0.2, b[2]), 2.2, 5, (8, 20), 0.5)
        s.light(t, seconds + 0.16, high[-1], 7 * power, 24, p.main)
        return t + seconds

    def _dash(self, t, path, power, width, lasts) -> None:
        """What stays in the air where somebody shot through it. Lightning is one bolt from corner to corner that thins and strikes again; everything else streams."""
        if self.name != "lightning":
            self.trail(t, path, power, width * power, lasts)
            return self.trail(t + 0.02, [(q, (v[0], v[1] + 0.9 * (1 if i % 2 else -1), v[2])) for i, (q, v) in enumerate(path)], power, 0.42 * width * power, lasts * 1.3)
        s, p = self.s, self.pal
        for i, ((q0, a), (q1, b)) in enumerate(zip(path, path[1:])):
            to, far = [round(b[k] - a[k], 3) for k in range(3)], math.dist(a, b)
            if far < 0.5:
                continue
            for n, (late, k) in enumerate(((0.0, 1.0), (0.07, 0.55))):  # it strikes, and strikes once more, thinner
                T = max(0.05, lasts * (1.0 if n else 0.6) + (path[-1][0] - q0) * 0.5)
                s.add("bolt", t + q0 + late, T, a, "dash", to=to, segments=max(8, min(26, round(far * 1.1))), roughness=0.13, branches=max(2, min(8, round(far / 4))), branchDepth=1, branchLength=0.30, branchAngleDegrees=46, strands=1, variants=4,
                      restrikeRate=0 if n else 30, width=[[0, 0.20 * width * power * k], [T, 0.02]], haloWidth=5, haloOpacity=0.6, color="#FFFFFF", haloColor=p.main if (i + n) % 2 == 0 else p.accent, opacity=[[0, 1], [T * 0.5, 1], [T, 0]], importance=9)
        head = s.point(s._name("dash"), path[0][1])
        s.move(head, t, [(q, tuple(round(v[k] - path[0][1][k], 3) for k in range(3)), "linear") for q, v in path])
        self.bits(t, max(0.05, path[-1][0]), head, 2.0, power, 0.45)

    def flurry(self, who, times, by="caster", reach=5.0, size=15, eye=None, power=1.0, come=0.14, wait=0.14) -> list:
        """HE IS EVERYWHERE: one man who cuts somebody from every side at once. At each of `times` (make the gaps shrink: 0.23, 0.16, 0.11, 0.09 s) `by` blinks to another side of `who`, never before them as seen from `eye` (where your
        camera stands), a cut of this element goes through them, a little bigger than the last, and it tears them round another way each time: they are hit, they do not stand there. Give `by` the swings with `act` or `react` at the same moments.
        The first step ends at their back, seen from where `by` came from, and is held for `wait` seconds before the first cut: they still look at the empty place. `come` = how long that step takes. Gives back the moments. After it: `launch`, `finish`, or a breath and `sever`."""
        s, ts = self.s, [self.s.time(q) for q in times]
        c = s._place_at(who, ts[0])
        e = eye or (c[0] + 9.0, 3.0, c[2] + 12.0)
        front = math.degrees(math.atan2(e[0] - c[0], e[2] - c[2]))
        floor = 0.0 if by == "caster" else s._place_at(by, ts[0])[1]
        reel, way = ("reel-left", "reel-right", "doubled", "reel-back"), [0.0, 0.0]
        me = s._place_at(by, max(0.0, ts[0] - come - wait - 0.03))
        back = math.degrees(math.atan2(c[0] - me[0], c[2] - me[2]))  # the far side of them
        flip = -1 if math.sin(math.radians(back - front)) > 0 else 1  # the next cut comes from the other side of the picture, whichever that is
        keys, going, turns, was = [], [(0, (0, 0, 0), "expo-out")], [(0, (0, 0, 0), "expo-out")], 0.0
        for i, t in enumerate(ts):
            a = math.radians(back if not i else front + flip * (112, -98, 72, -128, 140, -76, 95, -110)[(i - 1) % 8])
            spot = (c[0] + reach * math.sin(a), floor, c[2] + reach * math.cos(a))
            step = come if not i else min(0.05, 0.4 * (t - ts[i - 1]))
            self.blink(by, max(0.0, t - step - (0.03 if i else wait)), spot, step, face=c, bends=1, power=(1.0 if not i else 0.75) * power, ghost=0.16 if not i else 0)
            self.cut(t, (c[0], c[1] + 0.6, c[2]), size * (1 + 0.09 * i), (-22, 155, 62, -38, 128, 12, 100, -60)[i % 8], 0.22, (0.85 + 0.07 * i) * power, flip=i % 2 == 1)
            s.star(t, c, size * 0.42, 0.10, self.pal, power=2.2)
            s.shake(t, (0.35 + 0.1 * i) * power, 0.16)
            keys.append((t + 0.03, reel[i % 4], "expo-out"))
            way = [way[0] - math.sin(a) * 0.55, way[1] - math.cos(a) * 0.55]
            was = (34, -30, 12, -22)[i % 4]
            gap = (ts[i + 1] - t) * 0.9 if i + 1 < len(ts) else 0.14
            q = t - ts[0]
            going += [(round(q + 0.034, 3), (round(way[0], 3), 0, round(way[1], 3)), "linear"), (round(q + gap, 3), (round(way[0] * 1.04, 3), 0, round(way[1] * 1.04, 3)), "expo-out")]
            turns += [(round(q + 0.034, 3), (0, was, 0), "linear"), (round(q + gap, 3), (0, was * 1.1, 0), "expo-out")]
        home = s._spot(who)
        s.move(who, ts[0], [(q, tuple(round(c[k] - home[k] + v[k], 3) for k in range(3)), z) for q, v, z in going], turn=turns, hover={})
        self._then(who, ts[0], keys)
        return ts

    def _yaw(self, who, t) -> float:
        was = [y for q, y in self.s.__dict__.get("_yaws", {}).get(who, []) if q < t - 1e-4]
        return was[-1] if was else (0.0 if who == "caster" else float(self.s._stand_in(who)["rotation"][1]))

    def _ghost(self, who, t, at, up, yaw, seconds) -> None:
        """A body of light in the pose somebody had."""
        from .kit import POSES, mix
        s = self.s
        if who == "caster":
            keys = [(k["t"], k["pose"]) for k in s._clip["keys"]] if s._clip else []
        else:
            a = s._stand_in(who)
            keys = [(k[0], k[1]) for k in a.get("acts") or []] or [(0.0, a["pose"])]
        had = [q for k, q in keys if k <= t + 0.03]
        name = s._name("ghost")
        s.victim(name, (at[0], at[1] + up, at[2]), seconds, t, pose=had[-1] if had else POSES["ready"], color=mix(self.pal.main, self.pal.dark, 0.72), glow=0, floats=0, turn=(0, yaw, 0), mood="calm")
        s._stand_in(name)["still"] = True
        mid = (at[0], at[1] + up, at[2])
        if self.name == "lightning":  # it is not a doll in another colour: the power that is left is jumping about in it
            s.bolts(t, seconds, mid, 7, 5, self.pal, rate=30, fat=0.8)
        self.bits(t + seconds * 0.7, None, mid, 2.6, 1.0, 0.35, burst=34)

    def launch(self, who, at, high=24, seconds=0.5, press=0.08, power=1.0, by="caster") -> float:
        """KICKED INTO THE SKY: an uppercut, a rising kick, a rising slash. At `at` it touches them, they fold round it for `press` seconds, then they shoot up `high` studs, fast first and hanging at
        the top, turning over, with this element behind them. They hang there until `smash` brings them down. Film it from the side and low, then from above. Returns when they hang."""
        s, p, t = self.s, self.pal, self.s.time(at)
        c, home = s._place_at(who, max(0.0, t - 0.002)), s._spot(who)
        off = lambda y, x=0.0: (round(c[0] - home[0] + x, 3), round(c[1] - home[1] + y, 3), round(c[2] - home[2], 3))
        u = t + press
        s.move(who, t, [(0, off(0), "expo-out"), (0.034, off(0.7), "linear"), (press, off(0.8), "expo-out"), (press + seconds, off(high), "ease-in-out"), (press + seconds + 0.5, off(high + 0.5))],
               turn=[(0, (0, 0, 0)), (press, (-16, 0, 6), "linear"), (press + seconds * 0.45, (-290, 20, 12), "linear"), (press + seconds, (-430, 34, 16), "ease-out"), (press + seconds + 0.5, (-472, 40, 18))], hover={})
        self._then(who, t, [(t + 0.034, "doubled", "expo-out"), (u + 0.03, "doubled"), (u + 0.14, "flung", "back-out"), (u + seconds, "hung", "ease-in-out")])
        b = s._place_at(by, t) if by and (by != "caster" or s.caster_at is not None) else c
        d = math.hypot(b[0] - c[0], b[2] - c[2]) or 1.0
        front = (c[0] + 0.9 * (b[0] - c[0]) / d, c[1] + 0.7, c[2] + 0.9 * (b[2] - c[2]) / d)  # where the foot meets them: the light belongs on that spot, not on their knees
        self.hit(t, front, 0.8 * power, 7 * power)
        s.ring(u, (c[0], 0.3, c[2]), 30 * power, 0.4, p)
        s.dust(u, (c[0], 0.2, c[2]), 5, 12, (14, 34), 0.9)
        s.debris(u, (c[0], 0, c[2]), 16, (0.2, 1.0), (22, 52), 0.9, life=(0.45, 0.75), radius=3)
        self._dash(u + 0.02, [(seconds * 0.6 * q, (c[0], c[1] - 2.5 + (high - 1) * (1 - (1 - q) ** 3), c[2])) for q in (0, 1.0)], power, 3.6, 0.35)
        self.bits(u, seconds, who, 2.0, power, 0.6)
        s.shake(t, 0.8 * power, 0.25)
        return u + seconds

    def smash(self, who, at, size=34, seconds=0.18, press=0.08, power=1.2, bounce=True) -> tuple:
        """SMASHED OUT OF THE SKY INTO THE GROUND: the end of an air combo. At `at` the blow touches them in the air, holds for `press`, and `seconds` later they are in the floor, a comet of this element:
        then the whole `finish` goes off where they land, a crater with them lying in its middle (`bounce`: thrown up once more first). Let the one who does it swing ("slash-down", "slam") at `at`.
        Film the touch close, and cut at the landing to a low, wide view. Returns (the moment it lands, where)."""
        s, t = self.s, self.s.time(at)
        c, home = s._place_at(who, max(0.0, t - 0.002)), s._spot(who)
        D, land = size * 0.76 * 0.30, t + press + seconds
        off = lambda y: (round(c[0] - home[0], 3), round(y - home[1], 3), round(c[2] - home[2], 3))
        bed = 0.9 - D * 0.72
        keys = [(0, off(c[1]), "expo-out"), (0.034, off(c[1] - 0.8), "linear"), (press, off(c[1] - 1.0), "ease-in"), (press + seconds, off(0.9), "linear")]
        keys += [(press + seconds + 0.13, off(0.9), "ease-out"), (press + seconds + 0.28, off(0.9 + 4.2), "ease-in"), (press + seconds + 0.50, off(bed), "linear"), (press + seconds + 0.6, off(bed))] if bounce else [(press + seconds + 0.10, off(bed), "linear"), (press + seconds + 0.3, off(bed))]
        end = press + seconds
        s.move(who, t, keys, turn=[(0, (-112, 40, 18)), (press, (-80, 30, 8), "ease-out"), (end, (-90, 20, 0), "linear"), (end + 0.13, (-90, 20, 0), "linear"), (end + 0.28, (-150, 40, 20), "linear"), (end + 0.50, (-270, 50, 0), "ease-out"), (end + 0.6, (-270, 50, 0))], hover={})
        self._then(who, t, [(t + 0.034, "reel-back", "expo-out"), (t + press, "reel-back"), (t + press + 0.06, "flung", "ease-out"), (land - 0.02, "flung"), (land + 0.03, "sprawled", "expo-out"), (land + 0.13, "sprawled"), (land + 0.26, "flung", "back-out"), (land + 0.52, "sprawled", "back-out")])
        self.hit(t + 0.034, (c[0], c[1] + 0.6, c[2]), 0.7 * power, 9)  # two pictures of steel on them before the light covers it
        self.cut(t, (c[0], c[1] + 0.5, c[2]), 24, -58, 0.26, power)  # the biggest arc of the move goes along the blade
        s.shake(t, 1.0 * power, 0.2)
        down = [(press, (c[0], c[1] + 2.0, c[2])), (press + seconds, (c[0], 1.5, c[2]))]
        self._dash(t + press * 0.6, [(q * 0.8, v) for q, v in down], power * 1.3, 6.5, 0.34)
        ground = (c[0], 1.5, c[2])
        before = len(s.layers)
        self.finish(land, ground, size, power, cuts=False, body=True)
        for l in s.layers[before:]:  # whoever fell is the one thing to see in the white: everything that blazes there burns behind them
            if l["kind"] == "card" and l.get("faceCamera") and l["id"].split("-")[0] != "ink":
                l["zOffset"] = round(max(-20.0, l.get("zOffset", 0) - 9), 2)
            elif l["kind"] == "card" and l["id"].split("-")[0] in ("ring", "veins") and l.get("durationSeconds"):  # flat light on a floor that is a hole by now: over before one looks down into it
                start = s.marks[l["startMarker"]] + l.get("offsetSeconds", 0.0)
                k = min(1.0, max(0.06, land + 0.44 - start) / l["durationSeconds"])
                l["durationSeconds"] = round(l["durationSeconds"] * k, 4)
                for a, v in l.items():
                    if isinstance(v, list) and v and all(isinstance(q, list) and isinstance(q[0], (int, float)) for q in v):
                        l[a] = [[round(q[0] * k, 4), *q[1:]] for q in v]
        s.glow(land + 0.13, 0.14, (c[0], 3.0, c[2]), size * 0.42, "#FFFFFF", 2.2, 1.0, behind=7)  # a white heart, or it is one flat colour
        if bounce:
            s.dust(land + 0.50, (c[0], 0.9 + bed - 0.9, c[2]), 4, 9, (8, 22), 0.9)
        return land, (c[0], 0.0, c[2])

    def _then(self, who, t, keys) -> None:
        """From `t` on they do this; what they did before stays."""
        s = self.s
        if who == "caster":
            return
        a = s._stand_in(who)
        was = [k for k in a.get("acts") or [[0.0, a["pose"]]] if k[0] < t - 0.01]
        moods = [k for k in a.get("moods") or [] if k[0] < t - 0.02]
        hold = [round(t - 0.004, 3), was[-1][1] if was else a["pose"]]
        s.react(who, keys)
        a["acts"], a["moods"] = [*was, hold, *a["acts"]], moods + a["moods"]

    def finish(self, at, where, size=36, power=1.3, floor=0.0, palette=None, cuts=None, wound="crater", body=False) -> None:
        """The blow that ends it: a drawn impact frame, one great cut across the whole picture, its biggest burst, a wound in the ground, and what is left
        of it in the air afterwards (on a sea stage the water is thrown up instead). Give it 1.5 to 3 s of film after it, and a wider, lower shot one frame later. `cuts` = whether two crossed sword cuts
        belong to it (blood and poison burst without them). `wound` = "crater", "trench" (a burning rift from the caster through the target and beyond: what a cut or a beam
        leaves), or None. `body` = somebody lies in the middle of it afterwards: the hole stays dark enough to see them."""
        s, p, t = self.s, self.pal, self.s.time(at)
        b = s.__dict__.get("_ball")
        s.ink_frame(t, where, 0.13, palette=p, floor=floor, behind=7.0 + (0.8 * b["size"] if b and abs(b["hit"] - t) < 0.05 else 0.0))  # the sheet of ink stands behind the ball too
        if b and abs(b["hit"] - t) < 0.05 and math.dist(b["end"], s._spot(where)) < 1.5 * b["size"]:  # a ball lands in it: it goes off where the ball is, or it dies in one place and bursts in another
            body, end = s._spot(where), b["end"]
            where = tuple(round(end[i] + (body[i] - end[i]) * (0.0 if self.wet else 0.6), 3) for i in range(3))  # on the side where it touches them, not in its middle: a burst a few steps away from them hits nobody (a body of liquid reaches them by itself, and would hide them)
        if cuts if cuts is not None else self.name not in ("blood", "poison"):
            self.cut(t + 0.09, where, size, 24, 0.75, power)
            self.cut(t + 0.17, where, size * 0.8, -48, 0.65, power * 0.85, flip=True)
        self.hit(t + 0.13, where, power * (1.0 if body else 1.4), size * (0.62 if body else 0.85), floor, early=0.04 if b else 0.07)  # the liquid is already torn open when the drawn frame is over
        c = s._spot(where)
        ground = (c[0], floor, c[2])
        self._crown(t + 0.12, where, ground, size, power, crack=not body)
        s.ring(t + 0.14, _over(ground, 0.3), size * 2.2, 0.3 if body else 0.6, p)  # soon gone when one looks down into the hole next
        wet = self.name in ("blood", "poison", "water") or self.black
        sea = "water" in s.set  # no stone out there: the sea itself is thrown up and runs away in rings
        if sea:
            s.heave(t, ground, size * 0.20, size * 0.42, 1.8)
            s.splash(t + 0.14, ground, size * 1.1, size * 0.50, 1.7, power)
            s.ripple(t + 0.20, ground, size * 2.6, 3.0, size * 0.04, palette=p)
        elif wound == "trench":
            me = s._spot("caster")
            L = math.hypot(c[0] - me[0], c[2] - me[2]) or 1.0
            d = ((c[0] - me[0]) / L, (c[2] - me[2]) / L)
            s.chasm(t + 0.12, (me[0] + d[0] * 5, floor, me[2] + d[1] * 5), (c[0] + d[0] * size * 0.8, floor, c[2] + d[1] * size * 0.8), size * 0.30, palette=p, open=0.16)
            s.debris(t + 0.14, ground, 34, (size * 0.010, size * 0.045), (size * 0.9, size * 2.4), 0.75, radius=size * 0.18, colors=p.rock)
        elif wound:
            s.crater_pit(t + 0.14, ground, size * 0.76, palette=p, molten=self.name in ("fire", "lightning"), glow=0.35 if wet else (0.45 if self.name == "lightning" else 1.0) * (0.4 if body else 1), filled=self._ramp() if wet else None)
            s.debris(t + 0.14, ground, 34, (size * 0.010, size * 0.045), (size * 0.9, size * 2.4), 0.75, radius=size * 0.18, colors=p.rock)
        s.shake(t + 0.12, 1.7 * power, 0.8)
        s.punch(t + 0.12, 0.8 * power, 0.35)
        s.flash(t + 0.13, 0.25 if b and abs(b["hit"] - t) < 0.05 or self.name == "lightning" else 0.5, 0.18, "#FFFFFF" if body else p.hot, veil=0.12 if body else 0.25)  # the ink frame was the white one
        if not wet and not sea and not body and wound == "crater":
            s.scar(t + 0.3, max(0.3, min(3.0, s.seconds - t - 0.32)), _over(ground, 0.06), size * 0.9, p)
        rest = min(4.6, s.seconds - t - 0.4)
        if rest > 0.4:
            r = stream(s.seed, "after", str(t))
            self.bits(t + 0.35, rest, _over(ground, 5), size * 0.35, 1.0, 1.6)
            s.embers(t + 0.35, rest, ground, 60, (size, 1, size), 0.36, [p.hot, p.main])
            s.mist(t + 0.3, rest, _over(ground, 2.5, -size * 0.15), size * 0.9, 5, (size, 3, size * 0.5), p, 0.3 if self.name == "lightning" else 1.0)
            s.light(t + 0.5, rest - 0.15, _over(ground, 4, size * 0.2), (1.6 if self.name == "lightning" else 4) * power, 60, p.main)
            if self.name == "fire":  # it goes on burning here and there
                if wound == "trench" and not sea:  # out of the rift itself, all along it, no two alike
                    along, high = (-0.42, -0.10, 0.16, 0.40, 0.66), (0.15, 0.30, 0.12, 0.24, 0.10)
                    for i, (k, h) in enumerate(zip(along, high)):
                        off = (0.07, -0.05, -0.08, 0.04, 0.02)[i] * size
                        s.fire(t + 0.40 + 0.06 * i, rest - 0.4, (c[0] + d[0] * k * size - d[1] * off, floor - 0.5, c[2] + d[1] * k * size + d[0] * off), size * h * r.uniform(0.9, 1.1), p, 0.9, wide=1.5, seed=3 + i % 2)
                for i in range(0 if wound == "trench" and not sea else 4):
                    a = 6.283 * (i + r.uniform(-0.3, 0.3)) / 4 + 0.6
                    s.fire(t + 0.45 + 0.08 * i, rest - 0.4, (c[0] + math.cos(a) * size * 0.34, floor, c[2] + math.sin(a) * size * 0.30), size * (0.26, 0.10, 0.17, 0.08)[i] * r.uniform(0.9, 1.1), p, 0.9, seed=3 + i % 2)
            elif self.name == "lightning":  # it jumps about in the hole, less and less often
                for i, d in enumerate((0.35, 0.7, 1.1, 1.6, 2.2, 2.9, 3.7)):
                    if d < rest - 0.2:
                        a = float(r.uniform(0, 6.283))  # along the rim: in the middle lies whoever was hit
                        at_ = (c[0] + math.cos(a) * 0.34 * size, floor + 1.5, c[2] + math.sin(a) * 0.30 * size)
                        s.bolts(t + d, 0.42 - 0.03 * i, at_, size * (0.50 - 0.04 * i), 4, p, fat=0.7)
                        if i % 2 and not body:  # not every time: a hole full of light has no depth, and whoever lies in it is gone
                            s.veins(t + d, 0.5, _over(ground, 0.08), size * 1.3, p, accent=False)
                        s.light(t + d, 0.3, at_, 3, 40, p.main)
            elif self.name == "ice":
                s.frost(t + 0.3, rest, _over(ground, 0.05), size * 1.7, p)
            elif self.name == "light":
                s.beam(t + 0.4, rest, ground, size * 2.4, size * 0.9, p, 0.8)
                s.motes(t + 0.4, rest, _over(ground, size * 0.3), 60, (size, size * 0.6, size), colors=[p.hot, p.main])
            elif self.name == "blossom":  # petals keep coming down
                s.swarm(t + 0.3, rest, _over(ground, size * 0.5), [(0, "burst"), (0.2, "dust", {"seconds": min(2.4, rest * 0.6), "stir": 6, "order": "random"})], 260, p, (0.5, 1.3), 0.9, vanish=1.0)
            elif self.black:
                back = s._spot("caster") if s.caster_at is not None else (c[0], 0, c[2] + 10)  # behind the wound, and soon gone: before it, it would hide whoever lies there and everything that comes after
                k = size * 0.42 / (math.hypot(c[0] - back[0], c[2] - back[2]) or 1.0)
                s.ink_cloud(t + 0.5, (c[0] + (c[0] - back[0]) * k, floor + size * 0.24, c[2] + (c[2] - back[2]) * k), size * 0.52, min(1.5, rest - 0.2), self._ramp(), 1.1, drift=(0, 3.0, 0))
            elif self.name in ("blood", "poison"):  # it rains back down
                for i in range(3):
                    self.bits(t + 0.5 + 0.35 * i, min(1.6, rest - 0.2), _over(ground, size * 0.55), size * 0.4, 1.2, 1.0)


    def aftermath(self, where, size=18, power=1.0, age=0.0, at=0.0, seconds=None) -> None:
        """What this element leaves where it struck, for the shots after the blow and the end of a scene: burnt ground that glows and smokes, frost and
        broken ice, a pool that still spreads. `where` lies on the ground, `age` = seconds since the blow (it cools and burns out)."""
        s, p, t = self.s, self.pal, self.s.time(at)
        T, c, old = round((seconds or s.seconds - t) - 0.02, 3), s._spot(where), min(1.0, age / 9.0)
        if T < 0.1:
            return
        r = stream(s.seed, "aftermath", str(round(c[0] + c[2], 1)))
        flat = lambda k: (c[0] + r.uniform(-k, k) * size, c[1], c[2] + r.uniform(-k, k) * size)
        if self.name in ("fire", "lightning", "light"):
            art = s.paint("scorch", 1024, [p.dark, p.main, p.hot, "#FFFFFF"], seed=2, glow=round(0.95 - 0.75 * old, 1))
            s.add("card", t, T, _over(c, 0.07), "scorch", asset=art, rotation=[0, round(float(r.uniform(0, 360)), 1), 0], size=[size * 1.7] * 2, opacity=1, color="#FFFFFF", brightness=[[0, 1.7 - 0.7 * old], [T, 1.5 - 0.7 * old]], blend="alpha", importance=8)
            for i in range(round((4 if self.name == "fire" else 0) * (1 - old))):
                s.fire(t, T, flat(0.36), size * (0.20, 0.10, 0.15, 0.08)[i] * (1.1 - 0.5 * old), p, 0.9, seed=3 + i % 2)
            if self.name == "fire":
                s.embers(t, T, c, round(26 * (1.2 - old)), (size, 1, size), 0.26, [p.hot, p.main])
                s.puff(t, _over(c, 0.6), size * 0.10, 5, (0.4, 1.6), min(T, 2.5), "#2A2424", 0.45, rise=2.2)
            if self.name == "lightning" and T > 0.4:
                s.bolts(t + T * 0.3, 0.3, _over(c, 1.0), size * 0.45, 4, p)
            s.light(t, T, _over(c, size * 0.12), (2.6 if self.name == "fire" else 1.2) * (1 - 0.8 * old) * power, min(60, size * 1.5), p.main)
        elif self.name == "ice":
            s.frost(t, T, c, size * 2.0, p)
            s.crystals(t, c, size * 1.2, 10, T, size * 0.16, palette=p, wave=0.0)
        elif self.name in ("blood", "poison", "water") or self.black:
            s.lake(t, T, c, size * 0.8, p if not self.black else "violet", 0.45, 0.03, rings=2)
        elif self.name == "blossom":
            self.bits(t, T, _over(c, 1.5), size * 0.3, 0.6, 1.6)
        else:
            s.veins(t, T, c, size * 1.4, p, 0.5 * (1 - old), accent=False, grow=0.02)

    def _crown(self, t, where, ground, size, power, crack=True) -> None:
        """The one big shape a finish is remembered by. Every element has its own, so that no two of them look like the same burst in another colour."""
        s, p = self.s, self.pal
        left = max(0.6, s.seconds - t - 0.3)
        if self.name == "lightning":
            for i, (d, x, z) in enumerate(((0.0, 0.0, 0.0), (0.16, -0.34, -0.2), (0.27, 0.36, -0.1))):
                s.strike(t + d, _over(ground, 0, z * size) if not x else (ground[0] + x * size, ground[1], ground[2] + z * size), size * 2.6, power * (1.0 if not i else 0.6), p, size * (0.66 if not i else 0.42), 2, crack=crack and not i, haze=0.35)
        elif self.name == "ice":
            s.crystals(t, _over(ground, 0, -size * 0.12), size * 1.5, 26, min(left, 5.0), size * 0.62, 0.12, p, 0.16, 34, 1.7)
            s.crystal(t + 0.02, min(left, 5.0), _over(ground, 0, -size * 0.30), size * 0.95, size * 0.2, palette=p)
        elif self.name == "water":
            s.geyser(t, _over(ground, 0, -size * 0.1), size * 1.35, size * 0.36, 1.7, power, p)
            if "water" not in s.set:
                self.pour(t, ground, "crown", min(size * 0.75, 32))
            s.splash(t + 0.05, ground, size * 1.5, size * 0.55, 1.4, 1.2 * power, p)
            s.splash(t + 1.5, ground, size * 1.0, size * 0.25, 0.9, 0.8 * power, p)
        elif self.name in ("blood", "poison"):
            s.film(t, 1.05, where, self.splat(1.05, 3), size * 2.1, angle=20, brightness=1.15, grow=1.25, front=-3.5)
            self.pour(t + 0.02, ground, "crown", min(size * 0.72, 30), power=1.4)
            s.splash(t + 0.03, ground, size * 1.25, size * 0.62, 1.5, power, p, wet=self._ramp())
            for i, a in enumerate((-64, -28, 8, 41, 72)):  # ropes of it that are flung up, hang and fall
                q = math.radians(a)
                far = size * (0.85 - 0.12 * (i % 2))
                path = [ground, (ground[0] + math.sin(q) * far * 0.6, ground[1] + math.cos(q) * far * 0.9 + 3, ground[2] + 2), (ground[0] + math.sin(q) * far * 1.15, ground[1] + math.cos(q) * far * 0.8, ground[2] + 5)]
                self.trail(t + 0.02 * i, [(0.0, path[0]), (0.14, path[1]), (0.34, path[2])], power, size * 0.085, 0.75, -14)
        elif self.name == "shadow":
            s.feathers(t, where, size * 1.35, 0.9, 9, 190, p, 1.5 * power, second=False)
            s.film(t + 0.02, 1.0, where, self.cloud_art(1.0, 2, "burst"), size * 1.7, angle=-15, brightness=2.4, begin=0.05, grow=1.4, front=-1.5)
        elif self.name == "wind":
            s.whirl(t, 0.75, where, size * 1.25, 12, p, 1.5 * power)
            s.tornado(t + 0.1, min(left, 4.4), _over(ground, 0, -size * 0.1), size * 1.3, size * 0.30, p, power, 24)
        elif self.name == "light":
            s.beam(t, 0.9, ground, size * 3, size * 0.8, p, 3.2 * power)
            s.star(t, where, size * 2.0, 0.55, p, power=2.8)
            s.rays(t, where, 46, size * 0.7, (size * 3, size * 7), (0.2, 0.45), p.hot, 3.0)
            s.ring(t + 0.05, where, size * 1.7, 0.55, p)
            s.ring(t + 0.16, where, size * 2.6, 0.7, p)
        elif self.name == "blossom":
            s.feathers(t, where, size * 1.1, 0.7, 6, 170, p, 1.3 * power, second=False)
            s.swarm(t, min(left, 3.4), where, [(0, "ball"), (0.02, "lotus", {"seconds": 0.35, "order": "out"}), (min(left, 3.4) * 0.45, "dust", {"seconds": 1.6, "stir": 5})], 900, p, (0.25, 0.9), 1.0, vanish=1.2)
        else:
            s.feathers(t, where, size * 1.25, 0.8, 8, 170, p, 1.6 * power, second=False)


def _pale(color, k=0.5):
    from .kit import mix
    return mix(color, "#FFFFFF", k)


def _over(c, y, z=0.0):
    return (round(c[0], 3), round(c[1] + y, 3), round(c[2] + z, 3))


# --- in a fight: the element of whoever strikes answers the moment ---------------------------------------------------
def answer(e: Element, m: dict) -> bool:
    """One moment of a fight (see flame.impacts) in somebody's element. False when the plain answer is better."""
    s, kind, p = e.s, m["kind"], m["power"]
    if kind in ("swing", "stroke") and (m.get("with") == "blade" or m.get("blow")):
        quick = max(0.28, min(0.55, 34 / max(1.0, m.get("speed", 60))))
        e.trail(m["t"], m["path"], min(1.5, 0.5 + 0.5 * p), lasts=round(quick, 3), width=None if m.get("with") == "blade" else 2.4)
        return True
    if kind in ("hit", "stab"):
        s.hit(m["t"], m["at"], m["way"], p, e.pal.hot)
        if p >= 0.8:
            e.hit(m["t"] + 0.02, m["at"], min(1.3, 0.5 * p), 2.6 + 2.6 * p)
        else:
            e.bits(m["t"], None, m["at"], 1.6, 1.0, 0.6, burst=16)
        return True
    if kind == "blast":
        e.hit(m["t"], m["at"], p, 11 * p, m.get("floor", 0.0))
        return True
    return False


__all__ = ["ELEMENTS", "Element", "heard", "answer"]
