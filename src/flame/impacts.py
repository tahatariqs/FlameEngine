"""Effects for a fight, hung on what really happens in it. `answer(scene, moments)` takes a list of moments (from Flame Motion's
`moments(shot)`, or written by hand) and puts the fitting block on each one: a star where a fist lands, sparks where blades meet, dust where
feet come down or slide, a trail behind what is fast, a crater where somebody is thrown into a wall. How big follows from how hard.

A moment is a dict: kind, t, at, way, power, and where it applies until, normal, surface, floor, path, with, speed. Places are studs of the
scene (Y up, forward is -Z). See `BLOCKS` for what each kind becomes; `styles` changes or leaves out single kinds.
"""
from __future__ import annotations

from .kit import Scene, mix

QUIET = {"dust": "#A89680", "trail": "#DCE8F4", "hit": "#FFE2B0", "sparks": "#FF9A3C"}  # colours when nobody asks for others: plain air, plain dust


SOFT = {"carpet", "cloth", "grass", "dirt", "mud", "sand", "snow", "leaves"}  # steel throws no sparks off these
DUSTY = {"step", "land", "fall", "stomp", "slide"}


def _dust(m: dict, colors: dict) -> str:
    """Dust has the colour of what it comes off, but pale and dry."""
    return mix(mix(m["surface"], "#B8A890", 0.62), "#FFFFFF", 0.12) if m.get("surface") else colors["dust"]


def _hit(s, m, c):
    s.hit(m["t"], m["at"], m["way"], m["power"], c["hit"])


def _blocked(s, m, c):
    s.hit(m["t"], m["at"], m["way"], m["power"] * 0.62, c["hit"])


def _clash(s, m, c):
    n, w = m.get("normal", (0, 1, 0)), m["way"]
    s.clang(m["t"], m["at"], [w[0] * 0.6 + n[0] * 0.2, w[1] * 0.4 + 0.55, w[2] * 0.6 + n[2] * 0.2], m["power"], c["sparks"])


def _wall(s, m, c):
    s.dent(m["t"], m["at"], m["normal"], size=6.5 + 2.6 * m["power"], power=m["power"], color=m.get("surface") or c["dust"], floor=m.get("floor", 0.0))


def _step(s, m, c):
    if m["power"] >= 0.75:
        s.puff(m["t"], (m["at"][0], m["at"][1] + 0.2, m["at"][2]), 0.8 + 0.9 * m["power"], 3 + int(3 * m["power"]), (3, 6 + 5 * m["power"]), 0.34 + 0.12 * m["power"], _dust(m, c), 0.5, reach=0.5)


def _land(s, m, c):
    s.thud(m["t"], m["at"], m["power"], _dust(m, c), m.get("way"))


def _slide(s, m, c):
    if m["power"] >= 0.7:
        s.scuff(m["t"], m["path"], m["power"], _dust(m, c))


def _swing(s, m, c):
    # the faster, the shorter it stays: an arc about ten studs long whatever the speed, or a spear fills the screen
    s.swing(m["t"], m["path"], m["power"], c["trail"], hold=round(max(0.05, min(0.13 if m.get("with") == "blade" else 0.09, 10 / max(1.0, m.get("speed", 60)))), 3), face=m.get("with") != "blade")


def _scrape(s, m, c):
    if m.get("made") in SOFT:
        if m["power"] >= 0.5:
            s.scuff(m["t"], m["path"], m["power"] * 0.45, _dust(m, c))
        return
    s.grind(m["t"], m["path"], m.get("normal", (0, 1, 0)), m["power"] * (0.6 if m.get("made") == "wood" else 1.0), c["sparks"])


def _strain(s, m, c):
    if m.get("with") == "blade":  # steel that grinds on steel spits a little, now and then
        t, i = m["t"] + 0.3, 0
        while t < m["until"] - 0.2:
            s.sparks(t, m["at"], 5 + i % 3 * 3, (6, 18), (0.16, 0.4), 0.11, ["#FFF3D0", c["sparks"]], 46, (0, 1, 0), (120, 120), 1.4, 2.8)
            t, i = t + 0.31 + 0.17 * (i * 5 % 3), i + 1


def _stab(s, m, c):
    n, p, d = m["normal"], m["power"], _dust(m, c)
    if abs(n[1]) < 0.5:
        s.puff(m["t"], [a + b * 0.3 for a, b in zip(m["at"], n)], 1.2 + p, 5 + int(3 * p), (5, 14), 0.5, d, 0.6, normal=n)
    else:
        s.thud(m["t"], m["at"], p * 0.7, d)
    s.debris(m["t"], [a + b * 0.2 for a, b in zip(m["at"], n)], int(8 + 8 * p), (0.06, 0.28), (8, 16 + 8 * p), 0.7, 60, (0.6, 1.2), (m.get("floor", 0.0) if abs(n[1]) < 0.5 else m["at"][1]) - m["at"][1] - n[1] * 0.2, 0.2, colors=[mix(m.get("surface") or d, "#FFFFFF", 0.25), m.get("surface") or d], direction=n, spread=48, kind="splinter", low=False)


BLOCKS = {"hit": _hit, "slap": _hit, "press": None, "blocked": _blocked, "clash": _clash, "wall": _wall, "step": _step, "land": _land, "fall": _land, "stomp": _land, "slide": _slide, "swing": _swing, "scrape": _scrape, "strain": _strain, "stab": _stab, "stuck": _stab}


def chosen(moments: list[dict], swings: int = 9) -> list[dict]:
    """The moments worth an effect. Every blow, but only the swings that carry one or are very fast: when everything has a trail, nothing has."""
    out, sw = [], []
    for m in moments:
        if m["kind"] != "swing":
            out.append(m)
        elif m["with"] == "blade" and m["power"] >= 0.95 or m.get("blow") and m["power"] >= 0.6:
            sw.append(m)
    sw = sorted(sw, key=lambda m: -(m["power"] + (1 if m["with"] == "blade" else 0)))[:swings]
    return sorted(out + sw, key=lambda m: m["t"])


def answer(s: Scene, moments: list[dict], colors: dict | None = None, styles: dict | None = None, swings: int = 9) -> list[dict]:
    """Puts an effect on every moment that deserves one and gives back which ones got it. `colors` changes "dust", "trail", "hit" or "sparks";
    `styles` = {kind: function(scene, moment, colors)} makes a kind your own, {kind: None} leaves it out."""
    c, how, got = {**QUIET, **(colors or {})}, {**BLOCKS, **(styles or {})}, []
    names, dust = set(), []
    for m in chosen(moments, swings):
        f = how.get(m["kind"])
        if f is None or m["t"] >= s.seconds - 0.05:
            continue
        if m["kind"] in DUSTY:  # a heap of falls and steps in one place is one cloud, not five
            near = sum(1 for t, at in dust if m["t"] - t < 0.6 and sum((a - b) ** 2 for a, b in zip(at, m["at"])) < 49)
            if near:
                m = {**m, "power": m["power"] * 0.62 ** near}
                if m["power"] < 0.4:
                    continue
            if m["kind"] != "step" or m["power"] >= 0.75:
                dust.append((m["t"], m["at"]))
        name, i = m["kind"], 2
        while name in names:
            name, i = f"{m['kind']}-{i}", i + 1
        names.add(name)
        if len(s.marks) < 60:
            s.mark(name, m["t"])
        f(s, m, c)
        got.append(m)
    return got


def scene(id: str, moments: list[dict], seconds: float, **k) -> Scene | None:
    """A whole effect out of the moments of one shot, its root in the middle of the set. None when nothing in it asks for one."""
    root = k.pop("root", None)
    s = Scene(id, seconds=seconds, world="void", caster=None, root=root, palette="#E8E2D8")
    answer(s, moments, **k)
    return s if s.layers else None
