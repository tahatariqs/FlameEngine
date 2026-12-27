"""A car to judge effects on: tyre smoke, headlights, a chase, an explosion under it. It is drawn in previews and films only and never ships, because the game has its own.

    car = s.stand_in_car()                          # nose toward -Z, its wheels on the floor
    s.move(car["binding"], 0, [...], turn=[...])    # it drives, slides, is thrown
    s.burnout(0.4, 3, car); s.headlights(0, 6, car)  # both know where its wheels and lamps are
"""
from __future__ import annotations

import numpy as np

from .sculpt import Model

FACTS = {"wheels": [(-3.1, 0.3, 5.6), (3.1, 0.3, 5.6)], "front": (0, 2.28, -7.8), "apart": 4.1, "exhaust": [(-1.3, 1.15, 8.3), (1.3, 1.15, 8.3)], "tail": (0, 3.05, 7.9), "hood": (0, 3.1, -4.6), "size": (6.8, 5.4, 16.0), "tyre": 1.7}
WHEELS = ((-2.95, -4.6), (2.95, -4.6), (-3.05, 5.0), (3.05, 5.0))
TYRE = 1.66


def _loft(m: Model, rows) -> None:
    """A closed shell through cross-sections (z, half width, floor, belt line, top, half width of the top)."""
    P = []
    for z, w, lo, belt, top, tw in rows:
        half = [(w * 0.90, lo), (w, lo + 0.35 * (belt - lo)), (w * 0.99, belt), (tw + 0.35 * (w - tw), belt + 0.75 * (top - belt)), (tw, top), (tw * 0.5, top + 0.05)]
        P.append([(x, y, z) for x, y in half] + [(0, top + 0.07, z)] + [(-x, y, z) for x, y in half[::-1]])
    P = np.array(P)
    m.sheet(P, smooth=False)
    for q in (P[0], P[-1]):
        m.sheet(np.stack([q, np.repeat(q.mean(0)[None], len(q), 0)]), smooth=False)


def body(color: str) -> Model:
    m = Model(4)
    m.part("body", color)
    _loft(m, [(-8.0, 2.5, 1.0, 1.75, 2.1, 2.1), (-7.6, 2.95, 0.8, 2.0, 2.45, 2.3), (-6.6, 3.1, 0.7, 2.4, 2.85, 2.3), (-5.6, 3.28, 0.7, 2.75, 3.1, 2.4), (-4.6, 3.35, 0.7, 2.9, 3.2, 2.4), (-3.4, 3.2, 0.7, 2.85, 3.3, 2.45), (-1.5, 3.02, 0.7, 2.8, 3.5, 2.6),
              (1.5, 3.02, 0.7, 2.85, 3.6, 2.6), (3.4, 3.25, 0.7, 3.05, 3.7, 2.6), (4.9, 3.45, 0.7, 3.2, 3.75, 2.6), (6.2, 3.38, 0.8, 3.15, 3.72, 2.55), (7.2, 3.15, 0.95, 3.0, 3.6, 2.5), (7.6, 2.95, 1.2, 2.8, 3.4, 2.4)])
    m.part("glass", "#0C1018")
    _loft(m, [(-2.4, 2.3, 3.2, 3.3, 3.45, 2.1), (-0.3, 2.42, 3.3, 4.6, 5.15, 1.75), (1.4, 2.42, 3.3, 4.75, 5.35, 1.8), (3.0, 2.36, 3.3, 4.55, 5.1, 1.75), (5.4, 2.2, 3.4, 3.6, 3.8, 1.8)])
    m.part("roof", color)
    _loft(m, [(-0.25, 1.98, 5.05, 5.12, 5.22, 1.75), (1.4, 2.02, 5.2, 5.32, 5.44, 1.8), (3.0, 1.96, 5.0, 5.08, 5.18, 1.75)])
    for x in (-1, 1):
        m.tube([(x * 2.12, 3.35, -2.3), (x * 1.98, 5.02, -0.3), (x * 2.02, 5.2, 1.4), (x * 1.96, 5.0, 3.0), (x * 2.0, 3.7, 5.3)], 0.11, 6)
        m.box((0.5, 0.42, 0.35), (x * 3.2, 3.75, -1.7))
    m.part("trim", "#121318")
    for size, at in (((6.4, 0.16, 1.5), (0, 5.0, 7.0)), ((0.16, 0.7, 1.7), (-3.15, 5.1, 7.0)), ((0.16, 0.7, 1.7), (3.15, 5.1, 7.0)), ((0.18, 1.5, 0.6), (-1.7, 4.3, 6.9)), ((0.18, 1.5, 0.6), (1.7, 4.3, 6.9)), ((5.6, 0.22, 1.0), (0, 0.75, -7.9)),
                     ((3.8, 0.75, 0.25), (0, 1.5, -7.85)), ((6.5, 0.35, 8.2), (0, 0.75, 0.2)), ((4.6, 0.7, 0.5), (0, 1.1, 7.5)), ((1.5, 0.12, 2.2), (0, 3.38, -4.9))):
        m.box(size, at)
    for x, z in WHEELS:
        with m.place((x, 1.75, z), (0, 0, 90)):
            m.revolve([(0, -0.4), (1.86, -0.4), (1.86, 0.4), (0, 0.4)], 26, False)
    m.part("pipes", "#8A8E98")
    for x in (-1.3, 1.3):
        with m.place((x, 1.15, 7.9), (90, 0, 0)):
            m.revolve([(0.2, -0.4), (0.32, -0.4), (0.32, 0.4), (0.2, 0.4)], 14, False)
    m.part("glow-front", "#FFF3D6")
    for x in (-1, 1):
        m.box((1.25, 0.26, 0.5), (x * 2.05, 2.28, -7.62))
        m.box((0.9, 0.1, 0.4), (x * 2.0, 1.95, -7.85))
    m.part("glow-back", "#FF2A18")
    m.box((5.0, 0.2, 0.2), (0, 3.05, 7.5))
    return m


def wheel() -> Model:
    m = Model(5)
    turn = ((0, 0, 0), (0, 0, 90))
    m.part("tyre", "#0D0E11")
    with m.place(*turn):
        m.revolve([(1.12, -0.62), (1.5, -0.62), (TYRE, -0.46), (TYRE, 0.46), (1.5, 0.62), (1.12, 0.62)], 32, False)
    m.part("back", "#17191F")
    with m.place(*turn):
        m.revolve([(0, -0.4), (1.12, -0.4), (1.12, 0.4), (0, 0.4)], 24, False)
    m.part("rim", "#C9CDD6")
    with m.place(*turn):
        m.revolve([(1.0, -0.64), (1.16, -0.64), (1.16, 0.64), (1.0, 0.64)], 32, False)
        m.revolve([(0, -0.58), (0.28, -0.58), (0.28, 0.58), (0, 0.58)], 12, False)
        for _ in m.around(7, 0.62):
            m.box((0.17, 1.1, 0.76), (0, 0, 0))
    return m


class Vehicles:
    def stand_in_car(self, name="car", where=(0, 0, 0), color="#D8261C", rolls=None, spins=None) -> dict:
        """A sports car TO JUDGE THE EFFECT ON, for the preview and the film; it does not ship, the game puts its own in its place (`name` becomes a place the game fills). Nose toward -Z, about 6 x 16 studs.
        Gives back what `burnout`, `headlights` and `smoke` need to know: {"binding", "wheels", "front", "apart", "exhaust", "tail"}. `rolls` and `spins` = keys [(second, turns)] of the front and the rear wheels."""
        if name not in {b["id"] for b in self.bindings}:
            self.point(name, where, kind="prop")
        self.prop(self.sculpt("stand-in-car", body(color)), color=None, binding=name, material="Metal")
        tyre = self.sculpt("stand-in-wheel", wheel())
        for x, z in WHEELS:
            keys = spins if z > 0 else rolls
            self.prop(tyre, color=None, binding=name, offset=[x, TYRE, z], material="Metal", **({"spin": [[float(t), round(-360 * float(n), 1)] for t, n in keys]} if keys else {}))
        return {"binding": name, **FACTS}
