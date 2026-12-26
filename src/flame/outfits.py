"""Clothes for the people of a preview: a swordsman, a weaver, a mage, a king, a monk, a demon, a ninja, a fighter. Someone in a costume lifts a
film more than one more effect does. They never ship: in a game it is the player's own avatar."""
from __future__ import annotations

from .core import FlameError
from .people import mix


def _cloth(on, low, high, color, grow=0.05, **k):
    return {"on": on, "low": low, "high": high, "color": color, "grow": grow, **k}


def _mesh(name, color, **k):
    return {"mesh": name, "color": color, **k}


def _sleeves(c, hem, wide=0.26, long=True):
    """Sleeves that open towards the hand, with a hem in the second colour."""
    out = [_cloth("Shoulder", -0.62, 0.585, c, 0.06)]
    if long:
        out += [_cloth("Elbow", -0.40, 0.56, c, 0.08, flare=wide), _cloth("Elbow", -0.46, -0.32, hem, 0.09 + wide * 0.86, flare=wide * 0.14)]
    return out


def _coat(c, hem, bottom=-1.9, open=54, back=0.45, wide=0.26):
    """An open coat: over the chest, sleeves, and a skirt that hangs from the hips and is blown back."""
    return [_cloth("Waist", -0.82, 0.80, c, 0.09, start=26, end=334), *_sleeves(c, hem, wide),
            _mesh("robe", c, joint="Root", top=0.28, bottom=bottom, size=(1.11, 0.62), hem=(1.55, 1.05), open=open, back=back), _mesh("robe", hem, joint="Root", top=bottom + 0.20, bottom=bottom - 0.02, size=(1.55, 1.05), hem=(1.60, 1.09), open=open + 2, back=0.02, offset=(0, 0, back * 0.95))]


def _trousers(c, wide=0.12, tight=None):
    """Wide trousers; with `tight` they are bound below the knee in that colour."""
    out = [_cloth("Hip", -0.60, 0.50, c, 0.05, flare=wide)]
    return out + ([_cloth("Knee", 0.10, 0.60, c, 0.05 + wide, flare=-0.02), *[_cloth("Knee", -0.55 + 0.20 * i, -0.38 + 0.20 * i, tight, 0.045) for i in range(4)]] if tight else [_cloth("Knee", -0.50, 0.60, c, 0.05 + wide, flare=wide)])


def _obi(c, knot=None):
    return [_cloth("Root", -0.16, 0.20, c, 0.10), _cloth("Waist", -0.80, -0.56, c, 0.10)] + ([{"joint": "Root", "size": (0.34, 0.36, 0.20), "offset": (0.34, 0.02, -0.66), "color": knot}, {"joint": "Root", "size": (0.20, 1.0, 0.06), "offset": (0.24, -0.55, -0.70), "color": knot, "rotation": (6, 0, -9)}, {"joint": "Root", "size": (0.20, 0.8, 0.06), "offset": (0.48, -0.46, -0.70), "color": knot, "rotation": (6, 0, 10)}] if knot else [])


def _sheath(c, a):
    """A sword in its sheath, on the left hip."""
    turn, at = (24, 6, 0), (-1.24, 0.02, 0.62)
    return [_mesh("sword", c, joint="Root", offset=at, rotation=turn, material="SmoothPlastic"), {"joint": "Root", "size": (0.34, 0.34, 0.07), "offset": (-1.42, 0.72, -0.86), "rotation": turn, "color": a, "material": "Metal", "shape": "Cylinder"},
            _mesh("rod", mix(c, "#FFFFFF", 0.12), joint="Root", size=(0.15, 0.20, 0.86), offset=(-1.47, 0.92, -1.28), rotation=turn)]


def swordsman(c, a, hair):
    return {"all": c, "head": "#F2CDA6", "hands": "#F2CDA6", "legs": mix(c, "#000000", 0.25), "feet": "#14141A", "mood": "focus", "eyes": mix(a, "#30100A", 0.35)}, [_mesh("hair", hair, style="wild"), *_coat(mix(a, "#FFFFFF", 0.04), "#F4EDE2"), _mesh("lapels", "#F4EDE2"), *_trousers(mix(c, "#000000", 0.25), 0.14, "#E9E2D4"), *_obi("#F4EDE2"), *_sheath("#15131A", "#D9B25A")]


def weaver(c, a, hair):
    d = mix(c, a, 0.22)
    return {"all": c, "head": "#F6E6E4", "hands": "#F6E6E4", "arms": "#F6E6E4", "feet": "#1A1014", "mood": "calm", "eyes": a, "eyeGlow": 1.1}, [_mesh("hair", hair, style="long"), _cloth("Waist", -0.82, 0.80, c, 0.06), *_sleeves(c, a, 0.40), _mesh("lapels", a), _mesh("robe", c, joint="Root", top=0.26, bottom=-2.42, size=(1.10, 0.62), hem=(1.46, 1.32), folds=11, open=26, back=0.10),
            _mesh("robe", a, joint="Root", top=-2.22, bottom=-2.44, size=(1.45, 1.31), hem=(1.49, 1.35), folds=11, open=28, back=0.02, offset=(0, 0, 0.09)), _mesh("robe", mix(d, "#000000", 0.35), joint="Root", top=0.2, bottom=-2.40, size=(1.0, 0.56), hem=(1.24, 1.16), folds=7), _cloth("Waist", -0.80, -0.16, a, 0.12), _cloth("Waist", -0.56, -0.42, mix(a, "#000000", 0.45), 0.15), _mesh("bow", a),
            *[_mesh("rod", "#F2D38A", joint="Neck", size=(0.06, 0.06, 1.5), offset=(x, 0.62, 0.52), rotation=(12, y, 0), material="Metal") for x, y in ((-0.28, 58), (0.28, -58), (0.0, 80))], {"joint": "Neck", "size": (0.22, 0.22, 0.22), "offset": (0.66, 0.60, 0.30), "color": a, "shape": "Ball", "glow": 1.2}]


def mage(c, a, hair):
    d = mix(c, "#000000", 0.35)
    return {"all": d, "head": "#17141F", "hands": mix(c, "#FFFFFF", 0.25), "mood": "angry", "eyes": a, "eyeGlow": 3.0}, [_mesh("hood", c), _mesh("robe", c, joint="Waist", top=0.86, bottom=0.02, size=(0.72, 0.62), hem=(1.72, 1.02), folds=13, open=20), _mesh("robe", a, joint="Waist", top=0.10, bottom=0.0, size=(1.70, 1.01), hem=(1.74, 1.04), folds=13, open=22, glow=0.35),
            *_coat(c, a, -2.40, 70, 0.7, 0.28), _mesh("robe", d, joint="Root", top=0.2, bottom=-2.3, size=(1.04, 0.58), hem=(1.34, 1.20), folds=7), *_obi(mix(a, "#000000", 0.45)), {"joint": "Waist", "size": (0.34, 0.34, 0.16), "offset": (0, 0.62, -0.72), "rotation": (0, 0, 45), "color": a, "glow": 2.0}]


def king(c, a, hair):
    red = mix(c, "#7A1024", 0.55)
    return {"all": c, "head": "#EFC9A2", "hands": "#2A2430", "feet": mix(a, "#000000", 0.35), "mood": "angry", "eyes": mix(a, "#241A10", 0.5)}, [_mesh("hair", hair, style="long"), _mesh("crown", a, material="Metal", glow=0.12), *[{"joint": "Neck", "size": (0.15, 0.15, 0.15), "offset": (x, 0.60, z), "color": "#FF3A4E", "shape": "Ball", "glow": 0.8} for x, z in ((0, -0.76), (-0.54, -0.54), (0.54, -0.54))],
            _mesh("cape", red, length=3.9, wide=(1.15, 1.95), away=1.1), _mesh("collar", "#F1ECE4", puff=0.24, open=50, material="Carpet"), *[_mesh("plate", a, joint=j, side=k, material="Metal") for j, k in (("LeftShoulder", -1), ("RightShoulder", 1))], _cloth("Waist", -0.82, 0.80, c, 0.05), _cloth("Waist", -0.82, 0.30, a, 0.075, start=-9, end=9),
            _cloth("Elbow", -0.50, 0.10, a, 0.07, flare=-0.03, material="Metal"), *_obi(mix(a, "#000000", 0.25)), {"joint": "Root", "size": (0.46, 0.42, 0.16), "offset": (0, 0.04, -0.62), "color": a, "material": "Metal"}, _mesh("robe", c, joint="Root", top=0.2, bottom=-1.25, size=(1.08, 0.60), hem=(1.32, 0.90), folds=8, open=40), _cloth("Knee", -0.55, 0.32, a, 0.06, material="Metal")]


def monk(c, a, hair):
    skin = "#E2B288"
    return {"all": c, "head": skin, "arms": skin, "hands": "#F1EADC", "feet": "#F1EADC", "mood": "focus"}, [_mesh("hair", hair, style="bun"), _cloth("Neck", 0.20, 0.36, a, 0.085), *[{"joint": "Neck", "size": (0.20, s, 0.05), "offset": (x, -0.30 * s, 0.92), "rotation": (24, 0, r), "color": a} for x, s, r in ((-0.16, 1.5, 8), (0.18, 1.2, -10))],
            _cloth("Waist", -0.82, 0.80, c, 0.07, start=16, end=344), _mesh("lapels", mix(c, "#FFFFFF", 0.25)), _cloth("Shoulder", 0.10, 0.60, c, 0.08, flare=0.10), _mesh("sash", a), _mesh("beads", "#5A2C1C"), *[_cloth("Elbow", -0.52 + 0.22 * i, -0.34 + 0.22 * i, "#F1EADC", 0.04) for i in range(4)], *_trousers(mix(c, "#FFFFFF", 0.06), 0.20, "#F1EADC"), *_obi(a, a), _mesh("robe", c, joint="Root", top=0.2, bottom=-0.8, size=(1.10, 0.62), hem=(1.34, 0.86), open=60, folds=6)]


def demon(c, a, hair):
    bone = "#E8DCC8"
    return {"all": mix(c, "#8A7A92", 0.35), "legs": "#17121A", "hands": "#17121A", "feet": "#17121A", "mood": "angry", "eyes": a, "eyeGlow": 3.0}, [_mesh("hair", hair, style="wild"), *[_mesh("horn", bone, side=k, long=1.35, bend=1.0, thick=0.21) for k in (-1, 1)], *[_mesh("horn", mix(bone, a, 0.35), side=k, long=0.55, bend=0.6, thick=0.13, at=(0.22, 0.44, -0.44)) for k in (-1, 1)], _mesh("marks", a, joint="Waist", glow=1.5), _mesh("marks", a, joint="Neck", kind="cheek", glow=1.2),
            *[_mesh("claws", bone, joint=j) for j in ("LeftWrist", "RightWrist")], _cloth("Elbow", -0.53, 0.25, "#17121A", 0.03), *[_mesh("plate", "#1D1620", joint=j, side=k, rims=2, size=(0.70, 0.46, 0.68)) for j, k in (("LeftShoulder", -1), ("RightShoulder", 1))],
            *[_mesh("horn", bone, joint=j, side=k, long=0.8, bend=0.5, thick=0.15, at=(0.30, 0.55, 0.0)) for j, k in (("LeftShoulder", -1), ("RightShoulder", 1))], *_obi("#2A1C20"), _mesh("robe", mix(a, "#0E0A10", 0.72), joint="Root", top=0.2, bottom=-1.9, size=(1.08, 0.60), hem=(1.50, 1.05), open=58, torn=0.9, back=0.35)]


def ninja(c, a, hair):
    d = mix(c, "#000000", 0.3)
    return {"all": c, "head": "#EBC49C", "hands": d, "feet": d, "mood": "focus"}, [_mesh("hair", hair, style="wild"), _cloth("Neck", -0.60, -0.04, d, 0.05), _cloth("Neck", 0.20, 0.38, a, 0.085), _mesh("scarf", a), _cloth("Waist", -0.82, 0.80, c, 0.05), _mesh("sash", d, angle=-38, wide=0.16), _mesh("sash", d, wide=0.16), *[_cloth("Elbow", -0.52 + 0.24 * i, -0.33 + 0.24 * i, "#D9D2C6", 0.04) for i in range(4)], *_trousers(c, 0.14, "#D9D2C6"), *_obi(a, a),
            _mesh("sword", "#15131A", joint="Waist", offset=(0.25, 0.25, 0.68), rotation=(62, 90, 0), material="SmoothPlastic"), _mesh("rod", a, joint="Waist", size=(0.16, 0.20, 0.9), offset=(1.22, 1.24, 0.68), rotation=(-40, 90, 0))]


def fighter(c, a, hair):
    """Street clothes: an open jacket over a shirt."""
    return {"all": c, "head": "#F0C8A0", "hands": "#F0C8A0", "torso": "#ECE8E0", "legs": "#23263A", "feet": "#ECE8E0", "mood": "focus"}, [_mesh("hair", hair, style="wild"), _cloth("Waist", -0.84, 0.80, c, 0.09, start=34, end=326), *_sleeves(c, a, 0.06), _mesh("collar", c, high=0.40, out=0.18), _cloth("Waist", -0.86, -0.68, a, 0.105, start=34, end=326), _cloth("Root", -0.10, 0.16, "#15151C", 0.05), {"joint": "Root", "size": (0.34, 0.24, 0.10), "offset": (0, 0.03, -0.56), "color": "#D8DCE4", "material": "Metal"}, *_trousers("#23263A", 0.05), _cloth("Ankle", -0.15, -0.04, a, 0.03)]


OUTFITS = {"swordsman": (swordsman, "#1C2030", "#FF7A2A", "#1E1A22"), "weaver": (weaver, "#3A0A18", "#FF2A44", "#ECE6F2"), "mage": (mage, "#2A2150", "#A27CFF", "#15131C"), "king": (king, "#2A2030", "#FFC24A", "#D9B45A"),
           "monk": (monk, "#C46A2A", "#F2C14A", "#1E1A22"), "demon": (demon, "#5A3A52", "#FF3A2A", "#16121C"), "ninja": (ninja, "#262B3C", "#E0364A", "#1E1A22"), "fighter": (fighter, "#C22F3A", "#F2C14A", "#3A2418")}


def outfit(name: str, color: str | None = None, accent: str | None = None, hair: str | None = None) -> tuple[dict, list]:
    """(colours and face, parts) of a costume, for `look_of(outfit=...)` and `victim(outfit=...)`."""
    if name not in OUTFITS:
        raise FlameError(f"There is no outfit called '{name}'.", "unknown-outfit", fix="There is: " + ", ".join(OUTFITS))
    f, c, a, h = OUTFITS[name]
    return f(color or c, accent or a, hair or h)


__all__ = ["OUTFITS", "outfit"]
