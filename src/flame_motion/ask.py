"""Reads one sentence about a fight, however short or badly spelled, and says who fights, with what, in what clothes, where and how long.

`heard("hey make me a cool fight with guy with a fire sword fighting a blood web woman")` gives a fire swordsman and a weaver of blood in a forest. What the
sentence leaves out is filled in with something that goes together, never with nothing."""
from __future__ import annotations

import re
import zlib

from flame.core import spoken

from .wear import WEAR

FIGHTS = r"(?:fi?gh?t|figth|fihgt|fightin|vs|versus|against|battle|battel|duel|brawl|clash|spar|sparring|showdown|swordfight|choreograph|1v1|beats?(?: up)?|beating|attack(?:s|ing)?|kill(?:s|ing)?|defeat(?:s|ing)?|destroy(?:s|ing)?|slay(?:s|ing)?|hunt(?:s|ing)?|take(?:s)? on|face(?:s)? off)"
WEAPON = {  # the words for a weapon: the weapon
    "katana": "katana", "sword": "sword", "blade": "sword", "sabre": "sword", "saber": "sword", "dagger": "dagger", "knife": "knife", "knives": "knife", "greatsword": "greatsword", "claymore": "greatsword", "hammer": "hammer", "mace": "hammer",
    "axe": "axe", "ax": "axe", "spear": "spear", "lance": "spear", "halberd": "spear", "trident": "spear", "glaive": "spear", "naginata": "spear", "polearm": "spear", "scythe": "scythe", "sythe": "scythe", "scyth": "scythe", "sickle": "scythe", "reaper": "scythe", "machete": "sword", "rapier": "sword", "cutlass": "sword", "scimitar": "sword", "kunai": "dagger", "cleaver": "axe", "battleaxe": "axe", "warhammer": "hammer", "sledgehammer": "hammer",
    "rod": "rod", "pipe": "rod", "bat": "rod", "crowbar": "rod", "nunchucks": "rod", "nunchaku": "rod", "club": "rod", "staff": "rod", "stick": "rod", "pole": "rod", "wand": "staff"}
BARE = r"\b(?:bare|unarmed|fists?|fist ?fight|punch\w*|kick\w*|box\w*|karate|kung ?fu|martial|mma|brawl\w*|hand to hand|hand-to-hand|no weapons?|without weapons?)\b"
NOT_YET = {"gun": "guns? pistols? rifles? shotguns? revolvers? snipers?", "bow": "bows? crossbows? archers? arrows?", "whip": "whips?", "chain": "chains? flails?", "claws": "claws?", "shield": "shields?"}  # weapons somebody may ask for that nobody can hold here yet: said, not left out in silence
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
            if m.group(0) in NOT_POWERS.split() and (not re.match(HAS_POWER, text[m.end():]) or re.search(r"\b(?:at|by|during|in the|under the|in|until|every|to)(?: the)? $", text[:m.start()])):  # "at night, guy with lightning fists": the night is when, not what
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
    if re.search(r"\b(?:vs|versus|against|battle|battel|duel\w*|brawl|sparring|showdown|swordfight\w*|choreograph\w*|1v1)\b", t):
        return True
    if len(_people(t)) > 1 and re.search(rf"\b{FIGHTS}\b", t):
        return True
    return bool(re.search(r"\b(?:fi?gh?t|figth|fihgt|clash|spar|(?:boxing|wrestling|sword|karate) match|bout)\w*", t)) and not re.search(r"\b(?:stance|idle|pose|walk cycle|single|one punch|one kick|fight(?:ing)? (?:stance|idle|pose|move|animation for))\b", t)


def _clean(text: str) -> str:
    t = " " + re.sub(r"[_/,.;:!?()\"]+", " ", spoken(text).lower().replace("’", "'")) + " "
    t = re.sub(r"\b(?:great|big|huge|giant|massive|buster|heavy|oversized|two[- ]handed)[ -]+swords?\b", " greatsword ", t)
    return re.sub(r"\s+", " ", re.sub(r"\bboss (?=fight|battle)", " ", re.sub(STYLES, " anime ", t)))


def _one(text: str, usual: str) -> dict:
    people, powers = _people(text), _powers(text)
    weapon = next((WEAPON[w.rstrip("s") if w.rstrip("s") in WEAPON else w] for w in re.findall(r"[a-z]+", text) if w in WEAPON or w.rstrip("s") in WEAPON), None)
    color = next((COLOR[w] for w in re.findall(r"[a-z]+", text) if w in COLOR), None)
    weaves = bool(re.search(WEAVES, text))
    wear = "weaver" if weaves else next((n for _, n, _ in people if n not in ("street", "fighter", "weaver")), None) or next((n for _, n, _ in people if n == "weaver" and not weapon), None) or (people[0][1] if people and people[0][1] != "weaver" and not (weapon or powers) else None)
    if not wear:
        wear = {"katana": "swordsman", "sword": "swordsman", "greatsword": "knight", "hammer": "knight", "axe": "knight", "spear": "samurai", "rod": "street", "dagger": "ninja", "knife": "ninja", "staff": "mage", "scythe": "demon"}.get(weapon) or ((usual if usual in ("fighter", "street", "ninja") else "fighter") if re.search(BARE, text) else "swordsman" if powers else usual)
    return {"wear": wear, "weapon": None if weaves else weapon, "element": powers[0] if powers else None, "color": color, "weaves": weaves, "named": bool(people or weapon or powers or weaves), "bare": bool(re.search(BARE, text)) and not weapon}


def _halves(t: str) -> tuple[str, str]:
    """The sentence cut between the two who fight."""
    people = _people(t)
    if re.search(r"\b(?:guys|people|men|boys|girls|dudes|samurai|ninjas|knights|warriors|swordsmen|fighters|characters|players)\b[\w ]{0,12} with \w+", t) and len(people) < 2:
        return t, ""
    strong = [m for m in re.finditer(rf"\b{FIGHTS}\w*(?: (?:with|against|a|an|the|scene|between))*\b", t)]
    strong.sort(key=lambda m: not re.match(r"(?:vs|versus|against)\b", m.group(0)))  # "a sword fight like that one, a swordsman against a monk": it is parted at against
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
    bare = bool(re.search(BARE, t)) and not any(w.rstrip("s") in WEAPON or w in WEAPON for w in re.findall(r"[a-z]+", t))  # said of one of them, it holds for that one only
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
        if (a["element"] or b["element"]) and not bare and not x.get("bare") and not x["weapon"] and x["wear"] in ("swordsman", "samurai", "knight"):
            x["weapon"] = {"knight": "greatsword"}.get(x["wear"], "katana")
    powers = bool(a["element"] or b["element"] or a["weaves"] or b["weaves"])
    if b["weaves"]:
        a["weapon"] = a["weapon"] or (None if bare or a.get("bare") else "katana")
        a["element"] = a["element"] or ("fire" if _can_draw() else None)
        b["element"] = b["element"] or ("blood" if _can_draw() else None)
    fits = {"swordsman": "katana", "samurai": "katana", "ninja": "dagger", "knight": "greatsword", "mage": "staff", "demon": "axe", "robot": "spear", "weaver": "dagger", "king": "greatsword", "monk": "rod", "gentleman": "katana", "fighter": "spear", "street": "rod"}
    armed = bool(a["weapon"] or b["weapon"])
    if armed and not bare:  # one with a weapon against bare hands is no fight
        for x in (a, b):
            if not x["weapon"] and not x["weaves"] and not x.get("bare"):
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
    return f'''"""{title or mid.replace("-", " ").capitalize()}. Run `flame motion make {mid} --fx --draft` after every change, then `flame motion critic {mid}`, until a critic gives 90."""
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


CARS = {"sport": r"cars?|sports? ?car|race ?car|racer|supercar|lambo\w*|ferrari|drift\w*|vehicles?|getaway", "van": r"vans?|bus|ambulance|delivery", "pickup": r"trucks?|pick ?-?ups?|jeep|monster ?truck|suv|4x4|off ?road"}
SPINS = r"burn(?:s|ing)? ?-?outs?|(?:tyre|tire|wheel)s? ?-?(?:smok\w*|spin\w*|burn\w*)|(?:spin\w*|smok\w*|burn\w*|screech\w*) (?:the |its |his |her )?(?:tyre|tire|wheel)s?|peel\w* out"
MOVES = r"\b(?:battle ?grounds?|tsb|ability|abilities|ultimates?|ult|skills?|special(?: move| attack)?|finisher|m1s?|awakening|move ?set|power ?up attack|combos?|domain(?: expansion)?|(?:super|signature|anime|jutsu|cursed) (?:move|attack|technique)|jutsus?)\b"
ATTACK = r"\b(?:moves?|attacks?|slash\w*|punch\w*|kick\w*|slam\w*|strikes?|blast\w*|cuts?|combos?|blows?)\b"
VAGUE = r"\b(?:cool|epic|sick|crazy|insane|dope|fire|hard|amazing|awesome|best|good|nice|anime|some)\b[\w ]{0,24}\b(?:animations?|anims?|animate|something|smth)\b"


def is_drive(text: str) -> bool:
    """Whether a sentence is about a car and not about people."""
    t = _clean(text)
    return bool(re.search(r"\b(?:" + "|".join(CARS.values()) + r"|driv(?:e|es|ing)|(?:car|police|cop|high speed) ?chase|" + SPINS + r"|(?:do|doing|does|spin\w*) donuts?)\b", t)) and not is_fight(re.sub(r"\bchas\w+|\bcrash\w*|\bagainst\b", " ", t))


def is_run(text: str) -> bool:
    """Whether a sentence wants somebody to go through several paces, or a run with a leap: more than one loop can show."""
    t = _clean(text)
    if re.search(r"\b(?:loops?|cycles?|idle|on the spot|in place)\b", t):
        return False
    said = [bool(re.search(w, t)) for w in (r"\b(?:walk|stroll)\w*", r"\b(?:run|running|runs|jog\w*|sprint\w*|dash\w*)\b", r"\b(?:jump|leap|vault|bound)\w*")]
    return sum(said) >= 2 or bool(re.search(r"\b(?:parkour|free ?run\w*)\b", t))


def run_draft(mid: str, title: str | None, ask: str | None) -> str:
    """The script of somebody who walks, runs, sprints and leaps, with a street and a camera."""
    q = _one(_clean(ask or ""), "street")
    args = "".join(f", {k}={v!r}" for k, v in (("title", title), ("about", ask)) if v)
    more = "".join(f', {k}="{q[k]}"' for k in ("element", "color") if q[k])
    pace = ', pace="ninja"' if q["wear"] in ("ninja", "swordsman", "samurai") or re.search(r"\b(?:ninja|naruto|shinobi)\b", _clean(ask or "")) else ""
    return f'''"""{title or mid.replace("-", " ").capitalize()}. Run `flame motion make {mid} --fx --draft` after every change, then `flame motion critic {mid}`, until a critic gives 90."""
from flame_motion import Fight

f = Fight({mid!r}{args}, on=24)

# one person, no fight. Their own character and place go here if the game has them
hero = f.fighter("hero", wear="{q["wear"]}", stance="relaxed"{more})
f.place("street")

# a stroll, a run, a sprint and a great leap, in three shots. Of your own: A.course(0, [(2, "walk"), (1.5, "run"), (1, "sprint")]) and A.bound(at) inside a shot
f.free_run(hero{pace})

f.save()
'''


def is_ability(text: str) -> bool:
    """Whether a sentence asks for one big move of a game, which needs somebody to land on."""
    t = _clean(text)
    if re.search(r"\b(?:idle|walk\w*|run\w*|danc\w*|emotes?|sit\w*|sleep\w*|wav(?:e|es|ing)|jump|climb\w*|swim\w*)\b", t):
        return False
    if re.search(MOVES, t) or _powers(t) and re.search(ATTACK, t):
        return True
    return bool(re.search(VAGUE, t)) and not _people(t)  # "make some cool animations": what is asked for is to be impressed, and one big move does that


def _script(mid: str, title: str | None, ask: str | None, on: int, how: str, body: str) -> str:
    args = "".join(f", {k}={v!r}" for k, v in (("title", title), ("about", ask)) if v)
    return f'"""{title or mid.replace("-", " ").capitalize()}. Run `flame motion make {mid} {how}` after every change, then `flame motion critic {mid}`, until a critic gives 90."""\nfrom flame_motion import Fight\n\nf = Fight({mid!r}{args}, on={on})\n{body}\nf.save()\n'


STAYS = r"stop\w*|park\w*|handbrake|halt\w*|stand\w*"


def _stops(z: int) -> tuple:
    return 2.4, "off, and round into a stop", f"s.drive(hero, [(0, (-4, {z})), (0.9, (4, {z + 58})), (2.0, (-3, {z + 96}))], drift=0.8, stop=True)", 's.chase(hero, "corner")'


def _gone(z: int) -> tuple:
    return 2.4, "sideways past the camera, and gone", f"s.drive(hero, [(0, (-4, {z})), (0.8, (4, {z + 50})), (1.5, (-5, {z + 100})), (2.4, (0, {z + 190}))], drift=1.0)", 's.chase(hero, "passing")'


def drive_draft(mid: str, title: str | None, ask: str | None) -> str:
    """The script of a scene with cars for a sentence: every shot is there to be changed."""
    t = _clean(f"{ask or ''} {'' if ask else mid.replace('-', ' ')}")
    has = lambda w: bool(re.search(rf"\b(?:{w})\b", t))
    kind = next((k for k in ("van", "pickup") if has(CARS[k])), "sport")
    color = next((COLOR[w] for w in re.findall(r"[a-z]+", t) if w in COLOR), None)
    two, small = has(r"chas\w+|rac(?:e|es|ing)|police|cops?|two cars|2 cars|versus|vs|escap\w+|getaway"), has(r"simple|small|short|just|quick|basic")
    day = "" if not has(r"day|daylight|sunny|noon|morning|sun") else ", day=True"
    out = [f'\n# where: a city street of 420 studs; day=True is noon\nf.place("street"{day})\n\n# the cars: kind = sport, police, van, pickup; they stand where `at` = (right, forward) says until s.drive sends them off\nhero = f.car("hero", kind="{kind}", at=(-4, -60)' + (f', color="{color}"' if color else "") + ")"]
    if two:
        cops = has(r"police|cops?|sheriff|escap\w+|getaway")
        out.append('rival = f.car("rival", kind="police", at=(4, -84))' if cops else f'rival = f.car("rival", kind="{"sport" if kind != "sport" else "pickup"}", at=(4, -84), color="{"#22242C" if color != "#22242C" else "#C4202E"}")')
    z = -60
    def shot(seconds, name, *lines):
        out.append(f'\ns = f.shot({seconds}, "{name}", on=0)\n' + "\n".join(lines))
    hot, rounds = has(SPINS + r"|smoke|smoking|smoky"), has(r"donuts?|doughnuts?")
    burn, ends = 'burnout=(0.2, 2.3)', has(r"crash\w*|smash\w*|wreck\w*|explo\w+|hit|hits|accident|destroy\w*")
    show = ('s.chase(hero, "tyre", until=0.6)', 's.chase(hero, "smoke", at=1.0, until=1.3)', 's.chase(hero, "corner", at=1.9)')  # one take: the rear wheel lights up, then the nose in front of a wall of smoke
    donuts = ("two donuts in its own smoke", "s.drive(hero, [], donut=(0.15, 3.0, 2))", 's.chase(hero, "high", turn=30)')
    if small and (hot or rounds):
        if hot:
            shot(2.8, "the tyres go up in smoke", f"s.drive(hero, [(2.3, (-4, {z})), (2.8, (-4, {z + 13}))], {burn}{', stop=True' if rounds else ''})", *show)
            z += 13
        if rounds:
            shot(3.4, *donuts)
        else:
            shot(*(_stops(z) if has(STAYS) else _gone(z)))
        return _script(mid, title, ask, 24, "--fx --sound", "\n".join(out) + "\n")
    if small:
        shot(3.2, "off it goes, and round into a stop", f"s.drive(hero, [(0.4, (-4, {z})), (1.3, (-3, {z + 34})), (2.2, (4, {z + 92})), (2.9, (-3, {z + 126}))], drift=0.8, stop=True)", 's.chase(hero, "low", until=1.7)', 's.chase(hero, "corner", at=2.2)')
        return _script(mid, title, ask, 24, "--fx --sound", "\n".join(out) + "\n")
    if rounds and ends:  # what is wrecked at the end cannot spin any more
        shot(3.4, *donuts)
        z += 1
    if hot:
        shot(2.8, "the tyres go up in smoke", f"s.drive(hero, [(2.3, (-4, {z})), (2.8, (-4, {z + 13}))], {burn})", *([f"s.drive(rival, [(2.2, (4, {z - 24})), (2.8, (4, {z - 16}))])"] if two else []), *show)
        z += 13
    else:
        shot(1.5, "the wheels bite", f"s.drive(hero, [(0.5, (-4, {z})), (1.5, (-4, {z + 32}))])", *([f"s.drive(rival, [(0.75, (4, {z - 24})), (1.5, (4, {z - 6}))])"] if two else []), 's.chase(hero, "wheel")')
        z += 32
    if hot:  # no straight road without anything on it after all that smoke: it bursts out of its own cloud
        shot(0.9, "out of its own smoke", f"s.drive(hero, [(0, (-4, {z})), (0.9, (0, {z + 50}))])", *([f"s.drive(rival, [(0, (4, {z - 29})), (0.9, (6, {z + 28}))])"] if two else []), 's.chase(hero, "front", near=0.9)')
        z += 50
    else:
        shot(1.8, "down the street", f"s.drive(hero, [(0, (-4, {z})), (1.8, (0, {z + 118}))])", *([f"s.drive(rival, [(0, (4, {z - 38})), (1.8, (6, {z + 96}))])"] if two else []), f's.chase(hero, "{"front" if two else "behind"}")')
        z += 118
    shot(2.0, "sideways through the middle", f"s.drive(hero, [(0, (0, {z})), (0.7, (6, {z + 48})), (1.4, (-6, {z + 88})), (2.0, (-4, {z + 122}))], drift=1.0)", *([f"s.drive(rival, [(0, (6, {z - 22})), (0.8, (4, {z + 30})), (2.0, (5, {z + 106}))], drift=0.4)"] if two else []), 's.chase(hero, "corner", turn=-70)')
    z += 122
    if has(r"jump\w*|ramp|fly\w*|flies|air|stunt\w*") or not hot and not rounds and has(r"crazy|insane|epic"):
        shot(1.9, "over the ramp", f"s.drive(hero, [(0, (-4, {z})), (1.9, (-4, {z + 118}))], jump=(0.55, 1.25))", 's.chase(hero, "side", near=1.05)', "s.slow(0.8, 1.05, 0.35)")
        z += 118
    if ends:
        out.insert(1, f'wall = f.car("parked", kind="van", at=(-2, {z + 78}), yaw=78)')
        shot(2.4, "into the van", f"s.drive(hero, [(0, (-4, {z})), (0.85, (-2, {z + 67}))], crash=0.85)", 's.chase(hero, "side", until=0.8)', 's.chase(hero, "high", at=1.5, near=0.8, turn=-50)')
    elif hot and not two and not rounds and not has(STAYS):
        shot(*_gone(z))
    else:
        shot(2.6, "the handbrake, and it stands", f"s.drive(hero, [(0, (-4, {z})), (0.8, (2, {z + 56})), (1.7, (-1, {z + 84}))], drift=1.0, stop=True)", *([f"s.drive(rival, [(0, (5, {z - 16})), (1.2, (7, {z + 66})), (2.4, (7, {z + 170}))])"] if two else []), 's.chase(hero, "corner", turn=60)')
    if rounds and not ends:
        z += 84
        shot(3.4, *donuts)
    if z > 170:  # the road goes on behind the last shot
        out[0] = out[0].replace(f'f.place("street"{day})', f'f.place("street", way=(-90, {z + 240}){day})').replace("of 420 studs", f"of {z + 330} studs")
    return _script(mid, title, ask, 24, "--fx --sound", "\n".join(out) + "\n")


def ability_draft(mid: str, title: str | None, ask: str | None) -> str:
    """One big move of a battlegrounds game, on somebody it lands on: how it starts, the blow, and what is left."""
    q = heard(f"{ask or ''} {'' if ask else mid.replace('-', ' ')}")
    a, t = q["a"], _clean(ask or mid)
    who = {k: a[k] for k in ("weapon", "element", "color") if a[k]}
    has = lambda w: bool(re.search(rf"\b(?:{w})\w*", t))
    rows = []
    if a["element"]:
        rows.append(("f.kindle(hero, target)", "the power wakes, and stays in every blow after it") if a["element"] == "fire" else ("f.awaken(hero, target)", "the power wakes"))
    if a["weapon"]:
        rows += [("f.assault(hero, target, cuts=3)", "cut after cut"), ("f.finish(hero, target)", "through them, silence, and the cut opens late")] if has("finish|ult|execut|kill|slice|half") else [("f.assault(hero, target, cuts=3)", "cut after cut"), ("f.launch(hero, target, into=\"wall\")", "the one with everything behind it")]
    else:
        n = next((max(3, min(9, int(m.group(1)))) for m in [re.search(r"\b([2-9])[ -]?(?:hits?|m1s?|blows?|punch\w*|kicks?|times)\b", t)] if m), 5)
        rows += [("f.leap(hero, target)", "a flying kick to get there") if has("kick") else ("f.rush(hero, target)", "in"), (f"f.flurry(hero, target, blows={n}, turnabout=False)", "a storm of blows"), ("f.launch(hero, target)", "the one with everything behind it"), *([("f.chase(hero, target)", "after them, and down into the ground")] if has("ult|slam|ground|smash|crater|final|finish|awaken") else [])]
    body = f'\n# who does it, and who it lands on. element= is what the blows are made of\nhero = f.fighter("hero", wear="{a["wear"]}"' + "".join(f', {k}="{v}"' for k, v in who.items()) + ')\ntarget = f.fighter("target", wear="street")\n\n' + f'f.place("{q["place"] if q["place"] != "train" else "rooftop"}")\n\n# the move, piece by piece. In the game, `hero` is the player and `target` whoever they hit\n' + "\n".join(f"{c}  # {w}" for c, w in rows) + "\n"
    return _script(mid, title, ask, 24, "--fx --sound", body)
