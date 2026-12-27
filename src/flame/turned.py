"""Somebody becomes a heap of things: coins, gems, bricks, money, hearts, or the buyer's own model. From the wound outward they are turned into it, their face last; then they burst, it rains, it piles up, it all flies together into
one giant one. Every piece is solid, so it fits a game of studs and cubes as well as any other. The calls take the thing by its name: `s.turns_into("target", "coins", hit)`."""
from __future__ import annotations

import math
import re

import numpy as np

from .core import FlameError
from .rng import stream

# name: (the words for it, its colours: main, light, dark, the seams between the pieces)
STUFF = {
    "coin": (r"coins?|gold|treasures?|riches|doubloons?|tokens?", ("#FBAA12",), "#FFDC55", "#8A4B04"),
    "bar": (r"(?:gold|silver) ?(?:bars?|ingots?)|ingots?|bullion", ("#FFB41C",), "#FFE07A", "#8F5206"),
    "bill": (r"money|cash|bills|dollars?|banknotes?|bucks", ("#5DB85A",), "#D6F2C8", "#1F5A2A"),
    "gem": (r"gems?|diamonds?|crystals?|jewels?|rub(?:y|ies)|emeralds?|sapphires?|gemstones?", ("#38C8FF",), "#D8F8FF", "#0E5AA8"),
    "brick": (r"(?:toy ?|plastic ?|building ?)?bricks?|legos?|studs", ("#E8413A", "#FFC629", "#2F7BE8", "#3DB54A"), "#FFFFFF", "#26282E"),
    "block": (r"blocks?|cubes?|voxels?|pixels?", (), "#FFFFFF", "#16171C"),
    "heart": (r"hearts?", ("#FF3E7A",), "#FFC2D6", "#8E0E3C"),
    "star": (r"stars?", ("#FFD52E",), "#FFF8C4", "#A8650A"),
    "candy": (r"cand(?:y|ies)|sweets|lollipops?|gumballs?", ("#FF5FA8", "#5AD0FF", "#FFD84A", "#8CE05A"), "#FFFFFF", "#7A2A5A"),
    "bone": (r"bones?", ("#F2EAD6",), "#FFFFFF", "#5A5040"),
}
INTO = r"(?:(?:turn(?:s|ed|ing)?|transform(?:s|ed|ing)?|explod(?:e|es|ed|ing)|burst(?:s|ing)?|break(?:s|ing)?|broke|shatter(?:s|ed|ing)?|chang(?:e|es|ed|ing)|fall(?:s|ing)? apart|pop(?:s|ped)?)\b(?: \w+){0,3}? (?:in ?to|to)|becom(?:e|es|ing))"
SOME = r"(?:a|an|the) (?:\w+ )?(?:bunch|pile|heap|stack|statue|explosion|rain|shower|fountain|bag|ton) of|(?:lots|tons|loads|piles|hundreds|thousands) of|(?:a )?(?:hundred|thousand|million)|a|an|the|some|\d+|pure|solid|literal|shiny|tiny|little|small|big|real|flying"
MANY = {"coin": "coins", "bar": "gold bars", "bill": "money", "gem": "gems", "brick": "bricks", "block": "blocks", "heart": "hearts", "star": "stars", "candy": "candy", "bone": "bones"}
FLAT = ("coin", "bill")  # they lie on each other
LAID = ("bar", "brick", "block")  # courses, like a wall


def stuff_in(words: str) -> tuple[str, str] | None:
    """What somebody is turned into, by a sentence: (kind, their word). "they get turned into coins" is ("coin", "coins")."""
    low = words.lower()
    for m in re.finditer(rf"\b{INTO} (?:(?:{SOME}) )*", low):
        for kind in ("bar", *(k for k in STUFF if k != "bar")):  # "gold bars" are bars
            w = re.match(rf"(?:gold(?:en)? )?(?:{STUFF[kind][0]})\b", low[m.end():])
            if w:
                return kind, w[0]
    return None


NOUN = {"coin": "coins?", "bar": "gold ?bars?|ingots?", "bill": "cash|money|dollars?|bills", "gem": "gems?|diamonds?|jewels?|emeralds?|rub(?:y|ies)", "brick": "bricks?|legos?", "heart": "hearts", "bone": "bones", "candy": "cand(?:y|ies)|lollipops?|gumballs?"}  # words that mean the thing itself


def unanswered(ask: str, code: str) -> list[tuple[str, str]]:
    """The things a sentence names (coins, bricks, money ...) that a scene's script never speaks of: [(word, a line that has it)]."""
    out = []
    for kind, words in NOUN.items():
        m = re.search(rf"\b(?:{words})\b", ask.lower())
        if m and not re.search(rf"(?i){words}|{kind}", code):
            out.append((m[0], f's.turns_into("target", "{MANY[kind]}", hit) for somebody who becomes it, s.throws("{MANY[kind]}", hit, where, 80), s.heap, s.rains, s.fountain for many of them'))
    return out


def first_scene(id: str, title: str, ask: str, kind: str, low: str, weapon: str | None, who: str, foe: str) -> str:
    """Somebody is hit and becomes a heap of things: the blow, a held breath, limb by limb, the face last, a second blow, it all bursts, flies together into one giant one that lands behind the winner."""
    many = MANY[kind]
    pal = {"coin": '"solar"', "bar": '"solar"'}.get(kind) or f'"{STUFF[kind][1][0]}"' if STUFF[kind][1] else '"#3F8CFF"'
    fist = re.search(r"\b(?:punch\w*|fists?|box\w*|uppercuts?)\b", low)
    steel = weapon or re.search(r"\b(?:slash\w*|cuts?|slic\w*)\b", low)
    a, b, wait, back = ("slash", "slash-back", "wind-up", "backhand") if steel else ("thrust", "thrust", "wind-up", "wind-up") if fist else ("push", "push", "wind-up", "wind-up")
    near = -13.0 if steel else -14.3
    if who == "swordsman" and not steel:  # no sheath on somebody who has no sword
        who = "monk" if fist else "king"
    L = [f'"""{title}. Run `flame make {id}`, then `flame look {id}` and `flame watch {id}`."""', "from flame.kit import Scene", "",
         f's = Scene("{id}", "{title}", 6.6, palette={pal}, world="day-field", caster=(-1.2, 0, {near}),', f"          prompt={ask!r})", "",
         "# 1. The beats: the blow, it runs through them and their face goes last, a breath, the second blow, it bursts, it all flies together, one giant one comes down. Move these and everything moves along.",
         'hit, boom, rise, born, slam = s.mark("hit", 0.95), s.mark("boom", 2.45), s.mark("rise", 3.3), s.mark("born", 4.05), s.mark("slam", 4.95)', "T, G = (0, 0, -17.4), (2.5, 0, -25)   # where they stand, where the giant one lands",
         f'WHAT = "{many}"   # coins, gems, bricks, gold bars, money, blocks, hearts, stars, candy, bones, or the NAME OF A MODEL IN THEIR MAP (`flame game` lists them), or a sculpt.Model of your own', "",
         "# 2. Who is there. `flame game <place file>` reads the buyer's place: its style, its ground, its people and models.", "s.their_map()   # their own map round it, when it is known",
         f's.look_of(outfit="{who}", accent=s.pal.main)   # dress both like the people of this game',
         f's.act([(0, "gather"), (0.35, "{wait}", "back-out"), (hit - 0.10, "{wait}"), (hit, "{a}", "expo-out"), (hit + 0.45, "{a}"), (hit + 0.85, "{back}", "ease-in-out"), (boom - 0.07, "{back}"), (boom, "{b}", "expo-out"), (rise, "stand-tall", "ease-in-out"), (born, "raise", "ease-in-out"), (slam, "low", "expo-out"), (slam + 0.5, "turn-away", "ease-in-out", "grin")])',
         f's.victim("target", (T[0], 3, T[2]), pose="guard", outfit="{foe}", floats=0)', 's.react("target", [(0, "guard", "smooth", "wide"), (hit - 0.02, "guard", "smooth", "wide"), (hit + 0.14, "both-up", "back-out", "pain")])   # they do nothing until it touches them, then their arms fly open',
         *([f's.sword(0.1, 6.3, "light", "{weapon or "katana"}", power=0.3, palette=s.pal)'] if steel else ['s.glow(0.2, boom - 0.2, s.hand("right"), 5, s.pal.main, 1.2, 0.8)   # it is in their hand']),
         "s.portrait(0, hit, color=s.pal.hot)", 's.portrait(0, boom, "target", s.pal.hot, 0.6)', "", "# 3. What happens.",
         "s.star(hit, (0.3, 3.4, -16.4), 8, 0.18)", "s.sparks(hit, (0, 3.4, -17), 40, (20, 70), (0.2, 0.5), 0.3, [\"#FFFFFF\", s.pal.hot, s.pal.main], 30)", "s.hitstop(hit, 0.08)", "s.shake(hit, 0.9, 0.3)",
         's.throws(WHAT, hit + 0.03, (0, 3.2, -17.6), 24, (0.4, 0.8), (14, 40), (0.6, 0.7, -0.9), 45, until=boom)   # no blood: this is what comes out of the wound', 's.turns_into("target", WHAT, hit + 0.18, 0.95, frm=(0.4, 3.4, -17.4))   # limb by limb from the wound outward, their face last', "s.star(hit + 1.18, (0.6, 5.2, -16.3), 4, 0.35)",
         "s.pull(boom - 0.24, 0.24, (0, 3, -17.4), 16, 60)", 's.bursts("target", boom, until=rise + 0.35)   # they burst into it', "s.fountain(WHAT, boom, T, 170, 24, seconds=0.35, until=rise + 0.35)", "s.dim(boom - 0.34, 0.33, 0.5, 0.12, 0.02)   # the held breath", "s.impact_frame(boom + 0.01, 0.06)", "s.hitstop(boom, 0.09)", "s.rays(boom, (0, 4, -17.4), 26, 9, color=s.pal.hot)", "s.flash(boom, 0.5, 0.14)", "s.shake(boom, 1.6, 0.6)", "s.punch(boom, 0.9)",
         "s.gathers(WHAT, rise, born, T, (G[0], 17.5, G[2]))   # everything that lies about flies up and becomes", "s.giant(WHAT, born, G, slam)   # one giant one, struck with their face", "s.heap(WHAT, slam + 0.06, (-7.5, 0, -25), 12)", "s.heap(WHAT, slam + 0.10, (12.5, 0, -26), 9)", "s.rains(WHAT, slam + 0.05, 1.1, (2, 0, -24), 34, 110)",
         "s.light(slam, 1.6, (G[0], 9, G[2] + 9), 1.6, 40, s.pal.hot)", "s.portrait(slam + 0.4, 1.2, color=s.pal.hot, power=1.0, turned=True)", "",
         "# 4. The camera: the one who strikes, square to the blow, close on what they become, one step back for the burst, up with it, down with the giant one, the winner before it.",
         f"s.shot(0, (-6.4, 2.0, -18.8), (-1.2, 4.5, {near}), 46, 6)", f's.shot(hit - 0.32, (-5.4, 2.2, -17.9), (-1.2, 4.7, {near}), 42, 3, "ease-in-out")', "s.cut(hit - 0.30, (9.6, 2.8, -14.6), (-0.5, 3.5, -15.6), 46, -4)   # both of them: one sees it touch", 's.shot(hit + 0.34, (8.6, 2.9, -14.2), (-0.3, 3.5, -16.0), 43, -2, "ease-out")',
         "s.cut(hit + 0.36, (6.9, 2.7, -9.4), (0.0, 3.4, -17.2), 42, 3)   # it runs through them", 's.shot(hit + 1.10, (5.6, 3.2, -10.2), (0.1, 3.8, -17.4), 40, 0, "ease-in-out")', "s.cut(boom - 0.28, (9.4, 2.3, -13.4), (-0.4, 3.6, -16), 48, 5)   # the second blow", 's.shot(boom + 0.10, (9.0, 2.3, -13.0), (-0.3, 3.9, -16), 46, 3, "ease-out")',
         "s.cut(boom + 0.12, (8.0, 1.5, -1.0), (0, 8.0, -18), 64, -5)   # all of it in the picture", 's.shot(rise, (7.6, 1.6, 0.2), (0.4, 8.6, -20), 64, -1, "ease-out")', 's.shot(born - 0.04, (5.6, 1.6, 1.6), (1.6, 13.0, -24), 62, 3, "ease-in-out")', 's.shot(born + 0.52, (5.2, 1.6, 0.8), (2.0, 15.0, -25), 58, -3, "ease-out")', 's.shot(slam, (4.6, 1.7, 0.6), (2.0, 7.4, -25), 60, 2, "ease-in")',
         's.shot(slam + 0.55, (4.0, 1.8, -0.6), (1.6, 6.0, -24), 56, 0, "ease-out")', 's.shot(6.3, (1.8, 1.9, -2.4), (1.0, 5.4, -20), 54, -2, "ease-in-out")', "s.end_film(slam + 1.3)",
         "# For a kill that happens every ten seconds this is too long and takes the player's camera away: keep section 2 and the first blow, and then only", '#   s.bursts("target", hit + 0.02, WHAT, count=60)', "# with no s.shot at all. Offer both: the long one for the last kill of a round, the short one for every other.", "s.save()", ""]
    return "\n".join(L)


def _disc(m, r, high, name, rim, around=16):
    m.part(name).revolve([(0, high / 2), (r, high / 2), (r, -high / 2), (0, -high / 2)], around=around, smooth=False)
    if rim:
        m.part("seam").revolve([(r * 0.88, high * 0.66), (r * 0.88, -high * 0.66)], around=around, smooth=False)


def _outline(kind) -> list:
    if kind == "star":
        return [((0.56 if i % 2 == 0 else 0.25) * math.sin(-math.pi * i / 5), (0.56 if i % 2 == 0 else 0.25) * math.cos(math.pi * i / 5)) for i in range(10)]
    a = [2 * math.pi * i / 16 for i in range(16)]
    return [(-0.031 * 16 * math.sin(q) ** 3, 0.031 * (13 * math.cos(q) - 5 * math.cos(2 * q) - 2 * math.cos(3 * q) - math.cos(4 * q)) + 0.06) for q in a]


class Turned:
    """Mixed into `flame.kit.Scene`."""

    # -- one of them -------------------------------------------------------------------------------------------------------
    def _kind(self, what) -> str:
        """The kind a word means: "coins" is "coin", a name out of their map stays what it is, a `sculpt.Model` is used as it stands."""
        if not isinstance(what, str):
            self.__dict__.setdefault("_own_stuff", {})[key := f"own-{id(what)}"] = what
            return key
        if what in STUFF or what in self.__dict__.get("_own_stuff", {}):
            return what
        from .theirs import load, same
        rows = load(self.root)
        if any(same(q[0], what) or same(q[1], what) for q in rows):
            return self._their_small(what)
        kind = next((k for k in ("bar", *(k for k in STUFF if k != "bar")) if re.fullmatch(rf"(?:{STUFF[k][0]})", what.lower().strip())), None)
        if not kind:
            raise FlameError(f"Flame does not know what '{what}' looks like.", "unknown-stuff", fix="Use " + ", ".join(STUFF) + ", the name of a model in their map (`flame game` lists them), or a model of your own: m = flame.sculpt.Model(); ...; s.turns_into(who, m, at).")
        return kind

    def _their_small(self, name) -> str:
        from .theirs import find, model, reach
        rows = find(self.root, name)
        lo, hi = reach(rows)
        self.__dict__.setdefault("_own_stuff", {})[key := f"their-{name.lower()}"] = model(rows, (lo + hi) / 2)
        return key

    def _tints(self, kind, color=None) -> tuple:
        """(the colours pieces come in, light, dark)."""
        from .kit import mix
        _, many, light, dark = STUFF[kind]
        if color:
            many = tuple([color] if isinstance(color, str) else color)
            light, dark = mix(many[0], "#FFFFFF", 0.6), mix(many[0], "#000000", 0.6)
        return many or (self.pal.main, self.pal.hot, mix(self.pal.main, "#000000", 0.3)), light, dark

    def _one(self, m, kind, i=0, color=None, tones=None, plain=False) -> None:
        """One piece, about a stud across, its middle in the middle. `i` picks its shade, `plain` leaves out what nobody sees in a heap."""
        from .kit import mix
        own = self.__dict__.get("_own_stuff", {}).get(kind)
        if own is not None:
            return self._stamp(m, own)
        many, light, dark = self._tints(kind, color)
        c = (tones or many)[i % len(tones or many)]
        shade = ("", "-b", "-c")[i // len(tones or many) % 3]
        c = {"": c, "-b": mix(c, light, 0.45), "-c": mix(c, dark, 0.22)}[shade]
        name = f"k{c[1:].lower()}"
        m.part("seam", dark)
        m.part(name, c)
        if kind == "coin":
            _disc(m, 0.5, 0.15, name, not plain, 14)
            if not plain:
                for side in (1, -1):  # a star is struck on both faces
                    with m.place(at=(0, side * 0.085, 0), turn=(90, 0, 0)):
                        m.part("struck", light).plate([(x * 0.62, y * 0.62) for x, y in _outline("star")], 0.05)
        elif kind == "bill":
            m.box((1.0, 0.05, 0.5)).part("print", light).box((0.84, 0.06, 0.36)).part(name).box((0.24, 0.07, 0.24))
        elif kind == "bar":
            a, b = [(-0.5, -0.17, -0.25), (0.5, -0.17, -0.25), (0.5, -0.17, 0.25), (-0.5, -0.17, 0.25)], [(-0.42, 0.17, -0.17), (0.42, 0.17, -0.17), (0.42, 0.17, 0.17), (-0.42, 0.17, 0.17)]
            uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
            P = lambda *q: [np.array(v, float) for v in q]
            m._sink.poly(P(*b[::-1]), uv)
            m._sink.poly(P(*a), uv)
            for j in range(4):
                k = (j + 1) % 4
                m._sink.poly(P(a[j], b[j], b[k], a[k]), uv)
            m.part("struck", light).box((0.5, 0.02, 0.12), (0, 0.175, 0))
        elif kind == "brick":
            m.box((1.0, 0.44, 0.5), (0, -0.05, 0))
            for x in (-0.25, 0.25):
                with m.place(at=(x, 0.22, 0)):
                    m.revolve([(0, 0.07), (0.15, 0.07), (0.15, -0.07)], around=8, smooth=False)
        elif kind == "block":
            m.box((0.62, 0.62, 0.62))
        elif kind == "gem":
            top, mid = [[(r * math.sin(2 * math.pi * (j + 0.5) / 6), y, r * math.cos(2 * math.pi * (j + 0.5) / 6)) for j in range(6)] for r, y in ((0.30, 0.34), (0.48, 0.12))]
            three = (light, c, mix(c, dark, 0.45))
            for j in range(6):
                k, tri = (j + 1) % 6, [(0, 0), (1, 0), (0.5, 1)]
                P = lambda *q: [np.array(v, float) for v in q]
                m.part(f"facet{(j + 1) % 3}", three[(j + 1) % 3])._sink.poly(P(top[j], mid[j], mid[k], top[k]), [(0, 0), (0, 1), (1, 1), (1, 0)])
                m.part(f"facet{j % 3}", three[j % 3])._sink.poly(P(mid[j], (0, -0.52, 0), mid[k]), tri)
                m.part("facet0", light)._sink.poly(P(top[j], top[k], (0, 0.34, 0)), tri)
        elif kind in ("star", "heart"):
            m.plate(_outline(kind), 0.30, 0.22)
        elif kind == "candy":
            a = np.linspace(-math.pi / 2, math.pi / 2, 7)
            m.revolve([(max(0.0, 0.30 * math.cos(q)), 0.30 * math.sin(q)) for q in a], around=10).part("wrap", light)
            for s in (-1, 1):
                m.plate([(s * 0.24, 0), (s * 0.55, 0.22), (s * 0.48, 0), (s * 0.55, -0.22)][::-s], 0.05)
        elif kind == "bone":
            m.box((0.7, 0.16, 0.16))
            for x in (-0.36, 0.36):
                m.box((0.2, 0.2, 0.2), (x, 0.11, 0)).box((0.2, 0.2, 0.2), (x, -0.11, 0))

    @staticmethod
    def _stamp(m, own) -> None:
        """A whole model as one piece: brought to a stud across, its middle in the middle."""
        V = np.array([v for q in own.parts.values() for v in q.V], float)
        if not len(V):
            raise FlameError("This model is empty.", "empty-model", fix="Give it shapes first: m.box(...), m.revolve(...).")
        lo, hi = V.min(0), V.max(0)
        with m.place(scale=1 / max(1e-6, float((hi - lo).max()))):
            for name, q in own.parts.items():
                m.part(f"own-{name}", q.color)
                for a, b, c in q.T:
                    m._sink.poly([np.array(q.V[j]) - (lo + hi) / 2 for j in (a, b, c)], [q.C[j][3:5] for j in (a, b, c)], normals=[np.array(q.C[j][:3]) for j in (a, b, c)])

    def small(self, what="coins", color=None) -> list[str]:
        """ONE COIN (gem, brick, bill, heart, star, candy, bone, or their own model) as a mesh a stud across, in up to four shades or colours: `a, *more = s.small("coins")`. Throw them with
        `s.throws`; a layer of your own needs its colours too: `s.add("orbit", ..., asset=a, variants=more, **s.small_look("coins"))`."""
        return self._smalls(what, color)[0]

    def _smalls(self, what, color=None) -> tuple:
        """(the meshes, the picture that holds their colours). Each is ONE part in the game: its colours are strips of one small picture, not parts of their own."""
        from .sculpt import Model
        kind = self._kind(what)
        have = self.__dict__.setdefault("_small_ones", {})
        key = (kind, str(color))
        if key not in have:
            made, tones = [], []
            for i in range(1 if kind not in STUFF or kind == "gem" else max(2, min(4, len(self._tints(kind, color)[0])))):
                self._one(m := Model(i), kind, i, color)
                made.append(m)
                tones += [c for q in m.parts.values() if q.T and (c := tuple(round(float(v), 3) for v in q.color[:3])) not in tones]
            name, out = f"{self.id}-{re.sub(r'[^a-z0-9]+', '-', kind)}-{len(have)}", []
            for i, m in enumerate(made):
                one = Model(i).part("piece", "#FFFFFF")
                p = one._part()
                for q in m.parts.values():
                    if q.T:
                        u, b = (tones.index(tuple(round(float(v), 3) for v in q.color[:3])) + 0.5) / len(tones), len(p.V)
                        p.V += q.V
                        p.C += [[*c[:3], u, 0.5] for c in q.C]
                        p.T += [[b + j for j in t] for t in q.T]
                        p.S += q.S
                out.append(self._as_built(self.sculpt(f"{name}-{i}", one)))
            have[key] = (out, self._strips(name, tones))
        return have[key]

    def small_look(self, what="coins", color=None) -> dict:
        """What a `debris`, `orbit` or `shape` layer needs to show the pieces of `s.small` in their own colours."""
        return {"skin": self._smalls(what, color)[1], "keepShape": True, "tint": ["#FFFFFF"], "material": "Plastic" if self.style_name == "voxel" else "SmoothPlastic"}

    def _strips(self, name, tones) -> str:
        """A small picture with one strip for every colour."""
        from PIL import Image
        a = np.repeat(np.repeat((np.array(tones)[None] * 255).round().astype(np.uint8), 32, axis=1), 32, axis=0)
        path = self.root / "art" / f"{name}-colors.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(a).save(path)
        return self.asset("supplied-image", source=f"art/{path.name}", origin="Made by this effect's scene script", license="Same as this project")

    def throws(self, what, at, where, count=60, size=(0.6, 1.2), speed=(18, 50), way=(0, 1, 0), spread=45, over=0.0, until=None, gravity=62, radius=1.0, floor=0.0, rest=0.0, spin=(200, 900), color=None) -> None:
        """A HANDFUL OR A THOUSAND OF THEM thrown along `way` (any `what` of `s.turns_into`): they fly, spin, bounce and stay lying until `until`. `over` = seconds in which they come one after another, `rest` = the height they come to rest at, for a pile. No limit of 80: they are dealt out to
        as many layers as they need."""
        self._flying("thrown", at, where, what, count, size, speed, way, spread, gravity, radius, over, until, floor, rest, spin, color)

    def _flying(self, name, at, where, what, count, size, speed, way=(0, 1, 0), spread=40, gravity=62, radius=1.0, over=0.0, until=None, floor=0.0, rest=0.0, spin=(200, 900), color=None, low=0.4, importance=7, drag=0.0) -> None:
        t, (a, *more) = self.time(at), self.small(what, color)
        end = min(self.seconds, self.time(until)) if until is not None else self.seconds - 0.02
        L, off = max(0.15, end - t - over), self._where(where).get("offset", [0, 0, 0])
        while count > 0:
            n = min(80, int(count))
            self.add("debris", t, None, where, name, asset=a, variants=more, **self.small_look(what, color), count=n, sizeRange=[round(q, 3) for q in size], speed=[round(q, 3) for q in speed], outward=0.0,
                     direction=[round(float(q), 4) for q in way], spreadDegrees=spread, gravity=gravity, drag=drag, originRadius=radius, staggerSeconds=round(over, 3), floor=None if floor is None else round(floor + rest - off[1] + 0.05, 3), spin=list(spin), lifetimeSeconds=[round(L * 0.93, 3), round(L, 3)],
                     fadeFraction=0.06, ending="shrink", importance=importance, low={"count": max(4, int(n * low))})
            count -= n

    # -- somebody ----------------------------------------------------------------------------------------------------------
    def _limb_of(self, kind, size, seed, face, color, tones) -> str:
        """A limb built of the things: columns of coins, courses of bricks, a crust of anything else."""
        from .kit import mix
        from .sculpt import Model
        (w, h, d), r, m = size, stream(31 + seed, "limb", kind), Model(seed)
        known = kind in STUFF
        dark = self._tints(kind, color)[2] if known else mix(self.pal.main, "#000000", 0.7)
        if kind == "coin":
            nx = max(1, round(w / 1.05))
            R = max(w / nx, d) * 0.60
            n = max(1, round(h / 0.25))
            many = self._tints(kind, color)
            m.part("seam", dark)
            for x in range(nx):
                for i in range(n):
                    c = (many[0][0], many[1])[(i + x) % 2]
                    with m.place(at=((x - (nx - 1) / 2) * w / nx + r.uniform(-0.05, 0.05), -h / 2 + h * (i + 0.5) / n, r.uniform(-0.05, 0.05))):
                        m.part(f"k{c[1:].lower()}", c)
                        _disc(m, R, h / n * 0.76, f"k{c[1:].lower()}", False)
                        m.part("seam").revolve([(R * 0.88, h / n / 2), (R * 0.88, -h / n / 2)], around=12, smooth=False)
        elif kind in LAID or kind == "bill":
            high, long, deep = {"bar": (0.36, 1.05, 0.55), "brick": (0.45, 1.0, 0.55), "block": (0.52, 0.52, 0.52), "bill": (0.16, 1.05, 0.62)}[kind]
            n, nz = max(1, round(h / high)), max(1, round(d * 1.12 / deep))
            m.part("seam", dark).box((w * 0.98, h * 0.98, d * 0.98))
            hh, dd, many = h / n, d * 1.14 / nz, tones or None
            unit = {"bar": (1.0, 0.36, 0.52), "brick": (1.0, 0.50, 0.52), "block": (0.66, 0.66, 0.66), "bill": (1.0, 0.07, 0.52)}[kind]
            for i in range(n):
                nx = max(1, round(w * 1.14 / long))
                late = 0.5 if i % 2 and nx > 1 else 0.0
                for x in range(nx + (1 if late else 0)):
                    for z in range(nz):
                        a, b = max(0.0, (x - late) / nx), min(1.0, (x + 1 - late) / nx)
                        with m.place(at=(((a + b) / 2 - 0.5) * w * 1.14, -h / 2 + hh * (i + 0.5), ((z + 0.5) / nz - 0.5) * d * 1.14), turn=(0, r.uniform(-3, 3), 0), scale=((b - a) * w * 1.14 / unit[0] * 0.97, hh / unit[1] * 0.96, dd / unit[2] * 0.97)):
                            self._one(m, kind, int(r.integers(0, 12)), color, many, plain=True)
        else:
            step, share = 0.56, 1.28
            m.part("seam", dark).box((w * 0.9, h * 0.94, d * 0.9))
            grid = [np.linspace(-q / 2, q / 2, max(2, round(q / step) + 1)) for q in (w, h, d)]
            for a, x in enumerate(grid[0]):
                for b, y in enumerate(grid[1]):
                    for c, z in enumerate(grid[2]):
                        if not (a in (0, len(grid[0]) - 1) or b in (0, len(grid[1]) - 1) or c in (0, len(grid[2]) - 1)) or (kind not in STUFF and (a + b + c) % 2):
                            continue
                        with m.place(at=tuple(q * 0.94 + r.uniform(-0.06, 0.06) for q in (x, y, z)), turn=tuple(r.uniform(-55, 55, 3)) if kind not in ("heart", "star") else (r.uniform(-20, 20), math.degrees(math.atan2(-x, -z)) + r.uniform(-20, 20), r.uniform(-25, 25)), scale=step * share * r.uniform(0.9, 1.15)):
                            self._one(m, kind, int(r.integers(0, 12)), color, tones, plain=True)
        if face:  # a face that has had it: two crosses and a flat mouth
            z = -(d * 0.62 + (0.12 if kind not in FLAT else 0.06))
            z = -(max(w, d) * 0.60 + 0.05) if kind == "coin" else z
            self._knocked_out(m, (0, 0.04, z), 1.0)
        return self._as_built(self.sculpt(f"{self.id}-of-{re.sub(r'[^a-z0-9]+', '-', kind)}-{len(self.__dict__.setdefault('_limbs_made', []))}", m))

    @staticmethod
    def _knocked_out(m, at, k, deep=0.18, color="#2A1204") -> None:
        m.part("mark", color)
        with m.place(at=at, scale=k):
            for x in (-0.31, 0.31):
                for a in (45, -45):
                    with m.place(at=(x, 0.16, 0), turn=(0, 0, a)):
                        m.box((0.46, 0.13, deep))
            m.box((0.52, 0.12, deep), (0, -0.30, 0))

    def turns_into(self, who, what="coins", at=None, seconds=0.9, frm=None, color=None, until=None, power=1.0) -> float:
        """SOMEBODY BECOMES COINS (gems, bricks, bars, bills, blocks, hearts, stars, candy, bones, the name of a model in their map, or a `sculpt.Model`), limb by limb in the pose they are in: it starts where the blow went in (`frm` =
        a place, else their chest) and runs outward, their face goes last and keeps its look: knocked out. They then stand there as a statue of it until `s.bursts(who, when)`. Give them a pose with open arms just before.
        Gives back when it is done. In the game hide your real character at that moment."""
        from . import motion
        from .xform import euler_of
        t, kind, T = self.time(at if at is not None else 0), self._kind(what), max(0.12, float(seconds))
        pieces, C = self._pieces(who, t)
        joints = list(motion.forward({})[1])
        body = dict(zip(joints, pieces))
        done, end = t + T, self.time(until) if until is not None else self.seconds - 0.02
        a = self._stand_in(who)
        for k in ("acts", "moods"):  # from here on nothing of them moves
            if a.get(k):
                a[k] = [q for q in a[k] if q[0] <= t + 1e-6] or a[k][:1]
        a["visible"][1] = min(a["visible"][1], round(done + 0.03, 3))
        hub, made = self._name(f"{who}-statue"), self.__dict__.setdefault("_limbs_made", [])
        self.point(hub, tuple(float(q) for q in C), kind="prop", label=f"{who}, turned into {kind}s")
        src = np.array(self._spot(frm) if frm is not None else C + (0, 0.6, 0), float)
        rows = []
        for j, (P, R, size, tone, _, _) in body.items():
            if j.endswith(("Wrist", "Ankle")):
                continue
            size, P = np.array(size, float), np.array(P, float)
            k = size[1] / float(motion.SIZES[j][1])
            if j.endswith(("Elbow", "Knee")):  # hand and foot belong to it
                size, P = size + (0, 0.3 * k, 0), P - R @ np.array((0, 0.15 * k, 0))
            rows.append((j, P, R, size, tone, 9e9 if j == "Neck" else float(np.linalg.norm(P - src))))
        rows.sort(key=lambda q: q[5])
        far = max(1e-6, rows[-2][5])
        have, out = {}, []
        for i, (j, P, R, size, tone, away) in enumerate(rows):
            t0 = t + (T * (0.88 if j == "Neck" else 0.62 * away / far))
            key = (tuple(np.round(size, 2)), i % 2, j == "Neck", tone if kind == "block" else "")
            if key not in have:
                from .kit import mix
                have[key] = self._limb_of(kind, size, i, j == "Neck", color, (tone, mix(tone, "#FFFFFF", 0.14), mix(tone, "#000000", 0.14)) if kind == "block" and not color else None)
                made.append(have[key])
            off = tuple(round(float(q), 3) for q in P - C)
            n = self.thing(f"{hub}-{j.lower()}", have[key], t0, end - t0, off, turn=[(0, tuple(round(float(q), 2) for q in euler_of(R)))], size=[[0, 0.62], [0.05, 1.16, "expo-out"], [0.14, 1.0, "ease-in-out"], [end - t0, 1.0]], material="Plastic" if self.style_name == "voxel" else "SmoothPlastic", parent=hub, out=0.001)
            out.append((n, P, size, t0))
            near = tuple(round(float(q), 3) for q in P)
            if t0 > t + 0.01:
                self._flying("chip", t0, near, kind, int(4 * power) + 1, (0.3, 0.55), (7, 16), (0, 0.8, 0.6), 80, radius=0.5, until=min(end, t0 + 1.1), color=color, importance=5)
            self.star(t0, (near[0], near[1], near[2] + 0.8), 3.4 * power if j != "Neck" else 7 * power, 0.2, power=1.4, light=False)
        c = tuple(round(float(q), 3) for q in C)
        self.light(t, T + 0.35, (c[0], c[1] + 0.5, c[2] + 3.5), 3.5 * power, 18, self._tints(kind, color)[1] if kind in STUFF else self.pal.hot)
        self.__dict__.setdefault("_statues", {})[who] = {"limbs": out, "hub": hub, "kind": kind, "color": color, "middle": c, "end": end}
        return done

    def bursts(self, who, at, what=None, power=1.0, until=None, up=0.7, color=None, count=None) -> tuple:
        """AND THEY BURST INTO IT: every limb of the statue `s.turns_into` made flies apart into its coins, up and to all sides; they bounce, ring and stay lying. Without `turns_into` before it, they go in one blink: `s.bursts("target", hit, "coins")`, right for a kill
        that happens every ten seconds. `up` = 1 throws it all into the air, 0 to the sides. Gives back their middle."""
        t, q = self.time(at), self.__dict__.get("_statues", {}).get(who)
        if q is None:
            pieces, C = self._pieces(who, t)
            a = self._stand_in(who)
            a["visible"][1] = min(a["visible"][1], round(t + 0.02, 3))
            q = {"limbs": [(None, np.array(P), np.array(z), t) for P, _, z, *_ in pieces[:15] if z[1] > 0.35], "kind": self._kind(what or "coins"), "color": color, "middle": tuple(round(float(v), 3) for v in C)}
        kind, color, c = self._kind(what) if what else q["kind"], color or q["color"], q["middle"]
        names = {f"{n}-body" for n, *_ in q["limbs"] if n}
        for l in self.layers:
            if l["id"] in names:
                l["durationSeconds"] = round(max(0.02, t + 0.02 - self.time(l["startMarker"]) - l.get("offsetSeconds", 0.0)), 4)
                for k in ("size", "opacity"):
                    if isinstance(l.get(k), list) and isinstance(l[k][0], list):
                        l[k] = [v for v in l[k] if v[0] < l["durationSeconds"] - 0.001] or l[k][:1]
        n = count or int(190 * power)
        whole = sum(float(np.prod(z)) for _, _, z, _ in q["limbs"])
        for _, P, z, _ in q["limbs"]:
            m = max(4, round(n * 0.55 * float(np.prod(z)) / whole))
            d = P - np.array(c)
            self._flying("spill", t, tuple(round(float(v), 3) for v in P), kind, m, (0.55, 1.05), (12, 34 * power), (float(d[0]) * 0.6, 0.6 + up, float(d[2]) * 0.6 + 0.2), 62, 62, 0.8, until=until, color=color)
        self._flying("fling", t, c, kind, int(n * 0.45), (0.5, 1.15), (34 * (0.5 + up) * power, 62 * (0.5 + up) * power), (0, 1, 0), 30 + 45 * (1 - up), 62, 1.2, 0.12, until, color=color)
        light = self._tints(kind, color)[1] if kind in STUFF else self.pal.hot
        self.star(t, c, 20 * power, 0.28, power=2.2)
        self.ring(t + 0.01, (c[0], 0.2, c[2]), 22 * power, 0.45)
        self.sparks(t, c, int(50 * power), (24, 80), (0.25, 0.6), 0.25, ["#FFFFFF", light], 30)
        self.light(t, 1.2, (c[0], c[1] + 2, c[2] + 3), 7 * power, 40, light)
        self.dust(t + 0.02, (c[0], 0.0, c[2]), 5, 9, (12, 30), 0.8)
        return c

    # -- many of them ------------------------------------------------------------------------------------------------------
    def fountain(self, what, at, where, count=240, high=30, wide=12, seconds=0.8, until=None, color=None, size=(0.7, 1.4)) -> None:
        """IT SHOOTS OUT OF THE GROUND: a jet of coins (any `what` of `s.turns_into`) `high` studs up that opens at the top and comes down round it. Keep it under a second and show it whole, from low: a jet that goes on is a pole."""
        g = 66.0
        v = math.sqrt(2 * g * high)
        self._flying("jet", at, where, what, count, size, (v * 0.55, v * 1.02), (0, 1, 0), max(4.0, math.degrees(math.atan2(wide, high)) * 0.75), g, 1.0, seconds, until, color=color)

    def rains(self, what, at, seconds, where, wide=30, count=150, high=34, until=None, color=None, size=(0.7, 1.3)) -> None:
        """IT RAINS COINS over a place `wide` studs across; they bounce and stay lying."""
        w, n = tuple(float(q) for q in self._spot(where)), max(3, min(9, count // 16))
        for i in range(n):  # out of several places, or it would be one stream
            r, b = wide / 2 * math.sqrt((i + 0.3) / n), i * 2.39996
            self._flying("rain", self.time(at) + 0.05 * (i % 4), (round(w[0] + r * math.sin(b), 3), w[1] + high, round(w[2] + r * math.cos(b), 3)), what, max(1, round(count / n)), size, (8, 26), (0, -1, 0), 16, 50, wide / 7, seconds, until, floor=w[1], spin=(60, 600), color=color)

    def heap(self, what, at, where, size=14, high=None, seconds=0.5, until=None, color=None) -> str:
        """A MOUNTAIN OF IT, `size` studs across, that swells out of the ground while more of it pours down on it. One mesh, so it costs a phone little. Gives back its place."""
        from .sculpt import Model
        t, kind = self.time(at), self._kind(what)
        end = min(self.seconds, self.time(until)) if until is not None else self.seconds - 0.02
        high = high or size * 0.34
        r, m, R = stream(17, "heap", kind), Model(3), size / 2
        dark = self._tints(kind, color)[2] if kind in STUFF else "#2A2A30"
        prof = [(R * k, high * (1 - k) ** 1.15) for k in np.linspace(1, 0, 7)]
        m.part("seam", dark).revolve(prof, around=18, smooth=True)
        n = min(260, int(9 * size))
        for i in range(n):
            k, b = math.sqrt((i + 0.5) / n), i * 2.39996
            y = high * (1 - k) ** 1.15
            lean = math.degrees(math.atan2(high, R))
            with m.place(at=(math.sin(b) * R * k, y + 0.05, math.cos(b) * R * k), turn=(0, math.degrees(b), 0)):
                with m.place(turn=(lean * r.uniform(0.5, 1.5) + r.uniform(-24, 24), r.uniform(0, 360) if kind not in FLAT else 0, r.uniform(-22, 22)), scale=r.uniform(1.0, 1.7)):
                    self._one(m, kind, int(r.integers(0, 12)), color, plain=True)
        art = self._as_built(self.sculpt(f"{self.id}-heap-{re.sub(r'[^a-z0-9]+', '-', kind)}-{size:g}", m))
        w = tuple(float(q) for q in self._spot(where))
        name = self.thing(self._name("heap"), art, t, end - t, w, size=[[0, [0.5, 0.02, 0.5]], [seconds * 0.7, [1.04, 1.1, 1.04], "ease-out"], [seconds, [1, 1, 1], "ease-in-out"], [end - t, [1, 1, 1]]], material="Plastic" if self.style_name == "voxel" else "SmoothPlastic", out=0.001)
        self._flying("tumble", t, (w[0], w[1] + high * 0.7, w[2]), kind, int(40 + size * 3), (0.7, 1.3), (6, 20), (0, 1, 0), 75, 60, R * 0.4, seconds, end, floor=w[1], color=color)
        return name

    def gathers(self, what, at, until, frm, to, count=150, color=None, size=(0.7, 1.3), turns=1.6) -> None:
        """EVERY COIN THAT LIES ABOUT RISES, winds up in a funnel and is drawn into one point `to`, exactly at `until`: before `s.giant`, before a prize, before it all goes into the winner. Let what flew before end when this begins."""
        t, b = self.time(at), self.time(until)
        T, A, B = b - t, np.array(self._spot(frm), float), np.array(self._spot(to), float)
        if T < 0.3:
            raise FlameError("This is too short to be seen.", "too-short", fix="Leave at least 0.5 s between `at` and `until`.")
        a, *more = self.small(what, color)
        floors = max(3, min(7, count // 22))
        H = max(6.0, float(B[1] - A[1]) * 0.7)
        for i in range(floors):
            n, h, r, late = self._name("floor"), 0.8 + H * i / floors, 3.0 + 1.0 * i, 0.03 * i
            self.point(n, (float(A[0]), float(A[1]) + h, float(A[2])))
            d, L = B - A - (0, h, 0), T - late
            self.move(n, t + late, [(0, (0, 0, 0)), (L * 0.45, (0, 0.5, 0), "ease-in-out"), (L, tuple(float(q) for q in d), "ease-in")])
            self.add("orbit", t + late, L, n, "gather", asset=a, variants=more, **self.small_look(what, color), count=min(80, max(5, round(count / floors))), radiusRange=[r * 0.92, r * 1.08], heightJitter=H / floors * 0.5, sizeRange=list(size), delayRange=[0, round(min(0.12, L * 0.1), 3)],
                     groundDrop=h, groundSpread=5, vanishRadius=1.0, tumble=[60, 420], lift=[[0, 0, "ease-out"], [L * 0.35, 1]], radius=[[0, 1.7, "ease-out"], [L * 0.38, 1.0], [L * 0.7, 0.8, "ease-in"], [L, 0.04]],
                     angle=[[0, 0, "ease-in"], [L * 0.5, 150 * turns], [L, 360 * turns + 30 * i]], importance=7, low={"count": max(4, round(count / floors * 0.4))})
        self.pull(max(t, b - 0.4), min(0.4, T), tuple(float(q) for q in B), 24, 60)

    def giant(self, what, at, where, lands=None, size=9.0, drop=14.0, color=None, face=True, until=None, power=1.0) -> str:
        """ONE HUGE ONE, struck with their knocked-out face (`face=False` leaves it out): it appears `drop` studs over `where`, spins once, hangs for a breath so that everybody sees what it is, and comes down exactly at `lands`, 0.9 s later when you say nothing: the ground shakes, pieces fly.
        Keep it whole in the picture from the breath to the landing. Gives back its place."""
        from .sculpt import Model
        t, kind = self.time(at), self._kind(what)
        L = (self.time(lands) - t) if lands is not None else 0.9
        end = min(self.seconds, self.time(until)) if until is not None else self.seconds - 0.02
        m, R = Model(8), size / 2
        size = size * {"brick": 1.35, "bar": 1.35, "bill": 1.3}.get(kind, 1.0)  # what lies flat is made longer, or it is no giant
        dark = self._tints(kind, color)[2] if kind in STUFF else "#2A2A30"
        with m.place(scale=size):
            if kind == "coin":
                many, light, _ = self._tints(kind, color)
                with m.place(turn=(90, 0, 0)):
                    m.part("rim", light).revolve([(0.40, 0.08), (0.5, 0.065), (0.5, -0.065), (0.40, -0.08)], around=36, smooth=False)
                    m.part("field", many[0]).revolve([(0, 0.05), (0.41, 0.05)], around=36, smooth=False).revolve([(0.41, -0.05), (0, -0.05)], around=36, smooth=False)
                    m.part("seam", dark).revolve([(0.41, 0.082), (0.395, 0.082), (0.395, 0.05)], around=36, smooth=False).revolve([(0.395, -0.05), (0.395, -0.082), (0.41, -0.082)], around=36, smooth=False)
            else:
                self._one(m, kind, 0, color)
            if face:
                z = {"coin": 0.055, "gem": 0.36, "brick": 0.26, "bar": 0.24, "block": 0.32, "bill": 0.26, "star": 0.155, "heart": 0.155, "candy": 0.29, "bone": 0.09}.get(kind, 0.5)
                k = {"gem": 0.40, "brick": 0.34, "bar": 0.26, "bone": 0.18, "star": 0.34, "candy": 0.36, "bill": 0.1}.get(kind, 0.48)
                self._knocked_out(m, (0, -0.02 if kind == "gem" else 0.0, z), k, 0.4 if kind == "gem" else 0.12, dark)
        art = self._as_built(self.sculpt(f"{self.id}-giant-{re.sub(r'[^a-z0-9]+', '-', kind)}", m))
        w = tuple(float(q) for q in self._spot(where))
        foot = {"coin": 0.5, "gem": 0.52, "brick": 0.27, "bar": 0.17, "block": 0.31, "star": 0.45, "heart": 0.5, "candy": 0.3, "bone": 0.2, "bill": 0.04}.get(kind, 0.5) * size
        up, hang = (w[0], w[1] + foot + drop, w[2]), max(0.05, L - 0.24)
        name = self.thing(self._name("giant"), art, t, end - t, up, keys=[(0, (0, 0, 0)), (hang * 0.6, (0, 1.6, 0), "ease-out"), (hang, (0, 1.8, 0), "linear"), (L, (0, -drop - size * 0.05, 0), "ease-in"), (L + 0.10, (0, -drop + 0.5, 0), "ease-out"), (L + 0.22, (0, -drop - size * 0.03, 0), "ease-in")],
                          turn=[(0, (0, -400, 0)), (hang * 0.55, (0, 0, 0), "expo-out"), (hang, (4, 0, -5), "ease-in-out"), (L, (0, 0, 3), "ease-in"), (L + 0.12, (-5, 0, -5), "ease-out"), (L + 0.34, (-4, 0, 4), "ease-in-out")],
                          size=[[0, 0.05], [min(0.18, hang * 0.4), 1.18, "expo-out"], [min(0.32, hang * 0.7), 1.0, "ease-in-out"], [end - t, 1.0]], material="Plastic" if self.style_name == "voxel" else "SmoothPlastic", out=0.001)
        self.star(t, up, size * 3.4, 0.28, power=2.4)
        self.halo(t, L, (up[0], up[1] + 1.5, up[2] - size * 0.6), size * 1.7, power=0.9)
        self.light(t, L + 0.5, (w[0], up[1], w[2] + size * 1.2), 6 * power, size * 5, self.pal.hot)
        b = t + L
        if b < self.seconds - 0.2:
            self.shake(b, 1.8 * power, 0.7)
            self.punch(b, 0.7 * power)
            self.ring(b + 0.01, (w[0], w[1] + 0.2, w[2]), size * 3.2, 0.5)
            self.dust(b, w, size * 0.9, 16, (size * 2, size * 5), 1.0)
            self._flying("splash", b, (w[0], w[1] + 0.6, w[2] + R * 0.5), kind, int(150 * power), (0.7, 1.4), (size * 1.8, size * 5), (0, 1, 0.1), 66, 62, R * 0.8, 0.05, end, floor=w[1], color=color)
        return name


__all__ = ["STUFF", "Turned", "first_scene", "stuff_in", "unanswered"]
