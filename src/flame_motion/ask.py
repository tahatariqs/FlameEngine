"""Reads one sentence about a fight, however short or badly spelled, and says who fights, with what, in what clothes, where and how long.

`heard("hey make me a cool fight with guy with a fire sword fighting a blood web woman")` gives a fire swordsman and a weaver of blood in a forest. What the
sentence leaves out is filled in with something that goes together, never with nothing."""
from __future__ import annotations

import re
import zlib

from .wear import WEAR

FIGHTS = r"(?:fi?gh?t|figth|fihgt|fightin|vs|versus|against|battle|battel|duel|brawl|clash|spar|sparring|showdown|swordfight|choreograph|1v1|beats?(?: up)?|beating|attack(?:s|ing)?|kill(?:s|ing)?|defeat(?:s|ing)?|destroy(?:s|ing)?|slay(?:s|ing)?|hunt(?:s|ing)?|take(?:s)? on|face(?:s)? off)"
WEAPON = {  # the words for a weapon: the weapon
    "katana": "katana", "sword": "sword", "blade": "sword", "sabre": "sword", "saber": "sword", "dagger": "dagger", "knife": "knife", "knives": "knife", "greatsword": "greatsword", "claymore": "greatsword", "hammer": "hammer", "mace": "hammer",
    "axe": "axe", "ax": "axe", "spear": "spear", "lance": "spear", "halberd": "spear", "trident": "spear", "rod": "rod", "pipe": "rod", "bat": "rod", "club": "rod", "staff": "rod", "stick": "rod", "pole": "rod", "wand": "staff"}
BARE = r"\b(?:bare|unarmed|fists?|fist ?fight|punch\w*|kick\w*|box\w*|karate|kung ?fu|martial|mma|brawl\w*|hand to hand|hand-to-hand|no weapons?|without weapons?)\b"
PLACE = {"train": "train subway metro railway railroad wagon carriage tram", "corridor": "corridor corridoor coridor hallway hall mansion castle palace hotel house school building museum library lab indoor indoors inside room",
         "dojo": "dojo temple shrine gym training arena ring japan japanese china chinese", "rooftop": "rooftop rooftops roof roofs city town street streets tokyo cyberpunk neon skyscraper skyline alley urban",
         "forest": "forest forrest woods wood jungle tree trees bamboo nature mountain outside outdoors swamp garden"}
COLOR = {"red": "#A3243B", "crimson": "#8E1F33", "blue": "#2C4E9C", "green": "#2F7A4E", "purple": "#6A3FA8", "violet": "#6A3FA8", "yellow": "#D9A92E", "orange": "#D9702A", "white": "#E9E6E0", "black": "#22242C", "grey": "#6E7480", "gray": "#6E7480",
         "pink": "#D8638E", "gold": "#D9A92E", "golden": "#D9A92E", "silver": "#AEB6C6", "brown": "#7A5236", "cyan": "#2FA6B8", "teal": "#2F8A86"}
NUMBER = {"two": 2, "2": 2, "both": 2, "twin": 2, "pair": 2}
NOT_POWERS = "night dark darkness black death ghost sun moon star stars gold golden god love rose spring rain river sea ocean snow cold winter crystal air light storm hell heaven demon demonic curse cursed spider vampire crimson insect snake evil flower cherry cosmic angel"  # only a power when something follows that has one
HAS_POWER = r"(?:s|al)?[ -]+(?:power|magic|sword|blade|katana|spear|axe|hammer|dagger|knife|fist|punch|web|thread|string|breath|element|attack|energy|user|bender|mage|wizard|witch|sorcer|samurai|ninja|knight|warrior|guy|girl|man|woman|boy|god|king|queen|monster|dragon)"
STYLES = r"\b(?:demon[ -]?slayer|kimetsu\w*|jujutsu(?: kaisen)?|jjk|naruto|one piece|bleach|dragon ?ball(?: z)?|dbz|solo leveling|attack on titan|aot|my hero(?: academia)?|mha|chainsaw man|one punch man|john wick|matrix|spider-?man|batman|star wars)\b"  # somebody else's: only "like an anime" is taken from it
LOUD = r"\b(?:anime|epic|crazy|insane|legendary|powers?|powered|magic\w*|super\w*|abilit\w+|ultimate|godly|mythic\w*|supernatural|vfx|effects?)\b"
WEAVES = r"\b(?:web|webs|thread|threads|string|strings|silk|weav\w*|puppet\w*|wires?|marionette)\b"


def _powers(text: str) -> list[str]:
    try:
        from flame.elements import ELEMENTS
    except ImportError:  # Flame Motion alone: the words are heard, nobody draws them
        return []
    out = []
    for name, e in ELEMENTS.items():
        for m in re.finditer(rf"\b(?:{e['words']})\b", text):
            if m.group(0) in NOT_POWERS.split() and not re.match(HAS_POWER, text[m.end():]):
                continue
            out.append((m.start(), name))
    return list(dict.fromkeys(n for _, n in sorted(out)))


def _people(text: str) -> list[tuple[int, str, bool]]:
    """(where, clothes, more than one) for everybody the text names."""
    out = []
    for name, (_, _, words) in WEAR.items():
        for w in words.split():
            for m in re.finditer(rf"\b{w}(s|es)?\b", text):
                out.append((m.start(), name, bool(m.group(1)) or w in ("samurai", "ninjas", "knights", "monks", "robots", "mages", "wizards", "demons", "swordsmen") and bool(re.search(r"\b(?:two|2|both|twin|pair of)\b[\w ]{0,20}$", text[:m.start()]))))
    out.sort()
    return [q for i, q in enumerate(out) if not i or q[0] != out[i - 1][0]]


def is_fight(text: str) -> bool:
    """Whether a sentence asks for a fight between people and not for one move."""
    t = _clean(text)
    if re.search(rf"\b(?:vs|versus|against|battle|battel|duel\w*|brawl|sparring|showdown|swordfight\w*|choreograph\w*|1v1)\b", t):
        return True
    if len(_people(t)) > 1 and re.search(rf"\b{FIGHTS}\b", t):
        return True
    return bool(re.search(r"\b(?:fi?gh?t|figth|fihgt|clash|spar)\w*", t)) and not re.search(r"\b(?:stance|idle|pose|walk cycle|single|one punch|one kick|fight(?:ing)? (?:stance|idle|pose|move|animation for))\b", t)


def _clean(text: str) -> str:
    t = " " + re.sub(r"[_/,.;:!?()\"]+", " ", text.lower().replace("’", "'")) + " "
    return re.sub(r"\s+", " ", re.sub(r"\bboss (?=fight|battle)", " ", re.sub(STYLES, " anime ", t)))


def _one(text: str, usual: str) -> dict:
    people, powers = _people(text), _powers(text)
    weapon = next((WEAPON[w.rstrip("s") if w.rstrip("s") in WEAPON else w] for w in re.findall(r"[a-z]+", text) if w in WEAPON or w.rstrip("s") in WEAPON), None)
    color = next((COLOR[w] for w in re.findall(r"[a-z]+", text) if w in COLOR), None)
    weaves = bool(re.search(WEAVES, text))
    wear = "weaver" if weaves else next((n for _, n, _ in people if n not in ("street", "fighter", "weaver")), None) or next((n for _, n, _ in people if n == "weaver" and not weapon), None) or (people[0][1] if people and people[0][1] != "weaver" and not (weapon or powers) else None)
    if not wear:
        wear = {"katana": "swordsman", "sword": "swordsman", "greatsword": "knight", "hammer": "knight", "axe": "knight", "spear": "samurai", "rod": "street", "dagger": "ninja", "knife": "ninja", "staff": "mage"}.get(weapon) or ("swordsman" if powers else usual)
    return {"wear": wear, "weapon": None if weaves else weapon, "element": powers[0] if powers else None, "color": color, "weaves": weaves, "named": bool(people or weapon or powers or weaves)}


def _halves(t: str) -> tuple[str, str]:
    """The sentence cut between the two who fight."""
    people = _people(t)
    if re.search(r"\b(?:guys|people|men|boys|girls|dudes|samurai|ninjas|knights|warriors|swordsmen|fighters|characters|players)\b[\w ]{0,12} with \w+", t) and len(people) < 2:
        return t, ""
    strong = [m for m in re.finditer(rf"\b{FIGHTS}\w*(?: (?:with|against|a|an|the|scene|between))*\b", t)]
    said = lambda q: bool(_people(q) or _powers(q) or re.search(WEAVES, q) or any(w.rstrip("s") in WEAPON for w in re.findall(r"[a-z]+", q)))
    kind = bool(re.search(r"\b(?:two|2|both|twin|pair of)\b", t)) or any(more for *_, more in people)
    for m in strong:
        if kind and not _people(t[m.end():]) and _people(t[:m.start()]):  # "two samurai fighting with fire and lightning": what follows belongs to both
            return t, ""
        if said(t[:m.start()]) and said(t[m.end():]):
            return t[:m.start()], t[m.end():]
    for m in re.finditer(r"\b(?:and|n|&|with|who|while)\b", t):  # "a ninja and a samurai fighting"
        a, b = t[:m.start()], t[m.end():]
        if any(p[0] < m.start() for p in people) and any(p[0] > m.end() for p in people) and (m.group(0) != "with" or not re.match(r"\W*(?:a |an |his |her )?\w* ?(?:sword|katana|blade|spear|power)", b)):
            return a, b
    return t, ""


def heard(text: str) -> dict:
    """{"a": ..., "b": ..., "place", "seconds", "armed", "seed"}: a wins. Each of the two has wear, weapon, element, color."""
    t = _clean(text)
    seed = zlib.crc32(t.encode()) % 97 + 1
    left, right = _halves(t)
    bare = bool(re.search(BARE, t))
    twice = any(more for *_, more in _people(t)) or bool(re.search(r"\b(?:two|2|both|twin|pair of|dual?ing)\b", t))
    pair = [("fighter", "gentleman"), ("street", "gentleman"), ("ninja", "samurai"), ("fighter", "ninja")][seed % 4]
    a = _one(left, pair[0])
    if right:
        b = _one(right, pair[1])
    elif (twice or re.search(r"\bwith (?:swords|katanas|blades|spears|axes|knives|daggers|hammers|staffs|weapons|powers|magic)\b", t)) and a["named"]:
        b = {**a, "color": None}
        both = _powers(left)
        if len(both) > 1:
            b["element"] = both[1]
    else:
        b = {"wear": {"swordsman": "demon", "samurai": "ninja", "ninja": "samurai", "knight": "demon", "mage": "knight", "demon": "knight", "king": "swordsman", "robot": "ninja", "weaver": "swordsman", "monk": "ninja"}.get(a["wear"], pair[1] if pair[1] != a["wear"] else "gentleman"),
             "weapon": None, "element": None, "color": None, "weaves": False, "named": False}
    if a["weaves"] and not b["weaves"]:  # whoever pulls the threads is the one to be reached
        a, b = b, a
    if _can_draw() and not bare and not a["weaves"] and not b["weaves"]:
        if not a["element"] and not b["element"] and (re.search(LOUD, t) or "mage" in (a["wear"], b["wear"])):  # they want to see something
            x = b if b["wear"] == "mage" and a["wear"] != "mage" else a
            x["element"] = {"demon": "shadow", "king": "shadow", "knight": "light", "robot": "lightning", "monk": "wind", "samurai": "blossom"}.get(x["wear"]) or ("fire", "lightning", "shadow", "ice")[seed % 4]
        if bool(a["element"]) != bool(b["element"]):  # somebody with powers needs somebody to match
            other = {"fire": "ice", "ice": "fire", "water": "lightning", "lightning": "shadow", "shadow": "light", "light": "shadow", "blood": "fire", "wind": "fire", "poison": "wind", "blossom": "shadow"}
            x, y = (a, b) if a["element"] else (b, a)
            y["element"] = other.get(x["element"])
    for x in (a, b):  # a swordsman without a sword would be none
        if (a["element"] or b["element"]) and not bare and not x["weapon"] and x["wear"] in ("swordsman", "samurai", "knight"):
            x["weapon"] = {"knight": "greatsword"}.get(x["wear"], "katana")
    powers = bool(a["element"] or b["element"] or a["weaves"] or b["weaves"])
    if b["weaves"]:
        a["weapon"] = a["weapon"] or (None if bare else "katana")
        a["element"] = a["element"] or ("fire" if _can_draw() else None)
        b["element"] = b["element"] or ("blood" if _can_draw() else None)
    fits = {"swordsman": "katana", "samurai": "katana", "ninja": "dagger", "knight": "greatsword", "mage": "staff", "demon": "axe", "robot": "spear", "weaver": "dagger", "king": "greatsword", "monk": "rod", "gentleman": "katana", "fighter": "spear", "street": "rod"}
    armed = bool(a["weapon"] or b["weapon"])
    if armed and not bare:  # one with a weapon against bare hands is no fight
        for x in (a, b):
            if not x["weapon"] and not x["weaves"]:
                x["weapon"] = fits[x["wear"]] if x["wear"] in fits else "katana"
    draws = None if bare or powers or armed else (fits[a["wear"]] if fits[a["wear"]] not in ("dagger", "staff") else "katana", "spear" if fits[a["wear"]] != "spear" else "katana")
    if a["wear"] == b["wear"] and not (a["color"] and b["color"] and a["color"] != b["color"]):  # two of a kind are told apart by their colours
        a["color"], b["color"] = a["color"] or WEAR[a["wear"]][0], "#2C4E8C" if a["color"] != "#2C4E8C" else "#A3243B"
    words = set(re.findall(r"[a-z]+", t))
    place = next((p for p, w in PLACE.items() if words & set(w.split())), None)
    if not place:
        kinds = {a["wear"], b["wear"]}
        place = "forest" if b["weaves"] else "dojo" if kinds <= {"samurai", "monk", "ninja", "swordsman"} and not powers else "rooftop" if kinds & {"robot", "street"} or powers else ("corridor", "train", "rooftop", "dojo")[seed % 4]
    m = re.search(r"\b(\d+)\s*-?\s*(?:s|sec|secs|second|seconds)\b", t)
    seconds = float(m.group(1)) if m else 60.0 if re.search(r"\b(?:a|one|1)\s*-?\s*min(?:ute)?\b", t) else 20.0 if words & {"short", "quick", "small", "tiny"} else 44.0 if words & {"long", "epic"} else 34.0
    return {"a": a, "b": b, "place": place, "seconds": max(8.0, min(90.0, seconds)), "powers": powers, "draws": draws, "seed": seed}


def _can_draw() -> bool:
    import importlib.util
    return importlib.util.find_spec("flame.elements") is not None


def draft(mid: str, title: str | None, ask: str | None) -> str:
    """The script of a whole fight for a sentence: two dressed people, a place, and every piece of the fight in one line that can be opened up."""
    q = heard(f"{ask or ''} {'' if ask else mid.replace('-', ' ')}")
    args = "".join(f", {k}={v!r}" for k, v in (("title", title), ("about", ask)) if v)

    def who(name, x):
        w = {k: x[k] for k in ("weapon", "element", "color") if x[k]}
        return f'{name} = f.fighter("{name}", wear="{x["wear"]}"' + "".join(f', {k}="{v}"' for k, v in w.items()) + ")"
    names = [("hero", q["a"]), ("rival", q["b"])]
    more = f', weapons={q["draws"]!r}' if q["draws"] else ", weapons=None" if not (q["a"]["weapon"] or q["b"]["weapon"] or q["powers"]) else ""
    return f'''"""{title or mid.replace("-", " ").capitalize()}. Run `flame motion make {mid} --fx` after every change."""
from flame_motion import Fight

f = Fight({mid!r}{args}, on=24)

# who fights: `flame motion blocks wear` lists the clothes, color= and accent= change them; element= is what their blows are made of
{who(*names[0])}
{who(*names[1])}

# where: forest, train, corridor, dojo or rooftop
f.place("{q["place"]}")

# the whole fight, hero wins. `flame motion beats` lists the pieces it is made of; call them one by one instead of this line to tell a story of your own
f.whole_fight(hero, rival, seconds={q["seconds"]:g}{more}, seed={q["seed"]})

f.save()
'''
