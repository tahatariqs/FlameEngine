"""Clothes to pick by name, so that nobody has to start with a bare body: `f.fighter("hero", wear="samurai", color="#A3243B", accent="#E2B23A")`.

They are Flame's own wardrobe (flame.outfits), the same for effects and for fights. They dress the people of pictures and films; in a game it is the player's own
avatar. Everything a look can say (`hair=`, `skin=`, `eyes=`, `clothes=` for more of your own) still counts and goes on top.
"""
from __future__ import annotations

from flame.core import FlameError
from flame.outfits import OUTFITS, outfit

SAID = {  # clothes: the words somebody says for them
    "swordsman": "swordsman swordsmen slayer hunter blademaster", "weaver": "weaver witch spider sorceress enchantress puppeteer woman lady", "samurai": "samurai ronin shogun warrior", "ninja": "ninja ninjas assassin shinobi kunoichi thief spy",
    "golem": "golem titan colossus", "gentleman": "gentleman gangster mafia agent detective boss prince vampire", "fighter": "fighter brawler boxer rebel hero", "knight": "knight knights paladin crusader soldier guard", "king": "king queen emperor god ruler tyrant",
    "mage": "mage mages wizard wizards sorcerer warlock magician necromancer", "monk": "monk monks priest karate kungfu master sensei", "demon": "demon demons reaper reapers devil oni monster villain beast", "street": "street hoodie teen kid student school boy girl guy man dude gangsta thug",
    "robot": "robot robots android cyborg mech cyber machine"}
WEAR = {name: (*OUTFITS[name][1:3], words) for name, words in SAID.items()}  # name: (its colour, its second colour, the words)


def dress(name: str, color: str | None = None, accent: str | None = None, hair: str | None = None) -> dict:
    """What `f.fighter(..., wear=name)` puts on: a look with its clothes. color = the main cloth, accent = hems, belts, lights."""
    if name not in OUTFITS:
        raise FlameError(f"There are no clothes called '{name}'.", "unknown-name", fix="There are: " + ", ".join(OUTFITS) + '. Or dress somebody by hand: shirt="#A3243B", pants=..., clothes=[...].')
    z, wears = outfit(name, color, accent, hair)
    look = {"skin": z["head"], "colors": {k: v for k, v in z.items() if k in ("all", "head", "torso", "arms", "hands", "legs", "feet")}, "classic": z["classic"], "hair": None}
    look |= {k: z[k] for k in ("eyes", "eyeGlow", "mood") if k in z}
    look["outfit"] = [name, color or OUTFITS[name][1], accent or OUTFITS[name][2], hair or OUTFITS[name][3]]
    head = next((x for x in wears if x.get("mesh") == "hair"), None)
    if head:
        look["hair"] = (head.get("style", "wild"), head["color"])
    return {**look, "clothes": [x for x in wears if x is not head]}


def actor(look: dict) -> dict:
    """Somebody's look the way `flame.classic` reads it. Whoever is dressed by hand gets a plain shirt and jeans in the colours that were said: shirt=, pants=, skin=, sleeves=, shoes=, hands=."""
    wear = look.get("classic")
    skin = look.get("skin", "#F0C49C")
    if "colors" in look:
        was = look["colors"].get("head", skin)
        col = {k: skin if v == was else v for k, v in look["colors"].items()} | {k: look[k] for k in ("arms", "hands", "legs", "feet") if isinstance(look.get(k), str)}
        wear = {**wear, "flesh": skin, **{to: look[k] for k, to in (("shirt", "c"), ("pants", "p")) if isinstance(look.get(k), str)}}
    else:
        shirt, pants = look.get("shirt", "#3D6FB6"), look.get("pants", "#3A4152")
        col = {"all": shirt, "head": skin, "torso": shirt, "arms": look.get("arms", skin), "hands": look.get("hands", skin), "legs": pants, "feet": look.get("shoes", "#17181D")}
        wear = {"shirt": "tee" if look.get("sleeves", shirt) != skin and look.get("arms", skin) == skin else "jacket", "pants": "jeans", "c": shirt, "a": look.get("accent", "#F1EEE8"), "p": pants, "flesh": skin, **(wear or {})}
    return {"outfit": look.get("outfit"), "colors": col, "classic": wear, **{k: look[k] for k in ("eyes", "eyeGlow") if k in look}}
