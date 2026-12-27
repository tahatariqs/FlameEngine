"""Effects for a fight, hung on what really happens in it. `answer(scene, moments)` takes a list of moments (from Flame Motion's
`moments(shot)`, or written by hand) and puts the fitting block on each one: a star where a fist lands, sparks where blades meet, dust where
feet come down or slide, a trail behind what is fast, a crater where somebody is thrown into a wall. How big follows from how hard.

A moment is a dict: kind, t, at, way, power, and where it applies until, normal, surface, floor, path, with, speed. Places are studs of the
scene (Y up, forward is -Z). See `BLOCKS` for what each kind becomes; `styles` changes or leaves out single kinds.
"""
from __future__ import annotations

import math

from .kit import Scene, mix, np_unit

QUIET = {"dust": "#A89680", "trail": "#DCE8F4", "hit": "#FFE2B0", "sparks": "#FF9A3C", "fire": "ember", "smoke": "#2A2024", "impact": None}  # colours when nobody asks for others: plain air, plain dust


SOFT = {"carpet", "cloth", "grass", "dirt", "mud", "sand", "snow", "leaves"}  # steel throws no sparks off these
DUSTY = {"step", "land", "fall", "stomp", "slide"}


def _dust(m: dict, colors: dict) -> str:
    """Dust has the colour of what it comes off, but pale and dry. Floors that are nearly alike share one: each colour is a picture of its own."""
    if not m.get("surface"):
        return colors["dust"]
    c = mix(mix(m["surface"], "#BCA88C", 0.88), "#FFFFFF", 0.10)
    return "#" + "".join(f"{min(255, round(int(c[i:i + 2], 16) / 20) * 20):02X}" for i in (1, 3, 5))


def _hit(s, m, c):
    s.hit(m["t"], m["at"], m["way"], m["power"], c["hit"])
    if m["power"] >= 1.4 and m.get("blow") not in ("cut", "thrust"):  # an edge goes through and pushes nothing before it
        _burst(s, m, c)


def _burst(s, m, c):
    """What a really hard blow does to the air: a simulated burst that rolls out behind the body, the way the blow went, tears open and is gone, with hot flecks in it.
    No two look alike."""
    p, w, at = m["power"], np_unit(m["way"]), m["at"]
    n = s._names.get("hit-air", 0)
    s._name("hit-air")
    e = s.palette(c.get("burst") or "ember")  # out of what this fighter is made of, in their own colour of it
    art = s.fluid("burst", [mix(e.dark, "#000000", 0.5), mix(e.dark, "#000000", 0.15), mix(e.dark, e.main, 0.5), e.main, mix(e.main, e.hot, 0.5), mix(e.hot, "#FFFFFF", 0.4)], 1024, 4, 0.5, seed=5 + n % 3, look="fire")
    T, z = 0.17 + 0.05 * p, 3.0 + 2.0 * p
    out = tuple(a + b * (1.6 + 0.8 * p) for a, b in zip(at, w))
    s.film(m["t"] + 0.03, T, out, art, z, angle=(83 * n) % 360, brightness=1.35, grow=1.7, begin=0.14, loops=0.46, front=-1.6, opacity=[[0, 1.0], [T * 0.45, 0.7], [T, 0]], move=[[0, [0, 0, 0], "ease-out"], [T, [round(b * 2.2 * p, 3) for b in w]]], name="hit-air")
    s.sparks(m["t"] + 0.02, at, round(22 * p), (24, 44 + 24 * p), (0.20, 0.48), 0.17, ["#FFFFFF", e.hot, e.main], 40, w, (58, 58), 1.8, 3.6)


def _blocked(s, m, c):
    s.hit(m["t"], m["at"], m["way"], m["power"] * 0.62, c["hit"])


def _clash(s, m, c):
    n, w = m.get("normal", (0, 1, 0)), m["way"]
    s.clang(m["t"], m["at"], [w[0] * 0.6 + n[0] * 0.2, w[1] * 0.4 + 0.55, w[2] * 0.6 + n[2] * 0.2], m["power"], c["sparks"])
    if m["power"] >= 1.8:  # the clash everything has led up to: a swarm of hot sparks on every side, embers that hang in the air, and light on both faces
        q, k = s.palette(c["sparks"]), m["power"]
        cs = ["#FFF3D0", mix(q.main, "#FFFFFF", 0.3), q.main]
        s.sparks(m["t"], m["at"], round(44 * k), (16, 52), (0.35, 0.95), 0.16, cs, 30, (0, 1, 0), (180, 180), 1.4, 3.6)
        s.embers(m["t"] + 0.03, 1.1, m["at"], round(26 * k), (2.6, 2.0, 2.6), 0.22, cs, rise=2.5)
        s.light(m["t"], 0.55, m["at"], 2.2 * k, 17, mix(q.main, "#FFE9C8", 0.4))


def _glint(s, m, c):
    """An eye or an edge that catches the last light."""
    s.star(m["t"], m["at"], 2.6 * m["power"], 0.30, c["hit"], power=2.0, light=False)


def _fits(m, size):
    """No crater is wider than what it is in: over the edge of a wall it would hang in the air."""
    return min(size, max(1.5, 2.2 * m["room"])) if "room" in m else size


def _wall(s, m, c):
    s.dent(m["t"], m["at"], m["normal"], size=_fits(m, 6.5 + 2.6 * m["power"]), power=m["power"], color=m.get("surface") or c["dust"], floor=m.get("floor", 0.0), made=m.get("made") or "stone")


def _slam(s, m, c):
    under = "#7A5C46" if m.get("made") in ("carpet", "cloth") else m.get("surface") or c["dust"]  # what breaks is the floor below the carpet
    s.dent(m["t"], (m["at"][0], m["at"][1] + 0.03, m["at"][2]), (0, 1, 0), size=8.0 + 2.6 * m["power"], power=m["power"], color=under, floor=m["at"][1], made=m.get("made") or "stone")
    s.light(m["t"], 0.22, (m["at"][0], m["at"][1] + 4, m["at"][2]), 2.4 * m["power"], 22, "#FFF1DC")


def _scar(s, m, c):
    up = abs(m["normal"][1]) > 0.5
    s.ruin(m["at"], m["normal"], size=_fits(m, ((8.0 if up else 6.5) + 2.6 * m["power"]) * (0.8 if m.get("burnt") else 1.0)), color="#2B2320" if m.get("burnt") else "#7A5C46" if up and m.get("made") in ("carpet", "cloth") else m.get("surface") or c["dust"], floor=m.get("floor", 0.0), made=m.get("made") or "stone")


def _breach(s, m, c):
    n, p, wood = m["normal"], m["power"], m.get("surface") or "#7A4028"
    pale = mix(mix(wood, "#B8A890", 0.6), "#FFFFFF", 0.15)
    s.debris(m["t"], m["at"], int(26 * p), (0.10, 0.55), (22, 46 * p), 0.4, 58, (0.9, 1.7), m.get("floor", 0.0) - m["at"][1], 2.0, colors=[wood, mix(wood, "#FFFFFF", 0.3), mix(wood, "#000000", 0.3)], direction=n, spread=52, kind="splinter", low=False)
    s.puff(m["t"], m["at"], 4.6 * p, int(9 * p), (12, 30 * p), 0.55, pale, 0.5, way=(n[0], 0.15, n[2]), spread=70, reach=1.2)
    s.puff(m["t"] + 0.05, (m["at"][0], m.get("floor", 0.0) + 0.6, m["at"][2]), 3.4 * p, int(8 * p), (6, 18), 0.7, pale, 0.42, way=(n[0], 0.05, n[2]), spread=110, reach=1.4)
    s.rays(m["t"], m["at"], int(16 * p), 3.0, (50, 100), (0.10, 0.22), "#FFF1DC", 1.4, (50, 50), n)
    s.light(m["t"], 0.24, [a + b * 3 for a, b in zip(m["at"], n)], 2.6 * p, 22, "#FFE2B0")


def _step(s, m, c):
    if m["power"] >= 0.75:
        s.puff(m["t"], (m["at"][0], m["at"][1] + 0.2, m["at"][2]), 0.8 + 0.9 * m["power"], 3 + int(3 * m["power"]), (3, 6 + 5 * m["power"]), 0.34 + 0.12 * m["power"], _dust(m, c), 0.5, reach=0.5)


def _land(s, m, c):
    s.thud(m["t"], m["at"], m["power"], _dust(m, c), m.get("way"))


def _puff(s, m, c):
    """A foot that pushes off a wall, a hand that slaps a table: a bit of dust that comes straight off it, a few chips."""
    n, k, d = m["normal"], m["power"], _dust(m, c)
    s.puff(m["t"], [a + b * 0.2 for a, b in zip(m["at"], n)], 1.0 + 0.9 * k, 4 + int(4 * k), (4, 9 + 6 * k), 0.4 + 0.1 * k, d, 0.6, normal=n)
    s.debris(m["t"], [a + b * 0.15 for a, b in zip(m["at"], n)], int(3 + 5 * k), (0.05, 0.2), (6, 12 + 8 * k), 0.7, 58, (0.5, 1.0), m.get("floor", 0.0) - m["at"][1], 0.2, colors=[mix(m.get("surface") or d, "#FFFFFF", 0.2), m.get("surface") or d], direction=n, spread=60, kind="splinter", low=False)


def _slide(s, m, c):
    if m["power"] >= 0.7:
        s.scuff(m["t"], m["path"], m["power"], _dust(m, c))


def _skid(s, m, c):
    """Tyres that slide or spin: thick volumetric smoke boils up behind them, stays where it was made and shades itself; black marks lie where they went."""
    p, path = m["power"], m["path"]
    t, T = path[0][0], path[-1][0] - path[0][0]
    if T < 0.12:
        return s.scuff(m["t"], path, 1.15 * p, "#E6E8EC")
    tyre = s.point(s._name("tyre"), (0, 0, 0))
    s.move(tyre, t, [(round(q[0] - t, 4), tuple(round(v, 3) for v in q[1]), "linear") for q in path])
    far = sum(math.dist(a[1], b[1]) for a, b in zip(path, path[1:]))
    s.smoke(t, T, tyre, "tire", 10.0 + 5.0 * p, "#FAFBFD", power=min(1.5, 0.85 + 0.45 * p), count=round(min(120, max(46 * T, 40, far / 0.9))), opacity=0.9, floor=m.get("floor", 0.0))  # so close together that a fast car drags a wall behind it, not a row of balls
    s.skid(t, T, (tyre, (0, 0.05, 0)), 1.1)
    s.add("stream", t, T, tyre, "rubber", asset=s.fleck_art, rate=22 * p, lifetimeSeconds=[0.3, 0.7], speed=[8, 22], spreadDegrees=[70, 30], acceleration=[0, -60, 0], size=[[0, 0.15], [1, 0.07]], color="#15161A", lightEmission=0, lightInfluence=1, importance=3)


def _crash(s, m, c):
    """Metal into something hard: a burst of glass and paint, sparks, a rolling ring of dust, and smoke that goes on climbing out of the front."""
    n, p, at = m["normal"], m["power"], m["at"]
    floor = m.get("floor", 0.0)
    s.debris(m["t"], at, int(24 * p), (0.06, 0.3), (18, 44 * p), 0.35, 62, (0.8, 1.7), floor - at[1], 2.4, colors=["#DCE8F2", "#A9BACB", "#3A3F4B"], direction=[n[0], 0.5, n[2]], spread=75, low=False)
    s.rays(m["t"], at, int(20 * p), 2.6, (40, 95), (0.12, 0.3), "#FFC46A", 2.2, (70, 70), n)
    s.puff(m["t"], at, 3.2 * p, int(6 * p), (10, 26 * p), 0.45, "#8D8A86", 0.5, way=(n[0], 0.3, n[2]), spread=95, reach=1.2)
    s.smoke(m["t"] + 0.02, None, (at[0] + n[0], floor, at[2] + n[2]), "ring", 13 * p, "#A79F94", opacity=0.5, floor=floor)
    s.light(m["t"], 0.16, [a + b * 3 for a, b in zip(at, n)], 3.2 * p, 24, "#FFE2B0")
    if s.seconds - m["t"] > 0.5:
        s.smoke(m["t"] + 0.15, s.seconds - m["t"] - 0.2, (round(at[0] + n[0] * 2.4, 3), round(at[1] + 1.0, 3), round(at[2] + n[2] * 2.4, 3)), "plume", 7 + 2 * p, "#A9ACB4", count=110, floor=floor)


def _swing(s, m, c):
    if m.get("burning"):
        long = sum(math.dist(k[1], k[2]) for k in m["path"]) / len(m["path"])
        s.fire_river(m["t"], m["path"], min(1.5, 0.6 * m["burning"] + 0.4 * m["power"]), c["fire"], width=max(1.6, long * (0.34 if m.get("thin") else 0.72)), burns=round(max(0.26, min(0.5, 30 / max(1.0, m.get("speed", 60)))), 3), light=0.45, behind=2.6)  # the fire is a picture behind the fighter, never a curtain before the face
        return
    # the faster, the shorter it stays: an arc about ten studs long whatever the speed, or a spear fills the screen
    s.swing(m["t"], m["path"], m["power"], c["trail"], hold=round(max(0.05, min(0.13 if m.get("with") == "blade" else 0.09, 10 / max(1.0, m.get("speed", 60)))), 3), face=m.get("with") != "blade")


def _scrape(s, m, c):
    if m.get("made") in SOFT:
        if m["power"] >= 0.5:
            s.scuff(m["t"], m["path"], m["power"] * 0.45, _dust(m, c))
        return
    s.grind(m["t"], m["path"], m.get("normal", (0, 1, 0)), m["power"] * (0.6 if m.get("made") == "wood" else 1.0), c["sparks"])


def _every(seconds, step):
    n = max(2, round(seconds / step))
    return [seconds * i / n for i in range(n + 1)]


def _strain(s, m, c):
    if m.get("against"):  # two powers, each in its own colour
        return s.standoff(m["t"], m["until"] - m["t"], m["at"], m["push"], c["fire"], m["against"], min(1.6, m["power"]), m.get("path"))
    if m.get("with") == "blade":  # steel that grinds on steel spits all the time, right where the two lie on each other
        t, i = m["t"] + 0.3, 0
        end, k = m["until"], min(1.6, m["power"])
        path = m.get("path") or [(t, m["at"])]
        at = lambda x: min(path, key=lambda p: abs(p[0] - x))[1]
        s.light(m["t"], max(0.1, end - m["t"]), at((t + end) / 2), 1.0, 15, "#FFC98A", [[round(x, 3), round((1.5 + 1.1 * ((n * 7) % 5) / 4) * k, 2) if x < end - m["t"] - 0.05 else 0] for n, x in enumerate(_every(end - m["t"], 0.07))])
        while t < end - 0.12:
            s.sparks(t, at(t), round((16 + i % 3 * 14) * k), (12, 40), (0.2, 0.6), 0.16, ["#FFF3D0", c["sparks"]], 46, m.get("way") or (0, 1, 0), (130, 130), 1.6, 3.0)
            if i % 2 == 0:
                s.star(t, at(t), 2.6 * k, 0.13, power=2.0, light=False)
            t, i = t + 0.10 + 0.05 * (i * 5 % 3), i + 1


def _burn(s, m, c):
    if m.get("with") == "blade":
        s.blade_fire(m["t"], m["path"], m["power"], c["fire"], 1.35, root=0.55, light=0.5)
    else:
        s.ablaze(m["t"], m["path"], m["power"], c["fire"], 2.0)


def _fuse(s, m, c):
    s.fuse(m["t"], m["path"][0][1], m["path"][-1][1], m["until"] - m["t"], m["power"], c["fire"])


def _snap(s, m, c):
    s.snap(m["t"], m["at"], m["way"], m["power"], m.get("color") or c["trail"])


def _threads(s, ms, c):
    """Every thread of a shot, as one web: each is drawn on its own, and what stands still is spun together."""
    lines, kinds = [], {}
    for m in ms:
        path, t = m["path"], m["t"]
        own = {"at": t, "until": m["until"], "width": round(9.0 * m["thick"], 3), "grow": m.get("drawn", 0), **({"fade": 0} if m.get("stays") else {})}  # tight up to the cut
        if m.get("cut") is not None:
            own |= {"cut": m["cut"], "cut_at": min(0.9, max(0.1, m["share"]))}
        if m.get("fire") is not None:
            own["burn"] = (m["fire"], m["burns"])
        ends = []
        for side in (1, 2):
            P = [k[side] for k in path]
            if max(math.dist(P[0], q) for q in P) < 0.02:
                ends.append(tuple(P[0]))
            else:
                n = s.point(s._name("thread-end"), (0, 0, 0))
                s.move(n, t, [(round(k[0] - t, 4), k[side], "linear") for k in _few(path, 60)])
                ends.append(n)
        kinds.setdefault(m.get("color") or c["trail"], []).append((*ends, own))
    for color, lines in kinds.items():
        s.web(0.0, s.seconds, lines, palette="blood" if color.upper() in ("#C8203A", c.get("blood")) else color, seed=len(lines))


def _few(path, most):
    return path if len(path) <= most else [path[round(i * (len(path) - 1) / (most - 1))] for i in range(most)]


def _blast(s, m, c):
    s.explosion(m["t"], m["at"], 11 * m["power"], 1.0, c["fire"], c["smoke"], floor=m.get("floor", 0.0), behind=m.get("behind", 0.0))


def _stroke(s, m, c):
    left = m["until"] - m["path"][-1][0]
    if m.get("burning"):
        s.fire_river(m["t"], m["path"], m["power"], c["fire"], width=1.25 * max(math.dist(k[1], k[2]) for k in m["path"]), burns=round(max(0.3, left), 3), rise=1.2, light=0.8 * m["power"], behind=2.6)
    else:
        s.swing(m["t"], m["path"], m["power"], c["trail"], hold=round(max(0.1, left), 3), face=True)


def _steam(s, m, c):
    """A breath in the cold: a thin stream that leaves the mouth, widens, slows down and is gone."""
    k, w = m["power"], m["way"]
    down, at = (w[0], w[1] - 0.75, w[2]), tuple(q + d for q, d in zip(m["at"], (w[0] * 0.15, -0.22, w[2] * 0.15)))  # it leaves the mouth, not the cheek, and sinks before it spreads
    for i in range(7):
        s.puff(m["t"] + 0.05 * i, at, 0.36 + 0.26 * k, 2, (2.0 + 1.6 * k, 3.6 + 2.6 * k), 0.7 + 0.2 * k, "#E8F1FA", 0.34, normal=down, way=down, spread=8, rise=-0.4)


def _impact(s, m, c):
    s.impact_frame(m["t"], 0.125, 0.03, c["impact"])


def _stab(s, m, c):
    n, p, d = m["normal"], m["power"], _dust(m, c)
    if abs(n[1]) < 0.5:
        s.puff(m["t"], [a + b * 0.3 for a, b in zip(m["at"], n)], 1.2 + p, 5 + int(3 * p), (5, 14), 0.5, d, 0.6, normal=n)
    else:
        s.thud(m["t"], m["at"], p * 0.7, d)
    s.debris(m["t"], [a + b * 0.2 for a, b in zip(m["at"], n)], int(8 + 8 * p), (0.06, 0.28), (8, 16 + 8 * p), 0.7, 60, (0.6, 1.2), (m.get("floor", 0.0) if abs(n[1]) < 0.5 else m["at"][1]) - m["at"][1] - n[1] * 0.2, 0.2, colors=[mix(m.get("surface") or d, "#FFFFFF", 0.25), m.get("surface") or d], direction=n, spread=48, kind="splinter", low=False)


def _sever(s, m, c):
    """The one cut that decides: a drawn impact frame in which both are dark shapes, a line as thin as a hair through the one who is cut, and only then
    what bursts out of it."""
    t, p, w = m["t"], m["at"], m.get("way") or (1, 0, 0)
    color = c["fire"] if m.get("burning") else c["hit"]
    s.ink_frame(t, p, 0.125, palette=color, deep=1.9, floor=m.get("floor", 0.0))
    s.screen_cut(t + 0.10, p, 0.24, angle=round(math.degrees(math.atan2(w[1], math.hypot(w[0], w[2]) or 1e-6)) + (8 if m["power"] > 0 else 0), 1), width=0.055, palette=color, power=0.8)
    s.sparks(t + 0.12, p, round(40 * m["power"]), (20, 60), (0.3, 0.9), 0.2, ["#FFFFFF", "#FFE9C0"], 60, w)
    s.shake(t + 0.1, 0.9 * m["power"], 0.5)


def _wound(s, m, c):
    """A cut that opens late: a thin line of light, and what comes out of it."""
    t, p, k, color = m["t"], m["at"], m["power"], c["fire"] if m.get("burning") else c["hit"]
    q = s.palette(color)
    s.star(t, p, 3.4 * k, 0.22, color, power=2.4, light=False)
    s.sparks(t, p, round(34 * k), (8, 30), (0.4, 1.0), 0.2, [q.hot, q.main, "#FFFFFF"], 60, m.get("way") or (0, 1, 0))
    s.embers(t, 0.9, p, 40, (1.6, 1.2, 1.6), 0.26, [q.hot, q.main], rise=4)
    s.light(t, 0.7, p, 2.6 * k, 14, q.main)


def _arc(p, v, seconds: float, floor: float, heavy: float = 44.0, n: int = 9) -> list:
    """The way of something thrown, until it meets the floor: [(seconds, place)]."""
    out = []
    for j in range(n):
        t = seconds * j / (n - 1)
        y = p[1] + v[1] * t - heavy * t * t / 2
        out.append((round(t, 4), (round(p[0] + v[0] * t, 3), round(max(floor + 0.08, y), 3), round(p[2] + v[2] * t, 3))))
        if y <= floor + 0.08:
            break
    return out


def _runs(s, m, seconds: float) -> None:
    """Blood out of wounds that move: `wounds` with places in the scene (see Scene.blood), as Flame Motion works them out."""
    floor = m.get("floor", 0.0)
    ground = (round(m["at"][0], 3), floor, round(m["at"][2], 3))
    rows = [{**w, "p": [[p[0] - ground[0], p[1] - floor, p[2] - ground[2]] for p in w["p"]]} for w in m["wounds"]]
    s.blood(m["t"], rows, ground, seconds, amount=m.get("amount", 1.0), wide=m.get("wide", 18.0), since=m.get("since", 0.0))


def _bleed(s, m, c):
    """An edge that went into somebody: wet ropes of blood thrown out the way the blade went, beads that rain down, dark spots where they land."""
    if m.get("wounds"):
        return _runs(s, m, 2.0)
    from .elements import Element
    t, p, k, w, floor = m["t"], m["at"], m["power"], m.get("way") or (1, 0, 0), m.get("floor", 0.0)
    e, r, n = Element(s, "blood"), s.rng, len(s.layers)
    flat = math.hypot(w[0], w[2]) or 1.0
    ahead = (w[0] / flat, w[2] / flat) if math.hypot(w[0], w[2]) > 0.2 else (1.0, 0.0)
    e.bits(t, None, p, 1.0 + 0.3 * k, k, 0.7, burst=int(34 * k), grain=1.5)
    for i in range(2 + round(k)):
        go, up, off = (9 + 7 * r.random()) * (0.6 + 0.3 * k), 6 + 9 * r.random(), (r.random() - 0.5) * 9
        path = _arc(p, (ahead[0] * go - ahead[1] * off, up, ahead[1] * go + ahead[0] * off), 0.62, floor)
        if len(path) > 2 and s.seconds - t > path[-1][0] + 0.08:
            e.trail(t + 0.012 * i, path, 0.5, 0.34 + 0.12 * k * r.random(), 0.22)
            if path[-1][1][1] < floor + 0.2 and s.seconds - t - path[-1][0] > 0.4:
                L = min(4.0, s.seconds - t - path[-1][0] - 0.04)
                s.lake(t + path[-1][0], L, (path[-1][1][0], floor, path[-1][1][2]), 1.0 + 0.8 * r.random(), "blood", 0.8, 0.08, rings=1)
    _unlit(s, n)


def _unlit(s, n: int) -> None:
    """Blood gives no light."""
    s.layers[n:] = [l for l in s.layers[n:] if "light" not in (l.get("type"), l.get("kind"))]


def _split(s, m, c):
    """Somebody comes apart in two halves: blood bursts out along the seam to all sides, falls in ropes, and a pool runs out under where they lie. Without blood
    (m["blood"] is not set) a white flash along the cut and nothing more."""
    from .elements import Element
    t, p, k, floor = m["t"], m["at"], m["power"], m.get("floor", 0.0)
    if not m.get("blood"):
        s.star(t, p, 3.0 * k, 0.2, c["hit"], power=2.0, light=False)
        s.sparks(t, p, round(30 * k), (10, 34), (0.3, 0.8), 0.2, ["#FFFFFF", c["hit"]], 60)
        return
    if m.get("wounds"):
        return _runs(s, m, 4.0)
    e, r, n = Element(s, "blood"), s.rng, len(s.layers)
    e.bits(t, None, p, 1.9, k, 0.9, burst=int(90 * k), grain=1.4)
    e.bits(t + 0.05, 0.5, p, 1.1, 1.2 * k, 0.8, grain=1.4)
    for i in range(9):
        a = 6.283 * (i + r.random() * 0.7) / 9
        go, up = 4 + 11 * r.random(), 5 + 13 * r.random()
        path = _arc((p[0] + math.cos(a) * 0.7, p[1], p[2] + math.sin(a) * 0.4), (math.cos(a) * go, up, math.sin(a) * go), 0.8, floor)
        if len(path) > 2 and s.seconds - t > path[-1][0] + 0.1:
            e.trail(t + 0.02 * (i % 4), path, 0.7, 0.30 + 0.26 * r.random(), 0.26)
    left = s.seconds - t - 0.5
    if left > 0.3:
        _puddle(s, t + 0.5, left, (p[0], floor, p[2]), 6.0, min(2.2, left * 0.9))
    _unlit(s, n)


PUDDLE = """
// What ran out of somebody and lies on the ground, seen from above: tongues that crept into every dip, a dark thin rim, a thick middle, a broken wet light on it.
uniform float many; // = 5.0
vec4 paint(vec2 uv, vec2 p){
  vec2 w=vec2(fbm(p*1.5+3.),fbm(p*1.5+11.)); vec2 q=p+w*.34; float r=length(q*vec2(1.,1.18)), an=atan(q.y,q.x);
  float reach=.50+.20*noise(vec2(cos(an),sin(an))*1.5+SEED)+.17*noise(vec2(cos(an),sin(an))*many*.8+SEED*2.); float depth=reach-r;
  for(int i=0;i<7;i++){ float f=float(i); float a=TAU*hash(f*3.7); vec2 c=vec2(cos(a),sin(a))*(reach*.55+.30+.12*hash(f*5.1)); depth=max(depth,(.022+.05*hash(f*9.3))-length((p-c)*vec2(1.,1.3))); }
  float thick=smoothstep(0.,.20,depth); float x=mix(.10,.22,thick); x+=.05*fbm(p*4.);
  float wet=ridged(p*1.6+w,0.,3)+.35*(p.y-p.x); x=mix(x,.36,smoothstep(.98,1.06,wet)*thick); x=mix(x,.62,smoothstep(1.16,1.19,wet)*thick);
  return vec4(ramp(clamp(x,.02,1.)),smoothstep(0.,.012,depth)*mix(.82,.97,thick)); }
"""


def _puddle(s, t: float, seconds: float, at, size: float, grow: float) -> None:
    """Blood on the ground: uneven, dark, and it creeps outward for `grow` seconds. It lies there to the end."""
    for i, (k, x, z, late) in enumerate(((1.0, 0.0, 0.0, 0.0), (0.66, 0.36, 0.20, 0.25), (0.52, -0.34, -0.26, 0.45))):
        T = seconds - late
        if T < 0.25:
            continue
        w, g = size * k, min(max(grow - late, 0.05), T)
        s.add("card", t + late, T, (round(at[0] + x * size, 3), round(at[1] + 0.05 + 0.012 * i, 3), round(at[2] + z * size, 3)), "puddle", asset=s.paint(PUDDLE, 1024, "blood", seed=5 + 6 * i), blend="alpha", rotation=[0, 70 * i, 0],
              size=[[0, [w * 0.10] * 2, "ease-out"], [round(g * 0.4, 3), [w * 0.62] * 2, "ease-out"], [round(g, 3), [w] * 2], [T, [w * 1.02] * 2]] if g > 0.1 else [[0, [w] * 2], [T, [w * 1.05] * 2]], opacity=[[0, 1], [T, 1]], brightness=0.75, importance=7)


def _pool(s, m, c):
    """What ran out of somebody before the cut to this picture: it goes on where it was."""
    if m.get("wounds"):
        return _runs(s, m, 4.0)
    _puddle(s, m["t"], max(0.3, s.seconds - m["t"] - 0.02), (m["at"][0], m.get("floor", 0.0), m["at"][2]), 5.0 * m["power"], 0.05)


def _burnt(s, m, c):
    """The ground where something great struck before this picture: broken, and still full of what it was made of."""
    S, at = _size(m, 18), (m["at"][0], m.get("floor", 0.0), m["at"][2])
    if m.get("hole", True):
        s.ruin(at, (0, 1, 0), size=S * 0.8, color=m.get("surface") or c["dust"], floor=at[1], made=m.get("made") or "stone")
    _of(s, m).aftermath(at, S, min(1.5, m["power"]), m.get("age", 0.0), m["t"])


def _ashes(s, m, c):
    """Somebody who has lost burns away: tongues of fire run up every part of them, then glowing flakes keep the shape of the body for a moment and the
    wind takes them. `body` = where its parts are, `over` = how many seconds it takes until nothing is left of them (Flame Motion lets them char and crumble meanwhile)."""
    t, p, k, over = m["t"], m["at"], m["power"], m.get("over", 0.0)
    q = s.palette(c["fire"] if m.get("burning") else c["hit"])
    body, art, T = m.get("body") or [p], s._licks(c["fire"] if m.get("burning") else c["hit"], 4, True), min(2.6, max(0.6, s.seconds - t - 0.05))
    n = len(body)
    s.glow(t - 0.04, 0.55, p, 11 * k, q.main, 1.2, 0.8, behind=1.5)
    for i, b in enumerate(body):
        def thrown(at, name, count, **look):  # all at once, or as long as they go on crumbling
            if over > 0.1 and s.seconds - at > 0.15:
                L = min(over, s.seconds - at - 0.05)
                s.add("stream", at, L, tuple(b), name, rate=max(4, round(count / L)), space="world", **look)
            else:
                s.add("burst", at, None, tuple(b), name, count=count, space="world", **look)
        if m.get("burning"):
            thrown(t - 0.05 - 0.25 * over, "ashes-fire", max(3, round(42 * k / n * (1.6 if over > 0.1 else 1))), asset=art, lifetimeSeconds=[0.22, 0.62], speed=[1, 7], spreadDegrees=[70, 70], acceleration=[0, 16, 0], drag=1.6, emitter={"shape": "Box", "size": [1.0, 1.1, 1.0]},
                   size=[[0, 0.7 * k], [0.3, 1.5 * k], [1, 0.3 * k]], squash=0.6, rotationDegrees=[-40, 40], opacity=[[0, 1], [0.7, 1], [1, 0]], color="#FFFFFF", brightness=1.4, lightEmission=0.4, lightInfluence=0, zOffset=0.6, importance=8)
        for color, many, light, big in (([[0, "#FFFFFF"], [0.15, q.hot], [0.6, q.main], [1, q.dark]], 420, 3.4, 0.34), ([[0, q.main], [0.2, "#4A3A38"], [1, "#1A1416"]], 320, 1.0, 0.42)):
            thrown(t, "ashes-flakes", max(6, min(110, round(many * k / n))), asset=s.fleck_art, lifetimeSeconds=[T * 0.45, T], speed=[0.2, 2.6], spreadDegrees=[180, 180], acceleration=[2.4, 3.4, 0.8], drag=0.5, emitter={"shape": "Box", "size": [1.1, 1.4, 1.0]},
                   size=[[0, big], [0.7, big * 0.7], [1, 0]], opacity=[[0, 1], [0.8, 0.9], [1, 0]], color=color, brightness=light, lightEmission=1 if light > 1 else 0, lightInfluence=0 if light > 1 else 0.6, importance=8 if light > 1 else 5, rotationDegrees=[0, 360], rotationSpeed=[-160, 160])
    s.light(t, min(T, 1.2), p, 4.5 * k, 24, q.main)


def _ignite(s, m, c):
    """Fire that breaks out of somebody: a flash behind them, a ring over the ground, embers. No ball of fire: they stay in sight."""
    t, p, k, q = m["t"], m["at"], m["power"], s.palette(c["fire"])
    ground = (p[0], m.get("floor", 0.0) + 0.3, p[2])
    s.glow(t, 0.5, p, 13 * k, q.main, 1.0, 0.6, behind=2.5)
    s.ring(t, ground, 20 * k, 0.45, c["fire"])
    s.sparks(t, p, round(60 * k), (16, 50), (0.4, 1.1), 0.24, [q.hot, q.main, "#FFFFFF"], 70)
    s.embers(t, 0.8, ground, 60, (6, 1, 6), 0.3, [q.hot, q.main], rise=9)
    s.light(t, 0.6, p, 4 * k, 26, q.main)


# --- big moves inside a fight: s.mark("finish", 0.6, who="red", on="blue", power=1.4) or with where=(right, up, forward) ------------------
def _of(s, m):
    """The element of whoever does it; light when they have none."""
    from .elements import Element
    q = m.get("element")
    return q if isinstance(q, Element) else Element(s, q or "light")


def _size(m, usual):
    return round(m.get("size", usual * max(0.5, m["power"])), 2)


def _finish(s, m, c):
    _of(s, m).finish(m["t"], m["at"], _size(m, 20), m["power"], m.get("floor", 0.0))


def _slash(s, m, c):
    _of(s, m).cut(m["t"], m["at"], _size(m, 12), m.get("angle", 20), 0.5, m["power"], m.get("flip", False))


def _storm(s, m, c):
    s.slash_storm(m["t"], m.get("seconds", 1.0), m["at"], _size(m, 13), m.get("count", 8), _of(s, m).pal, m["power"])


def _tear(s, m, c):
    s.screen_cut(m["t"], m["at"], m.get("seconds", 0.45), m.get("angle", 78), palette=_of(s, m).pal, power=m["power"], behind=m.get("behind", 3.0))


def _ink(s, m, c):
    s.ink_frame(m["t"], m["at"], m.get("seconds", 0.13), m.get("style", "burst"), _of(s, m).pal, floor=m.get("floor", 0.0))


def _rift(s, m, c):
    s.rift(m["t"], m.get("seconds", 3.0), m["at"], _size(m, 40), angle=m.get("angle", 90), inside=m.get("inside", "eye"), palette=_of(s, m).pal)


def _charge(s, m, c):
    if m.get("small"):  # in one hand: drawn in from all sides, and the hand is the brightest thing there is
        e, T, p = _of(s, m), m.get("seconds", 0.6), m["power"]
        s.pull(m["t"], T, m["at"], 5.0 + p, 26 * p, e.pal.hot)
        s.glow(m["t"], T, m["at"], 2.6 * p, e.pal.hot, 1.6)
        s.light(m["t"], T, m["at"], 2.6 * p, 12, e.pal.main)
        return
    at = (m["at"][0], m.get("floor", 0.0) + 3.0, m["at"][2])
    _of(s, m).charge(m["t"], m.get("seconds", 1.0), at, m["power"], 3.6, 7.0)


def _ring(s, m, c):
    s.ring(m["t"], (m["at"][0], m.get("floor", 0.0) + 0.2, m["at"][2]), _size(m, 30), m.get("seconds", 0.6), _of(s, m).pal)


def _roots(s, m, c):
    s.roots(m["t"], m.get("seconds", 2.0), (m["at"][0], m.get("floor", 0.0), m["at"][2]), _size(m, 7), _size(m, 8), palette=_of(s, m).pal, reach=m["at"])


def _cloud(s, m, c):
    e = _of(s, m)
    s.ink_cloud(m["t"], m["at"], _size(m, 9), m.get("seconds", 1.6), e._ramp(), m["power"])


# what each does, for people who list them
POWERS = {"finish": "the blow that ends it: impact frame, crossed cuts, the element's own great burst, a crater, what goes on burning", "slash": "one sword cut of the element, drawn big (angle=, flip=)",
          "storm": "cut after cut on somebody, faster and faster, one great one last (seconds=, count=)", "tear": "the whole picture is cut by a band of light (angle=)", "ink": "a drawn black and white impact frame (style=\"burst\" or \"swirl\")",
          "rift": "the sky or the air tears open and something looks out (inside=\"eye\", \"fire\", \"void\", \"nebula\"; seconds=)", "charge": "the element gathers round somebody (seconds=)", "ring": "a shock ring over the ground",
          "roots": "glowing roots burst out of the ground and hold somebody (seconds=)", "cloud": "ink, blood or poison that blooms in the air (seconds=)", "blast": "an explosion"}

BLOCKS = {"finish": _finish, "slash": _slash, "storm": _storm, "tear": _tear, "ink": _ink, "rift": _rift, "charge": _charge, "ring": _ring, "roots": _roots, "cloud": _cloud, "hit": _hit, "slap": _hit, "press": None, "blocked": _blocked, "clash": _clash, "glint": _glint, "wall": _wall, "slam": _slam, "scar": _scar, "breach": _breach, "step": _step, "land": _land, "fall": _land, "stomp": _land, "slide": _slide, "burnt": _burnt, "skid": _skid, "crash": _crash, "engine": None, "swing": _swing, "scrape": _scrape, "strain": _strain, "stab": _stab, "stuck": _stab,
          "burn": _burn, "fuse": _fuse, "snap": _snap, "string": None, "thread": _threads, "blast": _blast, "stroke": _stroke, "impact": _impact, "steam": _steam, "puff": _puff, "sever": _sever, "wound": _wound, "ashes": _ashes, "split": _split, "pool": _pool, "ignite": _ignite}


def _powered(s, e, m, c) -> bool:
    """What burns, when it burns with something else than fire: the same moments in their own element, as a picture behind the fighter."""
    kind, n = m["kind"], len(s.layers)
    if kind == "blast" and e.name == "fire":
        _blast(s, m, c)
        return True
    if not m.get("burning") or e.name == "fire" or kind not in ("swing", "stroke", "ignite", "burn"):
        return False
    if kind in ("swing", "stroke"):
        long = sum(math.dist(k[1], k[2]) for k in m["path"]) / len(m["path"])
        left = max(0.3, m["until"] - m["path"][-1][0]) if kind == "stroke" else max(0.26, min(0.5, 30 / max(1.0, m.get("speed", 60))))
        e.trail(m["t"], m["path"], min(1.5, 0.6 * m["burning"] + 0.4 * m["power"]), max(1.6, long * (0.34 if m.get("thin") else 0.9)), round(left, 3))
        for l in s.layers[n:]:
            if l.get("type") == "river":
                l["zOffset"] = round(l.get("zOffset", 0) - 2.6, 2)
        return True
    if kind == "burn" and e.name == "lightning":  # it does not burn, it strikes: bolts out of the fists or all along the blade
        blade = m.get("with") == "blade"
        s.crackle(m["t"], m["path"], m["power"], e.pal, 1.7 if blade else 2.2, (0.35, 0.7, 1.0) if blade else (0.5, 1.1))
        return True
    (_ignite if kind == "ignite" else _burn)(s, m, {**c, "fire": e.pal})
    if kind == "ignite":
        e.bits(m["t"], None, m["at"], 3.0 * m["power"], 1.0, 0.9, burst=40)
        if e.name == "lightning":
            s.bolts(m["t"], 0.4, m["at"], 9 * m["power"], 5, e.pal)
    elif m["until"] - m["t"] > 0.3:
        P = [k[2] for k in m["path"]]
        e.bits(m["t"], m["until"] - m["t"], P[len(P) // 2], 1.6, 0.5, 0.6)
    return True


def chosen(moments: list[dict], swings: int = 9) -> list[dict]:
    """The moments worth an effect. Every blow, but only the swings that carry one or are very fast: when everything has a trail, nothing has."""
    out, sw = [], []
    far = lambda m: sum(math.dist(a[2], b[2]) for a, b in zip(m["path"], m["path"][1:]))
    hot = [m for m in moments if m["kind"] == "swing" and m.get("burning")]
    for m in moments:
        if m["kind"] != "swing":
            out.append(m)
        elif m.get("wind"):
            continue  # it only draws back for the blow
        elif m["with"] != "blade" and any(q["who"] == m["who"] and q["t"] < m["until"] and m["t"] < q["until"] for q in hot):
            continue  # the hand that swings a burning blade needs no trail of its own
        elif m["with"] == "blade" and not m.get("blow") and far(m) < 8:
            continue  # a blade that is only lifted
        elif m["with"] == "blade" and m["power"] >= (0.55 if m.get("burning") or m.get("element") else 0.95) or m.get("blow") and m["power"] >= 0.6:
            sw.append(m)
    sw = sorted(sw, key=lambda m: -(m["power"] + (1 if m["with"] == "blade" else 0)))[:swings]
    return sorted(out + sw, key=lambda m: m["t"])


def answer(s: Scene, moments: list[dict], colors: dict | None = None, styles: dict | None = None, swings: int = 9, elements: dict | None = None) -> list[dict]:
    """Puts an effect on every moment that deserves one and gives back which ones got it. `colors` changes "dust", "trail", "hit" (also the hue of their elements) or "sparks";
    `styles` = {kind: function(scene, moment, colors)} makes a kind your own, {kind: None} leaves it out. `elements` = {who: "fire"} lets the
    blows of that fighter answer in an element (see flame.elements)."""
    from . import elements as E
    hue = (colors or {}).get("fire") or (colors or {}).get("hit")  # their own colour of a hit reaches the element too, unless the element brings one: ("lightning", "crimson")
    power = {who: E.Element(s, *([e, *([hue] if hue else [])] if isinstance(e, str) else e)) for who, e in (elements or {}).items() if e}
    moments = [{**m, "element": power[m["who"]].name} if m.get("who") in power else m for m in moments]
    cuts = [m["t"] for m in moments if m["kind"] == "sever"]  # the blow that decides leaves both to be seen
    moments = [{**m, "thin": True} if m["kind"] == "swing" and any(m["t"] - 0.05 < t < m["until"] + 0.1 for t in cuts) else m for m in moments]
    c, how, got = {**QUIET, "burst": hue, **(colors or {})}, {**BLOCKS, **(styles or {})}, []
    names, dust, threads = set(s.marks), [], [m for m in moments if m["kind"] == "thread" and m["t"] < s.seconds - 0.05]
    if threads and how.get("thread", _threads):
        how.get("thread", _threads)(s, threads, c)
        got += threads
    for m in chosen(moments, swings):
        f = how.get(m["kind"]) if m["kind"] != "thread" else None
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
        if len(s.marks) < 60 and name not in ("scar", "burnt"):
            s.mark(name, m["t"])
        n = len(s.layers)
        if m["kind"] in POWERS and m["kind"] != "blast" and m.get("who") in power:
            f(s, {**m, "element": power[m["who"]]}, c)
            got.append(m)
            continue
        e = power.get(m.get("who"))
        if e and m["kind"] not in (styles or {}) and _powered(s, e, m, c):
            pass
        elif m.get("burning") or not e or m["kind"] in (styles or {}) or not E.answer(e, m):
            f(s, m, {**c, "burst": e.pal, **({"fire": e.pal} if e.name != "fire" else {})} if e else c)
        if m.get("blood") and m["kind"] != "split":
            _bleed(s, m, c)
        for l in s.layers[n:]:
            if l.get("lightInfluence") == 0.25 and m["kind"] != "blast":  # dust in a fight has the light of the place, or it shines at night
                l["lightInfluence"] = 0.85
        got.append(m)
    return got


def scene(id: str, moments: list[dict], seconds: float, tail: float = 0.0, **k) -> Scene | None:
    """A whole effect out of the moments of one shot, its root in the middle of the set. None when nothing in it asks for one.
    `view(t)` = (place, aim, field of view) of the camera, for sheets that have to fill the picture. `tail` = how long what is in the air may go on after the end: fire that goes out before the cut looks like a mistake."""
    root, view = k.pop("root", None), k.pop("view", None)
    s = Scene(id, seconds=seconds + tail, world="void", caster=None, root=root, palette="#E8E2D8")
    s.view = view
    answer(s, moments, **k)
    return s if s.layers else None


OWN = {"thread", "string", "burn", "impact", "sever", "steam", "swing"}  # belongs to one picture and ends with it
LASTS = {"wall", "slam", "scar", "split", "pool"}  # is there until the end
AFTER = 2.4  # seconds in which the rest is over


def whole(id: str, shots: list[tuple], root=None, title: str | None = None, prompt: str = "", tail: float = 0.6, view=None, **k) -> Scene:
    """The effects of a film with cuts as one scene: `shots` = [(start, end, moments with seconds from the start of the film), ...]. What a blow has thrown up goes on
    after a cut until it is over, and what it has broken or spilled lies there to the end. Only what belongs to a picture itself (threads, a burning blade, an impact frame)
    ends with it, and a moment with `clears`, whose smoke would hide everybody in the next picture. A fourth value True says that the next shot is another time or place: then nothing goes on in it."""
    total = shots[-1][1]
    s = Scene(id, seconds=total, world="void", caster=None, root=root, palette="#E8E2D8", title=title, prompt=prompt)
    s.view = view
    for i, (a, *_) in enumerate(shots):
        s.mark(f"shot-{i + 1}", a)
    for i, (_, b, moments, *more) in enumerate(shots):
        fresh = bool(more and more[0])
        own = lambda m: m["kind"] in OWN or m.get("clears", False)
        for mine, end, cut in ((own, b + tail, True), (lambda m: not own(m) and m["kind"] in LASTS, total, False), (lambda m: not own(m) and m["kind"] not in LASTS, b + (tail if fresh else AFTER), fresh)):
            some = [m for m in moments if mine(m)]
            if not some:
                continue
            n, s.seconds = len(s.layers), min(total, end)
            answer(s, some, **k)
            for l in s.layers[n:] if b < total and cut else ():
                l["cutMarker"] = f"shot-{i + 2}"
    s.seconds = total
    return s
