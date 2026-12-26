"""Clothes to pick by name, so that nobody has to start with a bare body: `f.fighter("hero", wear="samurai", color="#A3243B", accent="#E2B23A")`.

They are Flame's own wardrobe (flame.outfits), the same for effects and for fights. They dress the people of pictures and films; in a game it is the player's own
avatar. Everything a look can say (`hair=`, `skin=`, `eyes=`, `clothes=` for more of your own) still counts and goes on top.
"""
from __future__ import annotations

from flame.core import FlameError
from flame.outfits import OUTFITS, outfit

SAID = {  # clothes: the words somebody says for them
    "swordsman": "swordsman swordsmen slayer hunter blademaster", "weaver": "weaver witch spider sorceress enchantress puppeteer woman lady", "samurai": "samurai ronin shogun warrior", "ninja": "ninja ninjas assassin shinobi kunoichi thief spy",
    "gentleman": "gentleman gangster mafia agent detective boss prince vampire", "fighter": "fighter brawler boxer rebel hero", "knight": "knight knights paladin crusader soldier guard", "king": "king queen emperor god ruler tyrant",
    "mage": "mage mages wizard wizards sorcerer warlock magician necromancer", "monk": "monk monks priest karate kungfu master sensei", "demon": "demon demons devil oni monster villain beast", "street": "street hoodie teen kid student school boy girl guy man dude gangsta thug",
    "robot": "robot robots android cyborg mech cyber machine"}
WEAR = {name: (*OUTFITS[name][1:3], words) for name, words in SAID.items()}  # name: (its colour, its second colour, the words)


def dress(name: str, color: str | None = None, accent: str | None = None, hair: str | None = None) -> dict:
    """What `f.fighter(..., wear=name)` puts on: a look with its clothes. color = the main cloth, accent = hems, belts, lights."""
    if name not in OUTFITS:
        raise FlameError(f"There are no clothes called '{name}'.", "unknown-name", fix="There are: " + ", ".join(OUTFITS) + '. Or dress somebody by hand: shirt="#A3243B", pants=..., clothes=[...].')
    z, wears = outfit(name, color, accent, hair)
    every = z["all"]
    look = {"skin": z.get("head", "#F0C49C"), "shirt": z.get("torso", every), "sleeves": z.get("arms", every), "arms": z.get("arms", every), "hands": z.get("hands", every), "pants": z.get("legs", every), "shoes": z.get("feet", every), "hair": None}
    look |= {k: z[k] for k in ("eyes", "eyeGlow", "mood") if k in z}
    look["outfit"] = [name, color or OUTFITS[name][1], accent or OUTFITS[name][2], hair or OUTFITS[name][3]]
    head = next((x for x in wears if x.get("mesh") == "hair"), None)
    if head:
        look["hair"] = (head.get("style", "wild"), head["color"])
    # sleeves as wide as in a portrait would hide half of a fight
    return {**look, "clothes": [{**x, "flare": round(x["flare"] * 0.45, 3)} if x.get("on") == "Elbow" and x.get("flare", 0) > 0.1 else {**x, "grow": 0.09 + (x["grow"] - 0.09) * 0.45} if x.get("on") == "Elbow" and x.get("grow", 0) > 0.2 else x for x in wears if x is not head]}
