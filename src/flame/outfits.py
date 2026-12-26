"""Clothes for the people of a preview, out of simple parts: a swordsman, a weaver, a mage, a king, a monk, a demon. Someone in a costume lifts a
film more than one more effect does. They never ship: in a game it is the player's own avatar."""
from __future__ import annotations

import math

from .core import FlameError
from .kit import mix


def _p(joint, size, offset, color, rotation=(0, 0, 0), **k):
    return {"joint": joint, "size": size, "offset": offset, "color": color, **({"rotation": rotation} if any(rotation) else {}), **k}


def _eyes(c, glow=2.4, high=0.05, slant=0):
    return [_p("Neck", (0.24, 0.13, 0.05), (x, high, -0.605), c, (0, 0, slant * (1 if x > 0 else -1)), glow=glow) for x in (-0.26, 0.26)]


def _spiky(c, tip=None):
    out = [_p("Neck", (1.34, 0.42, 1.34), (0, 0.50, 0.03), c), _p("Neck", (1.30, 0.86, 0.34), (0, 0.22, 0.56), c), _p("Neck", (0.20, 0.66, 0.9), (-0.62, 0.28, 0.14), c), _p("Neck", (0.20, 0.66, 0.9), (0.62, 0.28, 0.14), c)]
    for i, (x, y, z, tilt, roll, s) in enumerate(((-0.42, 0.86, 0.10, 28, 28, 0.62), (0.05, 0.98, 0.0, 18, -6, 0.72), (0.46, 0.84, 0.12, 28, -30, 0.60), (-0.34, 0.66, 0.62, 74, 22, 0.66), (0.30, 0.70, 0.64, 70, -18, 0.70), (0.0, 0.36, 0.78, 96, 4, 0.62), (-0.40, 0.44, -0.60, -46, 24, 0.40), (0.02, 0.50, -0.66, -40, -8, 0.46), (0.42, 0.44, -0.60, -46, -26, 0.38))):
        out.append(_p("Neck", (0.44, s, 0.42), (x, y, z), tip if tip and i % 3 == 1 else c, (tilt, 0, roll), shape="Wedge"))
    return out


def _long(c, tip=None, down=2.6):
    return [_p("Neck", (1.36, 0.40, 1.36), (0, 0.50, 0.03), c), _p("Neck", (1.36, 1.2, 0.30), (0, 0.05, 0.60), c), _p("Neck", (0.24, 1.9, 0.62), (-0.66, -0.42, 0.10), c, (0, 0, -4)), _p("Neck", (0.24, 1.9, 0.62), (0.66, -0.42, 0.10), c, (0, 0, 4)),
            _p("Neck", (1.30, down, 0.24), (0, -0.4 - down / 2, 0.78), c, (6, 0, 0)), _p("Neck", (1.10, 0.5, 0.22), (0, -0.5 - down, 0.92), tip or c, (8, 0, 0)), _p("Neck", (0.56, 0.36, 0.14), (-0.30, 0.36, -0.60), c, (0, 0, 12)), _p("Neck", (0.56, 0.36, 0.14), (0.32, 0.36, -0.60), c, (0, 0, -12))]


def _coat(c, hem, long=1.7):
    """An open coat: a collar, sleeves, and flaps that hang from the hips."""
    return [_p("Waist", (2.16, 1.50, 0.20), (0, 0.06, 0.50), c), _p("Waist", (0.62, 1.52, 0.18), (-0.76, 0.04, -0.50), c), _p("Waist", (0.62, 1.52, 0.18), (0.76, 0.04, -0.50), c), _p("Waist", (1.3, 0.30, 1.16), (0, 0.80, 0.04), hem),
            *[_p(j, (1.16, 0.96, 1.16), (0, -0.06, 0), c) for j in ("LeftShoulder", "RightShoulder")], *[_p(j, (1.24, 0.66, 1.24), (0, 0.10, 0), c) for j in ("LeftElbow", "RightElbow")], *[_p(j, (1.28, 0.16, 1.28), (0, -0.28, 0), hem) for j in ("LeftElbow", "RightElbow")],
            _p("Root", (2.2, long, 0.16), (0, -long / 2 + 0.1, 0.66), c, (-10, 0, 0)), _p("Root", (2.22, 0.18, 0.18), (0, -long + 0.12, 0.96), hem, (-10, 0, 0)),
            *[_p("Root", (0.18, long, 0.92), (x, -long / 2 + 0.1, 0.12), c, (0, 0, 7 if x > 0 else -7)) for x in (-1.12, 1.12)], *[_p("Root", (0.20, 0.18, 0.94), (x * 1.09, -long + 0.12, 0.12), hem, (0, 0, 7 if x > 0 else -7)) for x in (-1.12, 1.12)]]


def _belt(c, knot=None):
    return [_p("Root", (2.12, 0.42, 1.12), (0, 0.10, 0), c)] + ([_p("Root", (0.5, 0.5, 0.2), (0.3, 0.08, -0.60), knot), _p("Root", (0.26, 1.1, 0.10), (0.16, -0.5, -0.62), knot, (0, 0, -8)), _p("Root", (0.26, 0.9, 0.10), (0.46, -0.42, -0.62), knot, (0, 0, 9))] if knot else [])


def swordsman(c, a, hair):
    return {"all": c, "head": "#E8C9A8", "hands": "#E8C9A8", "legs": mix(c, "#000000", 0.35)}, [*_spiky(hair, a), *_coat(mix(c, "#FFFFFF", 0.12), a), *_belt("#EDE6DA"), *_eyes(a, 1.6, slant=8),
            _p("Root", (0.16, 0.22, 3.6), (-1.18, 0.1, 0.7), "#15121A", (16, 0, 0)), _p("Root", (0.24, 0.30, 0.16), (-1.18, 0.62, -1.06), a, (16, 0, 0), glow=0.4)]


def weaver(c, a, hair):
    skirt = [_p("Root", (0.86, 2.3, 0.16), (math.sin(q) * 0.98, -1.12, -math.cos(q) * 0.62), c if i % 2 else mix(c, a, 0.18), (12 * math.cos(q), -math.degrees(q), 0)) for i, q in enumerate(2 * math.pi * (i + 0.5) / 8 for i in range(8))]
    return {"all": c, "head": "#EFE3E6", "hands": "#EFE3E6"}, [*_long(hair, a), *skirt, *_belt(a, mix(a, "#000000", 0.35)), *_eyes(a, 2.6, slant=10), *[_p(j, (1.4, 1.1, 1.3), (0, -0.1, 0), mix(c, a, 0.10)) for j in ("LeftElbow", "RightElbow")], *[_p(j, (1.44, 0.16, 1.34), (0, -0.62, 0), a) for j in ("LeftElbow", "RightElbow")],
            _p("Waist", (1.3, 0.34, 1.2), (0, 0.78, 0.04), mix(c, "#FFFFFF", 0.2)), *[_p("Neck", (0.07, 0.07, 1.2), (x, 0.72, 0.5), a, (24, x * 60, 0), glow=0.8) for x in (-0.36, 0.36)]]


def mage(c, a, hair):
    d = mix(c, "#000000", 0.25)
    return {"all": c, "head": "#15131C", "hands": a}, [_p("Neck", (1.52, 1.0, 1.42), (0, 0.32, 0.16), c), _p("Neck", (1.52, 1.2, 0.36), (0, -0.05, 0.72), c), _p("Neck", (0.24, 1.36, 1.3), (-0.72, -0.12, 0.06), c), _p("Neck", (0.24, 1.36, 1.3), (0.72, -0.12, 0.06), c), _p("Neck", (0.8, 0.9, 0.7), (0, 0.72, 0.62), c, (58, 0, 0), shape="Wedge"),
            *_eyes(a, 3.2), _p("Waist", (3.0, 0.62, 1.7), (0, 0.72, 0.05), d), _p("Waist", (3.06, 0.10, 1.76), (0, 0.42, 0.05), a, glow=0.5), *_coat(c, a, 2.4)[7:], *_belt(d, a), _p("Waist", (0.34, 0.34, 0.16), (0, 0.42, -0.84), a, (0, 0, 45), glow=2.0)]


def king(c, a, hair):
    return {"all": c, "head": "#E8C9A8", "hands": mix(c, "#000000", 0.2)}, [*_long(hair, None, 0.8), _p("Neck", (1.42, 0.26, 1.42), (0, 0.62, 0), a, material="Metal", glow=0.3), *[_p("Neck", (0.22, 0.52, 0.14), (0.68 * math.sin(q), 0.94, 0.68 * math.cos(q)), a, (0, math.degrees(q), 0), material="Metal", glow=0.3) for q in (0, 1.047, 2.094, 3.1416, 4.189, 5.236)], *_eyes("#FFFFFF", 1.4),
            *[_p("Waist", (1.1, 0.5, 1.4), (x, 0.80, 0), a, (0, 0, -14 if x > 0 else 14), material="Metal") for x in (-1.36, 1.36)], _p("Waist", (2.3, 3.6, 0.16), (0, -1.0, 0.86), mix(a, "#30060C", 0.72), (-9, 0, 0)), _p("Waist", (2.5, 0.4, 0.5), (0, 0.86, 0.52), "#EDE6DA"), *_belt(a), _p("Waist", (0.5, 0.5, 0.14), (0, 0.24, -0.54), a, (0, 0, 45), glow=0.6)]


def monk(c, a, hair):
    return {"all": c, "head": "#E0B892", "arms": "#E0B892", "hands": "#EDE6DA", "torso": c}, [_p("Neck", (1.26, 0.22, 1.26), (0, 0.24, 0), a), _p("Neck", (0.24, 1.7, 0.08), (-0.18, -0.52, 0.82), a, (16, 0, 6)), _p("Neck", (0.24, 1.4, 0.08), (0.18, -0.40, 0.86), a, (22, 0, -8)), _p("Neck", (0.5, 0.5, 0.5), (0, 0.82, 0.14), hair, shape="Ball"), _p("Neck", (1.26, 0.36, 1.26), (0, 0.50, 0.02), hair), *_eyes("#1A1418", 0),
            *_belt(a, a), _p("Waist", (0.5, 2.4, 1.12), (0.1, 0.0, 0), a, (0, 0, 38)), *[_p(j, (1.1, 0.5, 1.1), (0, -0.2, 0), "#EDE6DA") for j in ("LeftElbow", "RightElbow")]]


def demon(c, a, hair):
    horns = [_p("Neck", (0.30, 0.9 - 0.26 * i, 0.30), (x * (0.46 + 0.20 * i), 0.84 + 0.56 * i, -0.08 - 0.10 * i), mix("#1A1016", a, 0.25 * i), (-10 - 16 * i, 0, (-26 if x > 0 else 26) * (1 - 0.9 * i)), **({"glow": 0.9} if i else {})) for x in (-1, 1) for i in (0, 1)]
    return {"all": c, "hands": a, "head": mix(c, "#FFFFFF", 0.10)}, [*horns, *_eyes(a, 3.4, slant=16), _p("Neck", (0.7, 0.10, 0.05), (0, -0.30, -0.61), a, glow=2.2), *[_p("Waist", (0.9, 0.44, 1.3), (x, 0.84, 0), "#120C12", (0, 0, -20 if x > 0 else 20)) for x in (-1.3, 1.3)], *[_p("Waist", (0.26, 0.9, 0.26), (x, 1.3, 0.1), "#120C12", (0, 0, -34 if x > 0 else 34)) for x in (-1.5, 1.5)],
            _p("Waist", (1.5, 0.12, 0.08), (0, 0.2, -0.52), a, (0, 0, 24), glow=1.6), _p("Waist", (1.2, 0.12, 0.08), (0.1, -0.2, -0.52), a, (0, 0, -18), glow=1.6), *_belt("#120C12"), *[_p("Root", (0.7, 1.5, 0.14), (x, -0.74, 0.62), "#120C12", (-12, 0, 6 * x)) for x in (-0.7, 0, 0.7)]]


OUTFITS = {"swordsman": (swordsman, "#1C2030", "#FF7A2A", "#1A1418"), "weaver": (weaver, "#3A0A18", "#FF2A44", "#E9E4F2"), "mage": (mage, "#1C1638", "#A27CFF", "#15131C"), "king": (king, "#2A2030", "#FFC24A", "#C9A24A"),
           "monk": (monk, "#C46A2A", "#F2C14A", "#1A1418"), "demon": (demon, "#2A1620", "#FF3A2A", "#15131C")}


def outfit(name: str, color: str | None = None, accent: str | None = None, hair: str | None = None) -> tuple[dict, list]:
    """(colours, parts) of a costume, for `look_of(outfit=...)` and `victim(outfit=...)`."""
    if name not in OUTFITS:
        raise FlameError(f"There is no outfit called '{name}'.", "unknown-outfit", fix="There is: " + ", ".join(OUTFITS))
    f, c, a, h = OUTFITS[name]
    return f(color or c, accent or a, hair or h)


__all__ = ["OUTFITS", "outfit"]
