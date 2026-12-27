"""Clothes for the people of a preview, the way a Roblox avatar wears them: a classic shirt and trousers painted round the body (`flame.classic`), a flat face, and
accessories: hair, crowns, horns, capes, hoods, sheaths. Someone in a costume lifts a film more than one more effect does. They never ship: in a game it is the player's own avatar."""
from __future__ import annotations

import math
import re

from .core import FlameError
from .people import mix


def _mesh(name, color, **k):
    return {"mesh": name, "color": color, **k}


def _sheath(c, a):
    """A sword in its sheath, across the small of the back with its mouth at the left hip: behind the arms, so that a hanging arm never ends up in it."""
    turn, at = (20, 74, 0), (0.15, 0.05, 0.92)
    return [_mesh("sword", c, joint="Root", offset=at, rotation=turn, material="SmoothPlastic"), {"joint": "Root", "size": (0.34, 0.34, 0.07), "offset": (-1.34, 0.61, 0.49), "rotation": turn, "color": a, "material": "Metal", "shape": "Cylinder", "tag": "hilt"},
            _mesh("rod", mix(c, "#FFFFFF", 0.12), tag="hilt", joint="Root", size=(0.15, 0.20, 0.86), offset=(-1.75, 0.77, 0.38), rotation=turn)]


REACH = {"katana": 4.8, "greatsword": 6.0, "dagger": 1.75, "spear": 4.85, "scythe": 3.6, "staff": 3.8}  # from the fist to the tip


def weapon(name: str, color: str | None = None, hand: str = "Right", tilt: float = 0.0) -> list:
    """Something real in somebody's hand: steel with an edge, a guard and a wrapped grip. `color` = guard and wrapping, `tilt` = degrees its tip sinks out of the straight line."""
    at = lambda z, y=-0.45, x=0.0: {"joint": hand + "Wrist", "offset": (x, y, z), "keep": True}
    c = color or "#C8963C"
    grip = lambda z, long, w=0.20: [_mesh("rod", "#17131A", size=(w, w * 1.25, long), **at(z)), *[_mesh("rod", mix(c, "#000000", 0.35), size=(w * 1.25, w * 1.5, 0.05), **at(z - long / 2 + long * (i + 0.5) / max(3, round(long / 0.17)))) for i in range(max(3, round(long / 0.17)))]]
    steel = lambda size, z, **k: _mesh("blade", k.pop("tint", "#C9D6EE"), size=size, material="Metal", glow=-0.30, **k, **at(z))
    edge = lambda size, z, y, **k: _mesh("blade", "#F4F8FF", size=size, glow=1.1, **k, **at(z, y))  # the light that runs along it
    made = {
        "katana": lambda: [steel((0.10, 0.34, 4.5), -2.55, curve=0.34, point=0.10, single=True), edge((0.045, 0.05, 4.2), -2.46, -0.31, curve=0.31), _mesh("rod", c, size=(0.62, 0.70, 0.09), material="Metal", **at(-0.26)), *grip(0.32, 1.15), _mesh("rod", c, size=(0.26, 0.32, 0.12), material="Metal", **at(0.94))],
        "greatsword": lambda: [steel((0.20, 0.86, 5.6), -3.2, point=0.12), edge((0.045, 0.05, 4.9), -2.9, -0.035), edge((0.045, 0.05, 4.9), -2.9, -0.865), _mesh("blade", mix(c, "#FFFFFF", 0.2), size=(0.24, 0.16, 4.4), material="Metal", glow=0.5, point=0.1, **at(-2.7)), {"size": (0.34, 1.9, 0.26), "color": c, "material": "Metal", **at(-0.36)}, *grip(0.42, 1.4, 0.24), {"size": (0.4, 0.4, 0.4), "shape": "Ball", "color": c, "material": "Metal", **at(1.22)}],
        "dagger": lambda: [steel((0.08, 0.32, 1.5), -1.02, point=0.4), {"size": (0.22, 0.66, 0.12), "color": c, "material": "Metal", **at(-0.26)}, *grip(0.12, 0.66, 0.17)],
        "spear": lambda: [_mesh("rod", "#3A2A24", size=(0.17, 0.17, 7.0), **at(0.0)), steel((0.12, 0.52, 1.5), -4.1, point=0.5), *[_mesh("rod", c, size=(0.26, 0.26, 0.10), material="Metal", **at(z)) for z in (-3.36, -3.16, 3.45)]],
        "scythe": lambda: [_mesh("rod", "#221C26", size=(0.18, 0.18, 6.6), **at(0.0)), _mesh("sickle", "#C9D6EE", material="Metal", glow=-0.30, **at(-3.2)), _mesh("sickle", "#F4F8FF", long=3.2, wide=0.07, thick=0.04, glow=1.1, **{**at(-2.84), "offset": (0, -0.45, -2.84)}), _mesh("rod", c, size=(0.34, 0.34, 0.4), material="Metal", **at(-3.2))],
        "staff": lambda: [_mesh("rod", "#4A3426", size=(0.19, 0.19, 6.4), **at(0.0)), {"size": (0.62, 0.62, 0.62), "shape": "Ball", "color": c, "glow": 2.4, **at(-3.5)}, *[_mesh("rod", mix(c, "#000000", 0.3), size=(0.30, 0.30, 0.12), material="Metal", **at(z)) for z in (-3.1, -2.9, 3.1)]]}
    if name not in made:
        raise FlameError(f"There is no weapon called '{name}'.", "unknown-weapon", fix="There is: " + ", ".join(made))
    out, a = made[name](), math.radians(tilt)
    for x in out if tilt else ():
        (px, py, pz), y = x["offset"], 0.45
        x["offset"] = (px, round((py + y) * math.cos(a) + pz * math.sin(a) - y, 4), round(pz * math.cos(a) - (py + y) * math.sin(a), 4))
        x["rotation"] = (-tilt, 0, 0)
    return out


def _look(c, skin, shirt, pants, face="plain", mood="focus", **k) -> dict:
    """Colours of the body, and what is painted on it."""
    own = {q: k.pop(q) for q in ("p", "wrap") if q in k}
    return {"all": c, "head": skin, "arms": skin, "hands": skin, "mood": mood, **k, "classic": {"shirt": shirt, "pants": pants, "kind": face, "flesh": skin, **own}}


def swordsman(c, a, hair):
    return _look(c, "#F2CDA6", "coat", "bound", "scar"), [_mesh("hair", hair, style="wild"), *_sheath("#15131A", "#D9B25A")]


def weaver(c, a, hair):
    return _look(c, "#F6E6E4", "kimono", "skirt", "lady", "calm"), [_mesh("hair", hair, style="long"), _mesh("bow", a),
            *[_mesh("rod", "#F2D38A", joint="Neck", size=(0.06, 0.06, 1.5), offset=(x, 0.62, 0.52), rotation=(12, y, 0), material="Metal") for x, y in ((-0.28, 58), (0.28, -58), (0.0, 80))], {"joint": "Neck", "size": (0.22, 0.22, 0.22), "offset": (0.66, 0.60, 0.30), "color": a, "shape": "Ball", "glow": 1.2}]


def mage(c, a, hair):
    return _look(c, "#E8C4A0", "robe", "hem", "plain", "angry"), [_mesh("hood", c), _mesh("cape", mix(c, "#000000", 0.2), length=3.7, wide=(1.10, 1.70), away=0.8), {"joint": "Waist", "size": (0.34, 0.34, 0.16), "offset": (0, 0.62, -0.60), "rotation": (0, 0, 45), "color": a, "glow": 2.0}]


def king(c, a, hair):
    return _look(c, "#EFC9A2", "royal", "greaves", "beard", "angry"), [_mesh("hair", hair, style="long"), _mesh("crown", a, material="Metal", glow=0.12), *[{"joint": "Neck", "size": (0.15, 0.15, 0.15), "offset": (x, 0.60, z), "color": "#FF3A4E", "shape": "Ball", "glow": 0.8} for x, z in ((0, -0.76), (-0.54, -0.54), (0.54, -0.54))],
            _mesh("cape", mix(c, "#7A1024", 0.55), length=3.9, wide=(1.15, 1.95), away=1.1), _mesh("collar", "#F1ECE4", puff=0.24, open=50, material="Carpet"), *[_mesh("plate", a, joint=j, side=k, material="Metal") for j, k in (("LeftShoulder", -1), ("RightShoulder", 1))]]


def monk(c, a, hair):
    return _look(c, "#E2B288", "gi", "bound"), [_mesh("hair", hair, style="bun"), _mesh("beads", "#5A2C1C"), *[{"joint": "Neck", "size": (0.20, s, 0.05), "offset": (x, -0.30 * s, 0.92), "rotation": (24, 0, r), "color": a} for x, s, r in ((-0.16, 1.5, 8), (0.18, 1.2, -10))], {"on": "Neck", "low": 0.20, "high": 0.36, "color": a, "grow": 0.085}]


def demon(c, a, hair):
    bone = "#E8DCC8"
    return _look(c, mix(c, "#8A7A92", 0.35), "bare", "torn", "fangs", "angry", eyes=a, eyeGlow=3.0), [_mesh("hair", hair, style="wild"), *[_mesh("horn", bone, side=k, long=1.35, bend=1.0, thick=0.21) for k in (-1, 1)],
            *[_mesh("claws", bone, joint=j) for j in ("LeftWrist", "RightWrist")], *[_mesh("plate", "#1D1620", joint=j, side=k, rims=2, size=(0.70, 0.46, 0.68)) for j, k in (("LeftShoulder", -1), ("RightShoulder", 1))], *[_mesh("horn", bone, joint=j, side=k, long=0.8, bend=0.5, thick=0.15, at=(0.30, 0.55, 0.0)) for j, k in (("LeftShoulder", -1), ("RightShoulder", 1))]]


def ninja(c, a, hair):
    d = mix(c, "#000000", 0.3)
    return _look(c, "#EBC49C", "shozoku", "bound", wrap="#D9D2C6"), [_mesh("hair", hair, style="wild"), {"on": "Neck", "low": -0.60, "high": -0.04, "color": d, "grow": 0.05}, {"on": "Neck", "low": 0.20, "high": 0.38, "color": a, "grow": 0.085}, _mesh("scarf", a),
            _mesh("sword", "#15131A", joint="Waist", offset=(0.25, 0.25, 0.68), rotation=(62, 90, 0), material="SmoothPlastic"), _mesh("rod", a, joint="Waist", size=(0.16, 0.20, 0.9), offset=(1.22, 1.24, 0.68), rotation=(-40, 90, 0))]


def fighter(c, a, hair):
    """Street clothes: a racing jacket over a shirt, jeans."""
    return _look(c, "#F0C8A0", "jacket", "jeans", p="#2C3E66"), [_mesh("hair", hair, style="wild")]


def samurai(c, a, hair):
    """Laced plates on the shoulders and hips over a crossed robe, wide trousers, the hair in a tail."""
    steel = mix(c, "#15161C", 0.35)
    lames = [q for i in range(3) for j, k in (("LeftShoulder", -1), ("RightShoulder", 1)) for q in (
        {"joint": j, "size": (0.13, 0.36, 1.16), "offset": (k * (0.62 + 0.07 * i), 0.42 - 0.30 * i, 0), "rotation": (0, 0, 13 * k), "color": steel, "material": "Metal"}, {"joint": j, "size": (0.15, 0.07, 1.18), "offset": (k * (0.655 + 0.07 * i), 0.27 - 0.30 * i, 0), "rotation": (0, 0, 13 * k), "color": a})]
    hips = [{"joint": "Root", "size": (0.62, 0.62, 0.09), "offset": (x, -0.34, z), "rotation": (r, 0, 0), "color": steel, "material": "Metal"} for x in (-0.52, 0.52) for z, r in ((-0.62, 12), (0.62, -12))]
    return _look(c, "#EFC6A0", "laced", "hakama", p=mix(c, "#000000", 0.45)), [_mesh("hair", hair, style="tail"), {"on": "Neck", "low": 0.22, "high": 0.36, "color": a, "grow": 0.09}, *lames, *hips, *_sheath("#15131A", "#D9B25A")]


def knight(c, a, hair):
    """Plate over a coloured tunic, a cape, a helmet whose visor is up."""
    s = "#B9C1D0"
    m = lambda low, high, color, grow, **k: {"on": "Neck", "low": low, "high": high, "color": color, "grow": grow, "material": "Metal", **k}
    return _look(c, "#EFC6A0", "plate", "greaves"), [m(0.24, 0.66, s, 0.15), m(-0.52, 0.28, s, 0.13, start=60, end=300), m(0.22, 0.32, a, 0.17), *[{"joint": "Neck", "size": (0.16, 0.44 - 0.05 * abs(i - 1), 0.42), "offset": (0, 0.84 - 0.07 * i * i * 0.6, -0.30 + 0.36 * i), "rotation": (-10 - 14 * i, 0, 0), "color": c} for i in range(4)],
            _mesh("collar", s, high=0.30, out=0.14, open=80, material="Metal"), *[_mesh("plate", s, joint=j, side=k, size=(0.78, 0.60, 0.76), material="Metal") for j, k in (("LeftShoulder", -1), ("RightShoulder", 1))], _mesh("cape", c, length=3.5, wide=(1.05, 1.65), away=0.8)]


def street(c, a, hair):
    """A hoodie, loose trousers, bright trainers."""
    return _look(c, "#EFC4A0", "hoodie", "cargo", p="#2B2F3A"), [_mesh("hair", hair, style="wild")]


def gentleman(c, a, hair):
    """A long dark coat, a waistcoat and a tie: somebody who never hurries."""
    return _look(c, "#F0C8A4", "suit", "dress", mood="calm", p="#343A48"), [_mesh("hair", hair, style="swept")]


def robot(c, a, hair):
    """Plates over a dark frame, a visor and a core that glow."""
    d, s = "#262A34", "#8B94A6"
    m = lambda low, high, grow, **k: {"on": "Neck", "low": low, "high": high, "color": c, "grow": grow, "material": "Metal", **k}
    return _look(d, d, "frame", "struts", mood="calm", eyes=a, eyeGlow=3.0), [m(-0.60, 0.62, 0.07, start=52, end=308), m(0.26, 0.64, 0.09), {"joint": "Neck", "size": (1.08, 0.26, 0.10), "offset": (0, 0.06, -0.64), "color": a, "glow": 2.4}, m(-0.60, -0.26, 0.08),
            *[_mesh("horn", s, side=k, long=0.7, bend=0.1, thick=0.10, at=(0.56, 0.24, 0.10), material="Metal") for k in (-1, 1)], {"joint": "Waist", "size": (0.42, 0.42, 0.12), "offset": (0, 0.30, -0.50), "color": a, "shape": "Ball", "glow": 2.2}, *[_mesh("plate", c, joint=j, side=k, size=(0.80, 0.62, 0.78), material="Metal") for j, k in (("LeftShoulder", -1), ("RightShoulder", 1))]]


def golem(c, a, hair):
    """A body of stone: boulders for shoulders, a heavy brow, and fire that shows in its cracks."""
    from .people import mix
    lit, deep = mix(c, "#FFFFFF", 0.16), mix(c, "#000000", 0.28)
    rock = lambda j, size, at, tone=lit, turn=(0, 0, 0): {"joint": j, "size": size, "offset": at, "rotation": turn, "color": tone, "material": "Slate"}
    crack = lambda j, size, at, turn=0: {"joint": j, "size": size, "offset": at, "rotation": (0, 0, turn), "color": a, "glow": 2.6}
    return {"all": c, **{k: c for k in ("head", "torso", "arms", "legs")}, "hands": deep, "feet": deep, "mood": "angry", "eyes": a, "eyeGlow": 3.4}, [
        rock("Neck", (1.30, 0.26, 0.44), (0, 0.46, -0.46), deep, (-10, 0, 0)), *[crack("Neck", (0.30, 0.13, 0.12), (0.27 * k, 0.16, -0.60), -14 * k) for k in (-1, 1)], rock("Neck", (0.86, 0.30, 0.34), (0, -0.44, -0.50), lit), rock("Neck", (0.70, 0.40, 0.80), (0.16, 0.72, 0.06), lit, (0, 24, 8)), rock("Waist", (1.30, 0.60, 0.40), (-0.16, 0.62, -0.46), lit, (0, 0, 6)), rock("Waist", (0.80, 0.46, 0.36), (0.44, 0.02, -0.46), deep, (0, 0, -9)), rock("Waist", (1.7, 1.2, 0.5), (0, 0.4, 0.62), deep, (6, 0, 4)),
        *[rock(f"{s}Shoulder", (1.34, 0.80, 1.34), (k * 0.10, 0.34, 0), lit, (0, 16 * k, -10 * k)) for s, k in (("Left", -1), ("Right", 1))], *[rock(f"{s}Shoulder", (0.70, 0.62, 0.80), (k * 0.34, 0.74, 0.10), deep, (12, 30 * k, 14 * k)) for s, k in (("Left", -1), ("Right", 1))],
        *[rock(f"{s}Elbow", (1.22, 0.62, 1.22), (0, -0.40, 0), lit, (0, 10 * k, 5 * k)) for s, k in (("Left", -1), ("Right", 1))], *[rock(f"{s}Knee", (1.18, 0.44, 1.18), (0, -0.10, 0), lit, (0, 8 * k, 0)) for s, k in (("Left", -1), ("Right", 1))],
        crack("Waist", (0.12, 0.62, 0.10), (0.10, 0.20, -0.50), 18), crack("Waist", (0.10, 0.50, 0.10), (-0.10, -0.22, -0.50), -26), crack("Waist", (0.10, 0.44, 0.10), (0.36, -0.44, -0.50), 34), crack("Waist", (0.34, 0.34, 0.12), (0.02, 0.0, -0.51), 45),
        *[crack(f"{s}Elbow", (0.10, 0.52, 0.10), (0.12 * k, 0.12, -0.50), 20 * k) for s, k in (("Left", -1), ("Right", 1))], *[crack(f"{s}Hip", (0.10, 0.56, 0.10), (0.10 * k, -0.30, -0.50), -16 * k) for s, k in (("Left", -1), ("Right", 1))]]


OUTFITS = {"golem": (golem, "#7E8590", "#FF8A2A", "#000000"), "swordsman": (swordsman, "#1C2030", "#FF7A2A", "#1E1A22"), "weaver": (weaver, "#3A0A18", "#FF2A44", "#ECE6F2"), "mage": (mage, "#2A2150", "#A27CFF", "#15131C"), "king": (king, "#2A2030", "#FFC24A", "#D9B45A"),
           "monk": (monk, "#C46A2A", "#F2C14A", "#1E1A22"), "demon": (demon, "#5A3A52", "#FF3A2A", "#16121C"), "ninja": (ninja, "#262B3C", "#E0364A", "#1E1A22"), "fighter": (fighter, "#C22F3A", "#F2C14A", "#3A2418"),
           "samurai": (samurai, "#A3243B", "#E2B23A", "#17141A"), "knight": (knight, "#2C4E8C", "#D9B24A", "#3A2A20"), "street": (street, "#3C6E57", "#E8C24A", "#2A1D17"), "gentleman": (gentleman, "#2F3850", "#E07A2E", "#ECE7DA"), "robot": (robot, "#D8DCE4", "#4AD8FF", "#2A2E38")}


PEOPLE = {"golem": "golem|titan|colossus|stone giant|rock monster", "weaver": "woman|women|girl|lady|witch|queen|princess|spider|weaver|widow|kunoichi", "samurai": "samurai|ronin|shogun", "ninja": "ninja|assassin|shinobi|thief", "knight": "knight|paladin|crusader|soldier|guard", "king": "king|emperor|god|ruler|tyrant",
          "mage": "mage|wizard|sorcerer|warlock|magician|necromancer", "monk": "monk|priest|sensei|karate|martial artist", "demon": "demon|devil|oni|monster|villain|beast|vampire", "robot": "robot|android|cyborg|mech", "gentleman": "gentleman|gangster|mafia|detective|boss",
          "street": "kid|teen|student|hoodie", "fighter": "fighter|brawler|boxer", "swordsman": "swords ?m[ae]n|slayer|hunter|guy with an? [a-z ]{0,14}(?:sword|katana|blade)|man with an? [a-z ]{0,14}(?:sword|katana|blade)|dude with an? [a-z ]{0,14}(?:sword|katana|blade)"}


def called(text: str) -> list[str]:
    """The outfits of the people a sentence speaks of, in its order. The name of a series is a way of drawing, nobody in it."""
    low = re.sub(r"\b(?:demon ?slayer|kimetsu\w*|jujutsu\w*|one ?piece|solo ?levell?ing|black ?clover)\b", " ", text.lower())
    found = sorted((m.start(), k) for k, w in PEOPLE.items() for m in re.finditer(rf"\b(?:{w})s?\b", low))
    out = []
    for _, k in found:
        if k not in out:
            out.append(k)
    return out


def outfit(name: str, color: str | None = None, accent: str | None = None, hair: str | None = None) -> tuple[dict, list]:
    """(colours, face and classic clothes, accessories) of a costume, for `look_of(outfit=...)` and `victim(outfit=...)`."""
    if name not in OUTFITS:
        raise FlameError(f"There is no outfit called '{name}'.", "unknown-outfit", fix="There is: " + ", ".join(OUTFITS))
    f, c, a, h = OUTFITS[name]
    return f(color or c, accent or a, hair or h)


__all__ = ["OUTFITS", "called", "outfit", "weapon"]
