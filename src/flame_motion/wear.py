"""Clothes to pick by name, so that nobody has to start with a bare body: `f.fighter("hero", wear="samurai", color="#A3243B", accent="#E2B23A")`.

Each is made of shells of cloth that lie on the parts of the body and of a few blocks. They dress the people of pictures and films; in a game it is the
player's own avatar. Everything a look can say (`hair=`, `skin=`, `eyes=`, `clothes=` for more of your own) still counts and goes on top.
"""
from __future__ import annotations

from flame.core import FlameError


def shade(color: str, k: float) -> str:
    return "#" + "".join(f"{max(0, min(255, round(int(color[i:i + 2], 16) * k))):02X}" for i in (1, 3, 5))


def tint(color: str, k: float, to: str = "#FFFFFF") -> str:
    return "#" + "".join(f"{round(int(color[i:i + 2], 16) * (1 - k) + int(to[i:i + 2], 16) * k):02X}" for i in (1, 3, 5))


def _on(part, low, high, color, grow=0.03, start=0.0, end=360.0, flare=0.0, **k) -> dict:
    return {"on": part, "low": low, "high": high, "start": start, "end": end, "grow": grow, "flare": flare, "color": color, **k}


def _block(joint, size, offset, color, rotation=(0, 0, 0), **k) -> dict:
    return {"joint": joint, "size": size, "offset": offset, "rotation": rotation, "color": color, **k}


def _pair(joint, size, offset, color, rotation=(0, 0, 0), **k) -> list[dict]:
    """The same block on the left and the right."""
    (x, y, z), (p, w, r) = offset, rotation
    if joint in ("Neck", "Waist", "Root"):
        return [_block(joint, size, (s * x, y, z), color, (p, s * w, s * r), **k) for s in (-1, 1)]
    return [_block(("Left", "Right")[s > 0] + joint, size, (s * x, y, z), color, (p, s * w, s * r), **k) for s in (-1, 1)]


def swordsman(c, a):
    """A light coat with coloured hems over a dark suit, open in front."""
    return {"shirt": c, "sleeves": c, "arms": c, "pants": "#33363F", "shoes": "#1B1C22", "hair": ("spikes", "#2B2226")}, [
        _on("Waist", -0.8, 0.7, shade(a, 0.62), 0.02, -12, 12), _on("Waist", 0.6, 0.8, a, 0.05), _on("Root", -0.02, 0.2, shade(a, 0.52), 0.04), _on("Root", -0.9, 0.0, c, 0.05, 60, 300, 0.16),
        _on("Root", -1.0, -0.88, a, 0.22, 60, 300), _on("Elbow", -0.5, -0.32, a, 0.05), _on("Knee", -0.56, 0.2, c, 0.03)]


def weaver(c, a):
    """A long robe with wide sleeves, gold hems and small horns: for somebody who pulls threads, or a witch."""
    return {"skin": "#E2D6E8", "shirt": c, "sleeves": c, "arms": c, "pants": shade(c, 0.62), "hands": "#8E1F33", "shoes": shade(c, 0.4), "eyes": "#6E1022", "hair": ("strips", "#1A1420")}, [
        _on("Waist", -0.8, 0.78, "#E6DDEB", 0.02, -9, 9), _on("Root", -0.05, 0.2, a, 0.05), _on("Elbow", -0.62, 0.3, c, 0.04, flare=0.22), _on("Elbow", -0.7, -0.6, a, 0.27),
        _on("Root", -1.15, 0.0, c, 0.05, 28, 332, 0.26), _on("Root", -1.24, -1.13, a, 0.31, 28, 332), *_pair("Neck", (0.16, 0.62, 0.16), (0.34, 0.72, -0.5), a, (-24, 0, -16))]


def samurai(c, a):
    """A crossed robe, wide pleated trousers, plates on shoulders and shins, the hair tied up."""
    dark = shade(c, 0.45)
    plates = [q for i in range(3) for q in _pair("Shoulder", (0.22, 0.34, 1.12), (0.60 + 0.03 * i, 0.34 - 0.30 * i, 0), shade(c, 0.8) if i % 2 else dark, (0, 0, 10), made="steel")]
    return {"shirt": c, "sleeves": c, "arms": tint(c, 0.12), "pants": dark, "shins": dark, "shoes": "#E8E0CE", "hair": ("bun", "#17141A")}, [
        _on("Waist", -0.2, 0.80, "#F1EADB", 0.025, -16, 10), _on("Waist", -0.2, 0.80, a, 0.04, 10, 17), _on("Waist", -0.2, 0.80, a, 0.04, -23, -16), _on("Waist", -0.8, -0.25, a, 0.05), _on("Root", -0.05, 0.2, shade(a, 0.7), 0.06),
        _on("Root", -0.95, 0.0, dark, 0.05, 20, 340, 0.20), _on("Knee", -0.3, 0.5, dark, 0.05, flare=0.12), _on("Knee", -0.62, -0.28, shade(a, 0.9), 0.05), _on("Elbow", -0.45, 0.05, dark, 0.05, made="steel"), *plates,
        _block("Root", (0.5, 0.42, 0.2), (0.0, 0.08, -0.62), a), *_pair("Root", (0.2, 0.9, 0.06), (0.14, -0.42, -0.62), a, (0, 0, 8))]


def ninja(c, a):
    """All dark, the lower half of the face covered, a headband whose ends hang behind, wrapped arms and shins."""
    wrap = tint(c, 0.28)
    return {"shirt": c, "sleeves": c, "arms": c, "hands": c, "pants": shade(c, 0.8), "shoes": shade(c, 0.6), "hair": ("spikes", "#15161C")}, [
        _on("Neck", -0.60, -0.10, c, 0.045), _on("Neck", 0.22, 0.40, a, 0.12), _block("Neck", (0.42, 0.17, 0.05), (0, 0.31, -0.74), "#C9CEDA", made="steel"), _block("Neck", (0.16, 1.05, 0.06), (0.16, -0.02, 0.80), a, (16, 0, 12)), _block("Neck", (0.16, 0.85, 0.06), (-0.06, 0.02, 0.82), a, (22, 0, -10)),
        *[_on("Elbow", -0.5 + 0.22 * i, -0.38 + 0.22 * i, wrap, 0.035) for i in range(3)], *[_on("Knee", -0.6 + 0.24 * i, -0.46 + 0.24 * i, wrap, 0.035) for i in range(3)], _on("Root", -0.02, 0.18, a, 0.045), _on("Waist", 0.55, 0.80, shade(c, 0.7), 0.05),
        _block("Waist", (0.20, 1.95, 0.06), (0.0, 0.0, -0.545), wrap, (0, 0, 40)), _on("Root", -0.62, 0.0, shade(c, 0.9), 0.05, 24, 336, 0.06)]


def coat(c, a):
    """A short open jacket over a white shirt, light trousers: somebody who never hurries."""
    return {"shirt": c, "sleeves": c, "arms": c, "pants": "#A9B0C0", "shoes": "#14161D", "hair": ("swept", "#ECE7DA")}, [
        _on("Waist", -0.8, 0.62, "#ECECF0", 0.02, -13, 13), _on("Waist", 0.6, 0.8, a, 0.05), _on("Root", -0.02, 0.2, "#5A3D29", 0.03), _on("Elbow", -0.46, -0.28, a, 0.03)]


def brawler(c, a):
    """A bright shirt with golden edges, bare forearms, a headband: quick and always angry."""
    return {"shirt": c, "pants": "#2A2230", "hands": "#2A2230", "shoes": a, "hair": ("strips", "#6B4326")}, [
        _on("Waist", -0.8, 0.78, a, 0.02, -9, 9), _on("Root", -0.02, 0.2, a, 0.03), _on("Shoulder", -0.5, -0.34, a, 0.03), _on("Neck", 0.24, 0.36, a, 0.135), _on("Knee", -0.5, -0.2, a, 0.03)]


def knight(c, a):
    """Plates of steel over a coloured tunic, a helmet that leaves the face free."""
    steel, dark = "#AEB6C6", "#717A8E"
    return {"shirt": c, "sleeves": dark, "arms": steel, "pants": shade(c, 0.5), "shins": steel, "hands": dark, "shoes": dark, "hair": ("short", "#3A2A20")}, [
        _on("Waist", -0.35, 0.78, steel, 0.06, made="steel"), _on("Waist", -0.8, -0.35, a, 0.05), _on("Root", -0.05, 0.2, shade(a, 0.7), 0.06), _on("Root", -1.05, 0.0, c, 0.06, -34, 34, 0.10), _on("Root", -1.05, 0.0, c, 0.06, 146, 214, 0.10),
        *_pair("Shoulder", (1.18, 0.62, 1.22), (0.08, 0.30, 0), steel, (0, 0, -8), made="steel"), *_pair("Shoulder", (1.22, 0.10, 1.26), (0.10, 0.02, 0), a, (0, 0, -8), made="steel"), _on("Elbow", -0.5, 0.34, steel, 0.05, made="steel"), _on("Knee", -0.6, 0.52, steel, 0.05, made="steel"),
        _on("Neck", 0.18, 0.62, steel, 0.16, made="steel"), _on("Neck", -0.45, 0.20, steel, 0.15, 58, 302, made="steel"), _block("Neck", (0.12, 0.5, 1.5), (0, 0.86, 0.06), a)]


def mage(c, a):
    """A hooded robe down to the shins, a high collar, glowing clasps."""
    dark = shade(c, 0.7)
    return {"shirt": c, "sleeves": c, "arms": c, "pants": dark, "hands": tint(a, 0.55), "shoes": shade(c, 0.4), "hair": ("strips", "#DCD6EC")}, [
        _on("Waist", -0.8, 0.8, dark, 0.03, -14, 14), _on("Waist", 0.44, 0.86, shade(c, 0.85), 0.16, 36, 324, -0.06), _on("Root", -1.3, 0.0, c, 0.05, 22, 338, 0.30), _on("Root", -1.40, -1.26, a, 0.36, 22, 338), _on("Root", -0.04, 0.2, a, 0.06),
        _on("Elbow", -0.62, 0.3, c, 0.04, flare=0.18), _on("Elbow", -0.70, -0.58, a, 0.23), _on("Neck", -0.55, 0.70, c, 0.20, 52, 308), _block("Waist", (0.34, 0.34, 0.10), (0, 0.46, -0.60), a, (0, 0, 45), glow=1.6)]


def monk(c, a):
    """A robe over one shoulder, a sash, bare arms with wraps."""
    return {"shirt": c, "sleeves": "#E0B892", "pants": shade(c, 0.75), "hair": None, "shoes": "#6A4A2E"}, [
        _on("Shoulder", -0.5, 0.5, c, 0.04), _block("Waist", (0.44, 2.2, 0.08), (0.06, 0.0, -0.56), a, (0, 0, 38)), _on("Waist", -0.8, -0.42, a, 0.05), _on("Root", -0.95, 0.0, c, 0.05, 18, 342, 0.18), _on("Root", -0.05, 0.2, shade(a, 0.7), 0.06), _on("Elbow", -0.5, 0.0, "#EDE6DA", 0.035), _on("Knee", -0.6, 0.0, "#EDE6DA", 0.035),
        *[_block("Waist", (0.24, 0.24, 0.24), (0.52 * x, 0.55 - 0.22 * (1 - abs(x)) - 0.22, -0.62), shade(a, 0.55)) for x in (-1.0, -0.6, -0.2, 0.2, 0.6, 1.0)]]


def demon(c, a):
    """Horns, long pale hair, marks that glow, torn cloth at the hips."""
    return {"skin": tint(c, 0.35, "#D8C4D0"), "shirt": "#1D141C", "sleeves": tint(c, 0.35, "#D8C4D0"), "pants": "#1D141C", "hands": "#2A0E18", "shoes": "#120C12", "eyes": a, "hair": ("strips", "#E6E0EA")}, [
        *_pair("Neck", (0.22, 0.60, 0.22), (0.40, 0.80, -0.36), "#1A1016", (-14, 0, -24)), *_pair("Neck", (0.16, 0.46, 0.16), (0.58, 1.20, -0.42), a, (-24, 0, 6), glow=0.5),
        *_pair("Neck", (0.05, 0.34, 0.03), (0.40, -0.12, -0.625), a, (0, 0, 14), glow=0.8), *_pair("Shoulder", (0.96, 0.34, 1.12), (0.12, 0.44, 0), "#120C12", (0, 0, -14)), _on("Elbow", -0.5, -0.36, a, 0.03, glow=0.5), _on("Elbow", -0.2, -0.1, a, 0.03, glow=0.5),
        _on("Root", -0.04, 0.2, a, 0.05), *_pair("Root", (0.62, 1.3, 0.10), (0.52, -0.62, 0.60), "#120C12", (-10, 0, 7)), _block("Root", (0.7, 1.2, 0.08), (0, -0.6, -0.60), shade(c, 0.6), (6, 0, 0))]


def street(c, a):
    """A hoodie, wide trousers, bright trainers: a fight between classes, on a roof, in an alley."""
    return {"shirt": c, "sleeves": c, "arms": c, "pants": "#23262E", "shoes": "#F2F2F2", "hair": ("short", "#2A1D17")}, [
        _on("Neck", -0.66, -0.16, shade(c, 0.86), 0.16, 62, 298), _on("Waist", -0.8, -0.62, shade(c, 0.78), 0.05), _on("Elbow", -0.52, -0.38, shade(c, 0.78), 0.05), _block("Waist", (1.1, 0.5, 0.06), (0, -0.36, -0.55), shade(c, 0.86)), _on("Waist", 0.05, 0.24, a, 0.02),
        *_pair("Waist", (0.05, 0.5, 0.05), (0.16, 0.42, -0.56), "#F2F2F2"), _on("Knee", -0.6, 0.5, "#23262E", 0.06), _on("Ankle", -0.16, 0.0, a, 0.03)]


def robot(c, a):
    """Metal plates, a visor that glows, lights at chest and joints."""
    steel = "#8B94A6"
    return {"skin": "#2A2E38", "shirt": c, "sleeves": steel, "arms": c, "pants": "#3A404E", "shins": c, "hands": "#2A2E38", "shoes": steel, "hair": None, "eyes": a}, [
        _on("Neck", -0.6, 0.62, c, 0.05, 40, 320, made="steel"), _on("Neck", 0.30, 0.62, c, 0.06, made="steel"), _block("Neck", (1.06, 0.24, 0.08), (0, 0.08, -0.63), a, glow=2.2), _on("Waist", -0.1, 0.78, c, 0.06, made="steel"), _block("Waist", (0.5, 0.5, 0.12), (0, 0.32, -0.60), a, (0, 0, 45), glow=2.0),
        *_pair("Shoulder", (1.16, 0.6, 1.18), (0.06, 0.32, 0), c, made="steel"), _on("Elbow", 0.18, 0.28, a, 0.05, glow=1.2), _on("Knee", 0.30, 0.42, a, 0.05, glow=1.2), _on("Elbow", -0.5, 0.12, c, 0.06, made="steel"), _on("Knee", -0.6, 0.24, c, 0.06, made="steel"), _on("Root", -0.05, 0.2, steel, 0.05, made="steel")]


WEAR = {  # name: (how it is made, its colour, its second colour, the words somebody says for it)
    "swordsman": (swordsman, "#EDE7DB", "#E2702A", "swordsman swordsmen slayer hunter blademaster"), "weaver": (weaver, "#7A4BB0", "#C9A13F", "weaver witch spider sorceress enchantress puppeteer woman lady queen"),
    "samurai": (samurai, "#A3243B", "#E2B23A", "samurai ronin shogun warrior"), "ninja": (ninja, "#262A36", "#C8323E", "ninja ninjas assassin shinobi kunoichi thief spy"),
    "coat": (coat, "#2F3850", "#E07A2E", "gangster mafia agent detective boss gentleman prince vampire"), "brawler": (brawler, "#A3243B", "#D9A441", "brawler fighter boxer rebel hero"),
    "knight": (knight, "#2C4E8C", "#D9B24A", "knight knights paladin crusader king soldier guard"), "mage": (mage, "#33306E", "#7FD6FF", "mage mages wizard wizards sorcerer warlock magician"),
    "monk": (monk, "#C4702A", "#8E2A1E", "monk monks priest karate kungfu master sensei"), "demon": (demon, "#7A2A3C", "#FF4A3A", "demon demons devil oni monster villain curse beast"),
    "street": (street, "#3C6E57", "#E8C24A", "street hoodie teen kid student school boy girl guy man dude gangsta thug"), "robot": (robot, "#D8DCE4", "#4AD8FF", "robot robots android cyborg mech cyber machine"),
}


def dress(name: str, color: str | None = None, accent: str | None = None) -> dict:
    """What `f.fighter(..., wear=name)` puts on: a look with its clothes. color = the main cloth, accent = hems, belts, lights."""
    if name not in WEAR:
        raise FlameError(f"There are no clothes called '{name}'.", "unknown-name", fix="There are: " + ", ".join(WEAR) + '. Or dress somebody by hand: shirt="#A3243B", pants=..., clothes=[...].')
    make, c, a, _ = WEAR[name]
    look, clothes = make(color or c, accent or a)
    return {**look, "clothes": clothes}
