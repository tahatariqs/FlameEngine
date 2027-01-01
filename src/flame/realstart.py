"""The realistic side for somebody who has never seen Flame: hears that a sentence means a game that looks like a film (guns, burnouts, cars that blow up, a vault, grenades), writes a first scene for it out of the models that
lie in the buyer's folder, and says what a realistic effect still lacks. The drawn side is in `craft`."""
from __future__ import annotations

import math
import os
import re
from pathlib import Path

ASKED = r"\b(?:hyper ?-?real\w*|realis\w*|photo ?-?real\w*|real[- ]life|life ?-?like|true to life|gta\w*|grand theft\w*|jail ?break|cinematic|movie[- ]like|like (?:in )?(?:a |the )?(?:movies?|films?)|cops? and robbers?|robber(?:y|ies)|heists?|open world)\b"
DRAWN = r"\b(?:anime|manga|cartoon\w*|toon|stylized|stylised|voxel\w*|studs?|lego|low.?poly|pixel\w*|magic\w*|spells?|jutsu|cursed|demon\w*|ninjas?|samurai|dragons?|cute|chibi|energy|laser guns?|blasters?|sci.?fi)\b"
GUN = r"guns?|gun ?fire|gun ?shots?|gun ?fx|muzzle(?: ?flash(?:es)?)?|pistols?|handguns?|rifles?|shotguns?|snipers?|smgs?|uzis?|ak.?47|ar.?15|m4|m16|glocks?|deagle|revolvers?|miniguns?|machine ?guns?|lmgs?|firearms?|weapons? (?:fire|flash\w*|shots?)|silencers?|suppressors?|suppressed|silenced"
CAR = r"cars?|vehicles?|trucks?|vans?|sedans?|suvs?|taxis?|cop cars?|limos?"
BOOM = r"explo\w*|blow(?:s|n|ing)?(?: \w+)? ?up|blew(?: \w+)? up|bombs?|bombed|dynamite|tnt|c4|detonat\w*|grenades?|rpg.?7|rpgs?(?= (?:explo|hits?|shots?|fires?|launch|rockets?|rounds?|blows?|impacts?|effect|fx|vfx))|rockets?|missiles?|blasts?|airstrikes?"
DOOR = r"vaults?|safes?|bank ?doors?|(?:steel|metal|armou?red|heavy|blast) ?(?:doors?|gates?)"
BURN = r"burn ?-?outs?|drift\w*|donuts?|tires?|tyres?|wheel ?spins?|skid\w*"
HIT = r"bullet ?(?:hits?|holes?|impacts?)|ricochets?|impacts? of bullets?|shots? (?:hit|land)\w*|surface impacts?"
FIRE = r"on fire|burning|burns?|molotovs?|flames?|fires?|arson|ablaze"
ROCKET = r"rpg.?7|rpgs?(?= (?:explo|hits?|shots?|fires?|launch|rockets?|rounds?|blows?|impacts?|effect|fx|vfx|vs|and|on|at))|bazookas?|rocket ?launchers?|rockets?|missiles?"
THROWN = r"grenades?|molotovs?|flash ?bangs?|stun ?grenades?|smoke ?(?:grenades?|bombs?|screens?)|frags?"
HYDRANT = r"(?:fire ?)?hydrants?|water ?mains?|burst (?:water ?)?pipes?|broken pipes?"
CHOPPER = r"helicopters?|choppers?|helis?|rotor ?wash|rotors?"
NITRO = r"nitro\w*|nos|backfir\w*|exhaust (?:flames?|fire|pops?)|afterburners?"
POLICE = r"(?:police|cops?|emergency|ambulance) ?(?:car ?)?(?:lights?|sirens?)|sirens?|light ?bars?"
ATM = r"atms?|cash ?(?:machines?|points?)|cash registers?|bank ?notes?|flying (?:money|cash)"
STATION = r"(?:gas|petrol|fuel|filling) ?stations?|(?:gas|petrol|fuel) ?pumps?"
CUT = r"thermite|(?:cut|cuts|cutting|melt|melts|melting|burn|burns|burning|drill\w*|laser)(?: \w+){0,3} (?:open|through|into|a|the)(?: \w+){0,2} (?:safe|vault|door|steel|metal|wall)s?|(?:laser|plasma|cutting) ?(?:cutters?|torch(?:es)?)|blow ?torch\w*"
WINDOW = r"(?:shop |store |glass )?windows?|store ?fronts?|jewell?e?r?y (?:store|case|shop)s?|display cases?|glass (?:panes?|walls?|doors?)"
SMASH = r"smash\w*|break\w*|broken?|shatter\w*|crash\w*|rob\w*"
SCRAPE = r"scrap(?:e|es|ing)|grind\w*|(?:metal|car|crash) sparks?|sparks? (?:from|when|of) (?:the |a )?(?:car|metal|rims?|crash)\w*"
CRASH = r"(?:car |traffic |road )?crash(?:es|ed|ing)?|collisions?|collid\w+|head.?on|smash\w* into|r(?:u|a)ns? into|fender ?benders?|car accidents?"
CITY = ', colors=("#D8CDBB", "#CFB9AC", "#A9BDB8", "#DCD0B0", "#C7D0D2")'
# the first scenes there are, most special first: (its name, what it takes to be meant)
KINDS = [("atm", (ATM,)), ("station", (STATION,)), ("cut", (CUT,)), ("door", (DOOR, BOOM + "|blow\\w*|breach\\w*|break\\w*|crack\\w*|open\\w*|rob\\w*")), ("rocket", (ROCKET,)), ("hydrant", (HYDRANT,)), ("nitro", (NITRO,)), ("police", (POLICE,)), ("chopper", (CHOPPER,)), ("crash", (CAR, CRASH)), ("window", (WINDOW, SMASH)), ("scrape", (SCRAPE,)), ("car", (CAR, BOOM + "|wreck\\w*|destroy\\w*")), ("hits", (HIT,)), ("guns", (GUN,)), ("burnout", (BURN,)), ("thrown", (THROWN,)), ("boom", (BOOM,)), ("fire", (FIRE,))]
KNOWN = {"pistol": r"pistols?|handguns?|glocks?|deagle|revolvers?|light", "smg": r"smgs?|uzis?|sub ?machine ?guns?", "rifle": r"(?<!sniper )rifles?|ak.?47|ar.?15|m4|m16|assault\w*|medium", "shotgun": r"shotguns?", "sniper": r"snipers?|heavy|50 ?cal\w*|anti.?mat\w+", "minigun": r"miniguns?|machine ?guns?|lmgs?|gatling", "silenced": r"silencers?|suppress\w*|silenced"}
LONG = {"pistol": 1.7, "smg": 2.8, "rifle": 4.0, "shotgun": 4.6, "sniper": 6.2, "minigun": 5.0, "silenced": 2.4}


def _has(words: str, low: str) -> re.Match | None:
    return re.search(rf"\b(?:{words})\b", low)


def wants(ask: str) -> str | None:
    """Which realistic first scene a sentence means, or None when it is for the drawn side: "make a gun flash" is "guns", "a fire sword attack" None."""
    low = re.sub(r"\b(?:gun|cease)[ -]?fire\b", "gunfire", ask.lower())
    said = _has(ASKED, low) or re.search(ASKED, low)
    if re.search(DRAWN, low) and not said:
        return None
    for kind, need in KINDS:
        if all(_has(w, low) for w in need):
            if kind in ("chopper", "scrape") and (not said or _has(BOOM, low)):
                continue
            if kind in ("cut", "window") and (_has(DRAWN, low) or _has(BOOM, low)) and not said:
                continue
            if kind == "crash" and _has(BOOM, low):
                continue  # it goes up: that is the whole car
            if kind == "rocket" and not said and not _has(r"rpg\w*.?7?|bazookas?|rocket ?launchers?|missiles?", low):
                continue  # "a rocket punch"
            if kind in ("fire", "boom", "burnout") and not said and not (kind == "boom" and _has(r"dynamite|tnt|c4|grenades?|rpg.?7|rpgs?(?= (?:explo|hits?|shots?|fires?|launch|rockets?|rounds?|blows?|impacts?))|gas station|barrels?|fuel", low)):
                return None  # "an explosion", "a fire attack" alone may be drawn; the drawn side is the main style
            return kind
    return None


def found(words: str, root: Path | None = None, limit=4000) -> str | None:
    """A .glb of the buyer's folder that is called like this, as a path a scene can use."""
    root, best, seen = Path(root or "."), None, 0
    for at, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in ("node_modules", "build", "dist", "baked", "runs", "cache", "Packages"))
        if len(Path(at).relative_to(root).parts) > 4:
            dirs[:] = []
        for f in sorted(files):
            seen += 1
            if f.lower().endswith(".glb") and not f.startswith(("stand-in", "thrown-", "rocket.")) and re.search(rf"(?:^|[^a-z])(?:{words})", re.sub(r"[_\-. ]+", " ", f.lower())):
                p = (Path(at) / f).relative_to(root).as_posix()
                if best is None or len(p) < len(best):
                    best = p
        if seen > limit:
            break
    return best


def _single(file: str) -> str:
    """`, only="..."` when a file shows the same thing several times side by side (a set of three grenades): one of them is thrown, not the set."""
    import tempfile

    from . import model
    try:
        with tempfile.TemporaryDirectory() as d:
            parts = model.prepare(Path(file), Path(d))["pieces"]
    except Exception:  # noqa: BLE001 - a file that cannot be read says so when the scene is made
        return ""
    groups: list[list[int]] = []  # parts that touch belong together
    near = lambda a, b: all(a["high"][i] >= b["low"][i] and b["high"][i] >= a["low"][i] for i in range(3))
    for i, p in enumerate(parts):
        mine = [g for g in groups if any(near(p, parts[k]) for k in g)]
        groups = [g for g in groups if g not in mine] + [[i, *(k for g in mine for k in g)]]
    size = lambda g: sum(parts[k]["triangles"] for k in g)
    if len(groups) < 2 or any(len(g) != len(groups[0]) or abs(size(g) - size(groups[0])) > size(groups[0]) * 0.02 for g in groups):
        return ""
    return f', only=r"(?:{"|".join(re.escape(parts[k]["name"].split("/")[-1]) for k in sorted(min(groups, key=min)))})(?: |$)"'


def _loaded(file: str, at, length: float) -> tuple[list[str], str]:
    """The lines that put a launcher there, and `, thing=...` when the file has its rocket as a part of its own: then that one flies, and the tube is empty."""
    import tempfile

    from . import model
    plain = [f's.model("{file}", ({at[0]}, {at[1]}, {at[2]}), length={length}, name="launcher", foot=False)   # its front must look toward -Z: turn=(0, 180, 0) or (0, 90, 0)']
    words = r"rocket|war.?head|missile|grenade_?rocket"
    try:
        with tempfile.TemporaryDirectory() as d:
            parts = model.prepare(Path(file), Path(d))
        flies = set(model.chosen(parts, words))
    except Exception:  # noqa: BLE001
        return plain, ""
    P = parts["pieces"]
    if not flies or len(flies) == len(P):
        return plain, ""
    box = lambda n: ([min(P[i]["low"][k] for i in n) for k in range(3)], [max(P[i]["high"][k] for i in n) for k in range(3)])
    long = lambda b: max(b[1][0] - b[0][0], b[1][2] - b[0][2])
    tube, rocket = box([i for i in range(len(P)) if i not in flies]), box(flies)
    if rocket[1][2] - rocket[0][2] < 0.6 * long(rocket):  # it lies across: they have to turn it first
        return plain, ""
    k = length / long(tube)
    mid = lambda b, i: (b[0][i] + b[1][i]) / 2
    put = [mid(rocket, i) for i in range(3)]
    # some files show the rocket beside the tube: it goes into it, with its head out. The round long pieces say where the tube runs
    wide = lambda p, i: p["high"][i] - p["low"][i]
    runs = [p for i, p in enumerate(P) if i not in flies and abs(wide(p, 0) - wide(p, 1)) < 0.25 * wide(p, 0) and wide(p, 2) > 2 * wide(p, 0)]
    if runs:
        axis = [sum(p["low"][i] + p["high"][i] for p in runs) / 2 / len(runs) for i in (0, 1)]
        if math.hypot(put[0] - axis[0], put[1] - axis[1]) > 0.25 * (rocket[1][0] - rocket[0][0]):
            put = [*axis, tube[0][2] + 0.12 * long(rocket)]
    there = ", ".join(str(round(at[i] + (put[i] - mid(tube, i)) * k, 3)) for i in range(3))
    return [f's.model("{file}", ({at[0]}, {at[1]}, {at[2]}), length={length}, name="launcher", foot=False, without=r"{words}")   # its front looks toward -Z',
            f's.model("{file}", ({there}), length={round(long(rocket) * k, 3)}, name="loaded", foot=False, only=r"{words}")   # the rocket in it is a part of its own: this one flies'], ', thing="loaded"'


def _head(id, title, ask, seconds, stage, about) -> list[str]:
    city = found("city|town|downtown|crossing|intersection|cityblock|street|block") if "s.street(" in stage else None
    if city:
        stage += f"""\n# A CITY OF THEIR OWN LIES THERE, and it looks far more real than the street above: delete `s.street(...)` and write
# s.town("{city}", 520, "golden", at=(0, 0))   # length in studs, at = the spot of it that comes to (0, 0): look at it bare first and find a road, turn=90 when the road runs across"""
    return [f'"""{title}. {about} Run `flame make {id}`, then `flame look {id}` and `flame watch {id}`."""', "from flame.kit import Scene", "", f's = Scene("{id}", "{title}", {seconds:g}, palette="ember", world="city-day",', f"          prompt={ask!r})", stage, ""]


def _when(low: str) -> str:
    return "night" if _has(r"night|dark|midnight", low) else "dusk" if _has(r"dusk|sunset|evening|golden hour", low) else "day"


SWAP = "# Stand-ins of Flame are used where no model was found: put their own .glb into the project and name it here. `flame model <file.glb>` says how large it is and what its parts are called."


WALLS = ('color="#BDB6A8", material="Concrete"', 'color="#3E5F6B", material="CorrodedMetal"', 'color="#7E4638", material="Brick"')


def _guns(id, title, ask, low) -> str:
    kinds = [k for k, w in KNOWN.items() if _has(w, low)]
    if _has(r"light|small", low) and _has(r"heavy|big", low) or not kinds:
        kinds = [k for k in ("pistol", "rifle", "sniper") if k in kinds or not kinds or len(kinds) < 3] if not (len(kinds) >= 3) else kinds
    kinds = kinds[:4]
    each = 4.0
    # (shots beside the shooter, beside the muzzle, seen where they land), a second
    burst = {"pistol": (1, 2, 1, 2.8), "smg": (6, 12, 6, 12), "rifle": (4, 8, 5, 10), "shotgun": (1, 1, 1, 1.1), "sniper": (1, 1, 1, 0.9), "minigun": (18, 34, 14, 26), "silenced": (1, 2, 1, 2.6)}
    L = _head(id, title, ask, each * len(kinds) + 0.6, f's.street("{_when(low) if _when(low) != "day" else "dusk"}", sun=(-0.62, 0.34, 0.36))   # for the film only; the low sun stands behind the smoke and lights what the shots land in. The game has its own map', "Every gun is seen in the hands of somebody first, then from beside its muzzle, then where its shots land.") + ["s.handheld(0.3)"]
    miss = False
    for i, k in enumerate(kinds):
        z, t0, (a, b, c, rate), far = -10 - 95 * i, round(each * i, 2), burst[k], 26 if k in ("pistol", "silenced", "shotgun", "smg") else 46
        made, at = ("concrete", "metal", "brick")[i % 3], lambda q: f"{t0 + q:.2f}"
        f = found({"smg": "smg|uzi|mp5", "rifle": "rifle|ak|ar15|ar 15|m4", "sniper": "sniper|m82|awp|barrett", "pistol": "pistol|handgun|glock|1911|deagle|revolver", "minigun": "minigun|m134|lmg", "silenced": "silenced|suppress"}.get(k, k))
        miss |= f is None
        fire = f'g, "{k}", shots={{}}, rate={rate}, target="wall-{i + 1}", made="{made}", normal=(0, 0, 1)'
        L += [f"# {i + 1}. The {k}",
              (f'g = s.gun("{f}", (0, 3.95, {z}), {LONG[k]}, name="{k}")   # at eye height, its barrel toward -Z; whoever holds it comes by himself (s.shooter for another look)' if f else f'g = s.stand_in_gun("{k}", (0, 3.95, {z}), name="{k}")   # with their model: g = s.gun("models/{k}.glb", (0, 3.95, {z}), {LONG[k]}, name="{k}")'),
              f's.point("wall-{i + 1}", (0.3, 4.6, {z - far}))', f's.prop(at=(0, 5, {z - far - 2}), scale=(16, 10, 4), {WALLS[i % 3]})   # something its shots land in',
              'mx, my, mz = g["muzzle"]', f"X, Y, Z = mx, 3.95 + my, {z} + mz   # where the muzzle is",
              f's.gunfire(s.mark("{k}", {at(0.55)}), {fire.format(a)}, hits=False)   # seen in his hands; what it does to the wall comes later',
              f's.gunfire({at(1.45)}, {fire.format(b)}, hits=False)   # beside the muzzle',
              f's.gunfire({at(2.62)}, {fire.format(c)})   # where it lands',
              f's.light({at(0)}, {each}, (X + 4.5, Y + 3.2, Z + 1.0), reach=13, color="#D3DCEE", shape=[[0, 3.2], [{each}, 3.2]])   # a soft light from the side of the camera, or dark metal is a black shape',
              f's.light({at(2.52)}, 0.78, (3.6, 8.4, {z - far + 4.6}), reach=16, color="#FFD9A8", shape=[[0, 4.4], [0.78, 4.4]])   # a street lamp over the wall: dust is only seen when light falls on it',
              f's.{"cut" if i else "shot"}({at(0)}, (X + {4.0 if LONG[k] < 3 else 5.2}, Y + 0.30, Z - {4.0 if LONG[k] < 3 else 3.8}), (0.15, Y - 0.35, {z} + 0.25 * mz), 42)   # the one who fires, from the front and the side',
              f"s.focus({at(0)}, (0, Y, {z}), 0.35)",
              f's.shot({at(1.2)}, (X + {3.8 if LONG[k] < 3 else 4.9}, Y + 0.26, Z - {3.7 if LONG[k] < 3 else 3.5}), (0.15, Y - 0.35, {z} + 0.25 * mz), 41, 0, "linear")',
              f's.cut({at(1.25)}, (X + 1.9 + 0.42 * g["length"], Y + 0.25, Z - 0.35 - 0.10 * g["length"]), (X, Y + 0.05, Z - 0.10 * g["length"]), 42)   # beside the muzzle, close: the shape of the flash and the smoke',
              f's.focus({at(1.25)}, (X, Y, Z))   # what stands behind it melts into soft lights, like a real lens',
              f's.shot({at(2.47)}, (X + 1.7 + 0.40 * g["length"], Y + 0.2, Z - 0.35 - 0.12 * g["length"]), (X, Y + 0.05, Z - 0.10 * g["length"]), 41, 0, "linear")',
              f's.cut({at(2.52)}, (6.4, 4.9, {z - far + 2.7}), (0.5, 4.75, {z - far + 0.55}), 42)   # where they land, along the wall: one sees what jumps out of it against the street',
              f's.focus({at(2.52)}, (0.3, 4.6, {z - far}), 0.8)',
              f's.cut({at(3.3)}, (X + 1.5 + 0.2 * g["length"], Y - 0.25, Z - 1.5 - 0.3 * g["length"]), (X - 0.1, Y - 0.05, Z + 0.4), 44)   # from the front, low: the smoke that is left at the barrel',
              f's.focus({at(3.3)}, (X, Y, Z))', ""]
    if miss:
        L.insert(6, SWAP)
    return "\n".join([*L, "s.save()", ""])


def _car_line(rest="", at="(3, 0, -26)") -> str:
    f = found("cars?|sedan|coupe|suv|taxi|truck|van|police|muscle")
    return f'car = s.car("{f}", {at}{rest})' if f else f'car = s.stand_in_car(where={at}{rest})   # with their model: s.car("models/car.glb", {at})\n' + SWAP


def _car(id, title, ask, low) -> str:
    f = found("cars?|sedan|coupe|suv|taxi|truck|van|police|muscle")
    when = _when(low) if _when(low) != "day" else "day" if _has(r"\bday|noon|sunny|morning", low) else "golden"
    one = lambda name, at, color, turn="": f's.car("{f}", {at}, name="{name}", color="{color}"{turn})' if f else f's.stand_in_car("{name}", {at}, color="{color}")'
    L = _head(id, title, ask, 8.6, f's.street("{when}", sun=(-0.34, 0.42, -1.0), colors=("#D8CDBB", "#CFB9AC", "#A9BDB8", "#DCD0B0", "#C7D0D2"))   # for the film only; the game has its own map. "golden" is the last hour of sun, "dusk" and "night" make the fire the only warm light', "The car itself changes: it is lifted, loses its hood, doors and wheels, chars and stays there as a wreck.")
    L += ["# 1. It stands there, a small fire starts under it, and it goes up.", _car_line(at="(5, 0, -26)"), one("parked", "(13.0, 0, -4)", "#8D949B"), one("parked2", "(-13.2, 0, -8)", "#20344F", ", turn=(0, 180, 0)" if f else ""), 'boom = s.mark("boom", 1.8)',
          *(["s.burnout(0, boom - 0.1, car, 8)   # its tyres still smoke"] if _has(r"burnouts?|drift\w*|skid\w*|donuts?", low) else []),
          "m = s.car_explodes(boom, car, power=1.1, fuse=1.4)   # power=1.6 throws it higher; it gives back when it hangs highest and when it slams back", 's.mark("lands", m["down"])', "",
          "# 2. What stands near feels it by itself: the parked cars rock, lose their glass and are singed. Glass of the car itself rains, sparks drift for seconds.",
          's.debris(boom + 0.01, (5, 3.6, -26), 80, size=(0.07, 0.24), speed=(22, 62), up=0.45, colors=["#CFE4E6", "#9FC0C4", "#E8F2F0"], material="ClearGlass", kind="plate", gravity=105, life=(2.6, 4.2), radius=2.6)',
          "s.embers(boom + 0.9, 7.5, (4, 2, -26), rate=30, box=(26, 3, 26), size=0.15, rise=4)", "",
          "# 3. The camera: somebody across the road, low; then from behind it, against the last light; then what became of the car.", "s.handheld(0.4)", "s.shot(0, (-6.0, 1.9, -44.5), (5.2, 2.6, -25), 38)", 's.shot(boom - 0.05, (-5.6, 1.8, -43.6), (5.2, 3.0, -25), 38, 0, "ease-in-out")',
          's.shot(boom + 0.35, (-7.4, 1.5, -48), (5.2, 7.4, -25), 56, 0, "expo-out")   # one long look: the blast, the parts in the air and the car that slams back', 's.shot(3.45, (-8.2, 1.5, -49.6), (5.2, 7.0, -25), 56, 0, "linear")',
          "s.cut(3.5, (-6.0, 1.7, 6.0), (4.7, 6.6, -24), 52)   # from behind, against the light", 's.shot(4.9, (-5.4, 1.8, 4.0), (4.7, 6.4, -24), 51, 0, "linear")', "s.cut(4.95, (-7.6, 1.5, -31.0), (4.8, 3.4, -26.0), 48)   # what became of the car, close",
          's.shot(6.9, (-6.6, 1.7, -19.5), (5, 3.5, -26.0), 48, 0, "linear")', "s.cut(6.95, (-15.0, 2.0, -45.0), (4.0, 8.0, -25), 58)", 's.shot(8.6, (-17.0, 4.6, -49.0), (3.6, 9.0, -25), 58, 0, "ease-in-out")', "s.save()", ""]
    return "\n".join(L)


def _door(id, title, ask, low) -> str:
    f, c = found("vault|safe|armou?red door|bank door|steel door|gate"), found("dynamite|tnt|c4|charge|bomb|explosive")
    L = _head(id, title, ask, 9, "s.vault(hole=(11, 11))   # a bank's vault room for the film only; hole = the opening in its back wall, as wide and high as the leaf", "The door itself is torn out, flies, falls flat and stays there.")
    if not (f and c):
        L.append(SWAP)
    L += [f'door = s.model("{f}", (0, 0, -22.6), height=13, pose="closed")   # its front must look toward +Z: turn=(0, 180, 0). "closed" shuts a door that is modelled open, when it has an animation of its own' if f else 'door = s.stand_in_vault_door((0, 0, -22.2), 13)   # with their model: door = s.model("models/vault.glb", (0, 0, -22.6), height=13)',
          (f'spot = s.face(door, out=0.35)\ncharge = s.model("{c}", spot, length=2.6, turn=(90, 0, 0), name="charge", foot=False)\nfuse = (charge, (1.0, 0.3, 0.2))' if c else "charge, fuse = s.stand_in_dynamite(s.face(door, out=0.6), turn=(0, 0, 90))   # s.face(door, \"handle\") = the front of one of its parts"),
          'boom = s.mark("boom", 2.0)', "s.lit_charge(0.1, boom - 0.1, fuse)",
          'm = s.door_blown(boom, door, charge=charge)   # leaf=("door", "hinge") = words the names of the parts that fly are made of; `flame model <file>` lists them' if f else "m = s.door_blown(boom, door, charge=charge)   # it knows which part is the leaf", 's.mark("lands", m["down"])', "",
          "# The camera: the burning fuse close, then low from the side of the room, never in the way of the door, then what is left: the door on the floor and the open vault.", "s.handheld(0.35)", "s.shot(0, (4.6, 6.6, -12.5), (0.4, 6.4, -20.5), 40)", "s.focus(0, spot, 0.5)" if c else "", 's.shot(1.35, (3.2, 6.5, -14.6), (0.4, 6.4, -20.5), 38, 0, "linear")', "s.cut(1.4, (12.5, 2.4, 1.0), (0.5, 5.6, -20), 56)", "s.focus(1.4, 25, 0)", 's.shot(boom + 0.5, (14.0, 2.2, 4.0), (0.8, 5.0, -16), 60, 0, "expo-out")', 's.shot(4.9, (14.6, 2.3, 5.0), (0.8, 4.8, -16), 60, 0, "linear")',
          "x, y, z = m['lies']", "s.cut(4.95, (x + 9.5, 2.6, z + 10), (x - 0.5, 4.6, -20), 50)", 's.shot(9, (x + 7.0, 3.0, z + 7), (x - 0.5, 5.0, -21), 48, 0, "linear")', "s.save()", ""]
    return "\n".join(L)


def _burnout(id, title, ask, low) -> str:
    keys = ", rolls=[(0, 0), (launch, 0.3), (9, 20)], spins=[(0, 0), (spin, 0.1), (9, 60)]"
    line = _car_line(keys).replace("(3, 0, -26)", "(0, 0, -24)")
    if "s.car(\"" in line.split("#")[0]:
        line = line.replace("spins=[(0, 0), (spin, 0.1), (9, 60)]", "spins=[(0, 0), (spin, 0.1), (9, 60)], steers=[(0, 0), (1.6, -14), (2.6, 16), (3.8, -16), (launch, 0)]")
    L = _head(id, title, ask, 9, f's.street("{_when(low) if _when(low) != "day" else "golden"}", colors=("#D8CDBB", "#CFB9AC", "#A9BDB8", "#DCD0B0", "#C7D0D2"))   # for the film only; a low sun ("golden") or lamps at night show the smoke best', "The rear wheels spin, thick volumetric smoke swallows the car, it breaks out of it.")
    L += ['spin, launch = s.mark("spin", 0.8), s.mark("launch", 5.0)', line,
          's.move("car", 0, [(0, (0, 0, 0)), (spin, (0, 0, 0)), (launch, (0.6, 0, -4)), (6.2, (0.2, 0, -26), "ease-in"), (9.0, (0, 0, -120), "linear")],',
          "       turn=[(0, (0, 0, 0)), (spin, (1.0, 0, 0)), (1.6, (1.0, 7, 0)), (2.6, (1.0, -9, 0)), (3.8, (1.0, 10, 0)), (launch, (1.4, 0, 0)), (6.5, (0.3, 0, 0))])   # it squats, wags its tail, goes",
          "lamps = s.headlights(0, 8.9, car, reach=60, power=0.55)", 'red = s.lamp((car["binding"], car["tail"]), (0, 0.05, 1), None, "#FF2A14", 0.9, 22, 150)   # the tail lights colour the smoke',
          "s.burnout(spin, launch - spin + 1.2, car, size=15, lamps=[*lamps, red])", 's.smoke(0.0, spin + 0.5, (car["binding"], car["exhaust"][1]), "exhaust", 2.0)', "",
          "s.handheld(0.35)", "s.shot(0, (8.6, 1.3, -24.5), (2.2, 1.7, -18.4), 46)   # low, before the wheel that spins: the smoke goes the other way", 's.shot(2.3, (9.6, 1.5, -25.5), (2.0, 2.3, -18.0), 50, 0, "linear")', "s.cut(2.4, (-13, 4.4, -40), (0, 3.0, -22), 52)", 's.shot(4.75, (-9, 3.6, -43), (0, 3.0, -23), 52, 0, "linear")', "s.cut(4.8, (9, 3.0, -52), (0, 3, -30), 50)   # it comes out of its own smoke", 's.shot(6.5, (8.4, 2.6, -53), (0, 3, -36), 52, 0, "linear")', "s.cut(6.55, (6.6, 1.6, -66), (-0.6, 4.2, -26), 46)   # it is gone: the black marks and the cloud stay", 's.shot(9, (5.8, 1.7, -63), (-0.6, 4.6, -26), 46, 0, "linear")', "s.save()", ""]
    return "\n".join(L)


def _station(id, title, ask, low) -> str:
    when = _when(low) if _when(low) != "day" else "golden"
    L = _head(id, title, ask, 9.5, f'st = s.stand_in_station((0, 0, -30), when="{when}")   # for the film only; in the game: st = {{"pumps": [places], "roof": place, "pillars": [places], "windows": place}} of their own station', "One pump bursts, the fire runs to the next, then the tank under it all: the roof is thrown up and comes down.")
    f = found("cars?|sedan|coupe|suv|taxi|truck|van|muscle")
    L += [f'car = s.car("{f}", (20.5, 0, -27), name="car")' if f else 'car = s.stand_in_car(where=(20.5, 0, -27))   # with their model: s.car("models/car.glb", (20.5, 0, -27))', 'm = s.station_explodes(s.mark("spark", 1.0), st)   # every=0.85 seconds from pump to pump, power=1.4 throws it higher', 'boom, down = s.mark("boom", m["tank"]), s.mark("roof", m["down"])', 's.car_explodes(boom + 0.12, car, power=0.8, size=17)   # who was filling up goes with it', "",
          "# The camera: across the forecourt, low, all pumps in it; back for the large one; then along the fallen roof.", "s.handheld(0.4)", "s.shot(0, (-31, 3.0, 16), (-8, 6.5, -28), 50)", 's.shot(boom - 0.05, (-27, 3.0, 19), (-3, 7.5, -29), 52, 0, "linear")', 's.shot(boom + 0.5, (-34, 3.2, 34), (0, 13, -30), 62, 0, "expo-out")', 's.shot(down + 1.4, (-35, 3.4, 35), (0, 12, -30), 61, 0, "linear")',
          "s.cut(down + 1.45, (30, 2.4, 2), (0, 6.5, -28), 56)", 's.shot(9.5, (33, 3.0, 5), (0, 8, -28), 56, 0, "linear")', "s.save()", ""]
    return "\n".join(L)


def _crash(id, title, ask, low) -> str:
    when = _when(low) if _when(low) != "day" else "golden"
    L = _head(id, title, ask, 7.5, f's.street("{when}", colors=("#D8CDBB", "#CFB9AC", "#A9BDB8", "#DCD0B0", "#C7D0D2"))   # for the film only; the game has its own map', "The nose is pushed in and folds, the tail is thrown up, the bonnet springs open, steam, then the engine burns.")
    L += ['hit = s.mark("hit", 1.1)', 's.prop(at=(3, 1.6, -47.0), scale=(9, 3.2, 2.0), color="#B9B4AA", material="Concrete")   # what it runs into; its nose touches this at `hit`', _car_line(rest=", rolls=[(0, 0), (hit, 9), (7.5, 9.1)], spins=[(0, 0), (hit, 9), (7.5, 9.1)]", at="(3, 0, -38.2)"),
          "m = s.car_crash(hit, car, speed=62, deep=0.17, skew=0.35, fire=True)   # deep=0.08 a bump, 0.25 a wreck; skew: deeper on one side; fire=False: only steam", "",
          "# The camera: beside the road, low, the whole hit in one shot; then what became of it.", "s.handheld(0.4)", "s.shot(0, (-13.5, 1.9, -47), (2, 2.4, -36), 52)", 's.shot(hit + 1.6, (-13.8, 1.9, -46.4), (2.4, 2.8, -40), 52, 0, "linear")', "s.cut(hit + 1.65, (15.5, 4.6, -45.5), (3, 2.6, -41), 48)", 's.shot(7.5, (14.5, 4.8, -43.5), (3, 3.0, -41), 48, 0, "linear")', "s.save()", ""]
    return "\n".join(L)


def _cut(id, title, ask, low) -> str:
    way = "laser" if _has(r"lasers?|laser cutters?", low) else "torch" if _has(r"torch\w*|blow ?torch\w*|plasma\w*", low) else "thermite"
    f = found("vault|safe|armou?red door|bank door|steel door")
    L = _head(id, title, ask, 8.5, "s.vault()   # a bank's vault room for the film only", "A white-hot point eats a hole into the steel, the piece falls out and lies there with a glowing edge.")
    L += [f'door = s.model("{f}", (0, 0, -21.6), height=13, pose="closed")   # its front must look toward +Z: turn=(0, 180, 0)\nx, y, z = s.face(door)' if f else 's.prop(at=(0, 6.5, -21.6), scale=(13, 13, 1.2), color="#55595F", material="Metal")   # the steel; with their model: door = s.model("models/safe.glb", (0, 0, -21.6), height=13); x, y, z = s.face(door)\nx, y, z = 0, 6.0, -21.0',
          f'm = s.cut_open(s.mark("lit", 0.5), 5.0, (x, 6.0, z + 0.02), size=6, way="{way}"{", beam=(5.5, 4.5, -9)" if way == "laser" else ""})   # way: "thermite", "torch" or "laser"; path=[(right, up), ...] cuts any other line', 's.mark("open", m["done"]), s.mark("lies", m["lies"])', "",
          "# The camera: close to the sparks, then back for the piece that falls and what is left.", "s.handheld(0.35)", "s.shot(0, (4.2, 5.6, -10.5), (0.3, 6.2, -21), 46)", 's.shot(3.4, (3.0, 5.4, -11.2), (0.2, 6.0, -21), 46, 0, "linear")', "s.cut(3.45, (-9.5, 2.6, -6.0), (0.4, 5.0, -21), 48)", 's.shot(8.5, (-10.8, 3.0, -3.6), (0.8, 4.2, -19), 47, 0, "linear")', "s.save()", ""]
    return "\n".join(L)


def _window(id, title, ask, low) -> str:
    when = _when(low) if _when(low) != "day" else "golden"
    L = _head(id, title, ask, 4.5, f's.street("{when}", colors=("#D8CDBB", "#CFB9AC", "#A9BDB8", "#DCD0B0", "#C7D0D2"))   # for the film only; the game has its own map', "A web of cracks jumps across the pane, a blink later it comes down like a curtain.")
    L += ["# A shop front to break; in the game it is their own window.", 'for at, size, color in (((3, 0.6, -24), (13, 1.2, 1.2), "#8B857B"), ((3, 11.4, -24), (13, 1.2, 1.4), "#4A3A30"), ((-3.2, 6, -24), (0.7, 12, 1.0), "#4A3A30"), ((9.2, 6, -24), (0.7, 12, 1.0), "#4A3A30"), ((3, 6, -31), (13, 12, 1), "#C9B48C"), ((3, 2.2, -27.5), (9, 3.2, 2), "#6A4B38")):', '    s.prop(at=at, scale=size, color=color, material="Concrete")',
          'm = s.window_breaks(s.mark("smash", 1.0), (3, 6, -24), size=(12, 9.6), hit=(-1.0, 0.5))   # normal=(0, 0, 1) = the way the glass flies; hit = where it is struck, from the middle', "", "s.handheld(0.35)", "s.shot(0, (-6.5, 4.0, -8), (3, 5.2, -24), 48)", 's.shot(4.5, (-5.5, 3.2, -10), (3, 4.0, -24), 48, 0, "linear")', "s.save()", ""]
    return "\n".join(L)


def _boom(id, title, ask, low) -> str:
    kind = "grenade" if _has(r"grenades?|frag\w*", low) else "tnt" if _has(r"dynamite|tnt|c4|bombs?|rpgs?|rockets?|missiles?|airstrikes?", low) else "fuel"
    size = {"grenade": 10, "tnt": 22, "fuel": 26}[kind]
    L = _head(id, title, ask, 7, f's.street("{_when(low)}")   # for the film only; the game has its own map', "One white flash, the fire or the dust that belongs to what blows up, pieces that drag smoke, a burnt road.")
    L += ['boom = s.mark("boom", 1.0)', "at = (0, 0.5, -30)", 's.prop(at=(0, 1.6, -30), scale=(2.4, 3.2, 2.4), color="#7A2A20", material="Metal", binding=s.point("barrel", (0, 0, 0), kind="prop"))   # what blows up; their own: s.model("models/tank.glb", at, height=4, name="barrel")', 's.gone(boom, "barrel")',
          f's.real_explosion(boom, at, {size}, "{kind}")   # "fuel" burns and boils up black, "tnt" is a flash and thrown dust, "grenade" is small and sharp', "s.burning(boom + 0.4, 5.4, (0.6, 0, -30), 4)   # it goes on burning", "",
          f"s.shot(0, (-12, 3, {-30 + size * 1.25:g}), (0, 3.5, -30), 50)", f's.shot(3.6, (-13, 3.2, {-30 + size * 1.35:g}), (0, {size * 0.28:.1f}, -30), 52, 0, "ease-out")', "s.cut(4.0, (-8, 3.4, -14), (0, 2.4, -30), 46)", "s.save()", ""]
    return "\n".join(L)


def _rocket(id, title, ask, low) -> str:
    when = _when(low) if _when(low) != "day" else "golden"
    f = found("rpg|bazooka|launcher|rocket")
    L = _head(id, title, ask, 7.5, f's.street("{when}", colors=("#D8CDBB", "#CFB9AC", "#A9BDB8", "#DCD0B0", "#C7D0D2"))   # for the film only; the game has its own map', "The launcher blows out behind, the motor lights, the rocket drags its smoke down the street, and what it hits is wrecked.")
    L += [_car_line(at="(5, 0, -66)"), "muzzle = (-7.0, 5.6, -8.0)   # the mouth of the launcher, at the shoulder of whoever fires"]
    lines, own = _loaded(f, (-7.0, 5.3, -5.6), 5.0) if f else ([], "")
    L += lines
    L += ['fire = s.mark("fire", 1.0)', f'r = s.rocket(fire, muzzle, (5, 2.6, -63), speed=120, kind=None{own})   # kind="fuel" or "tnt" blows up by itself; None: the car does', 'boom = s.mark("boom", r["hit"])', 'm = s.car_explodes(boom, car, power=1.3)', 's.mark("lands", m["down"])', "",
          "# The camera: beside whoever fires, down the street with the rocket, then close to what it hit.", "s.handheld(0.45)", "s.shot(0, (-12.6, 4.8, -13.5), (-6.4, 5.6, -7.2), 40)", 's.focus(0, (-7, 5.6, -8), 0.6)', 's.shot(fire + 0.10, (-12.9, 4.7, -13.6), (-6.2, 5.6, -7.8), 47, 0, "expo-out")',
          "s.cut(fire + 0.14, (-13.0, 4.4, -22), (3.0, 4.0, -62), 50)", "s.focus(fire + 0.14, 40, 0)", 's.shot(boom + 0.5, (-13.2, 4.2, -21), (4.2, 8.0, -64), 56, 0, "ease-out")', 's.shot(boom + 2.3, (-13.4, 4.2, -20.4), (4.4, 9.0, -64), 57, 0, "linear")',
          "s.cut(boom + 2.35, (-7.4, 1.6, -58.5), (5.0, 3.6, -66), 50)", 's.shot(7.5, (-6.6, 1.8, -56.5), (5.0, 3.8, -66), 50, 0, "linear")', "s.save()", ""]
    return "\n".join(L)


def _thrown(id, title, ask, low) -> str:
    every = {"molotov": r"molotovs?", "smoke": r"smoke ?(?:grenades?|bombs?|screens?)", "flash": r"flash ?bangs?|stun ?grenades?", "frag": r"frags?|hand ?grenades?|(?<!smoke )(?<!stun )(?<!flash )grenades?"}
    kinds = [k for k in ("frag", "molotov", "smoke", "flash") if _has(every[k], low)] or ["frag"]
    long = {"frag": 5.0, "molotov": 6.5, "smoke": 7.5, "flash": 5.0}
    when = _when(low) if _when(low) != "day" else "golden"
    L = _head(id, title, ask, sum(long[k] for k in kinds), f's.street("{when}", colors=("#D8CDBB", "#CFB9AC", "#A9BDB8", "#DCD0B0", "#C7D0D2"))   # for the film only; the game has its own map', "It flies out of the hand, jumps on the asphalt, rolls, lies, and goes off.")
    t = 0.0
    for i, k in enumerate(kinds):
        z = -30 - 56 * i
        f = found({"frag": "frag|hand grenade|m67|grenade", "molotov": "molotov|bottle", "smoke": "smoke", "flash": "flash|stun"}[k])
        if f and k == "frag" and re.search(r"smoke|flash|stun|launcher", f.lower()):
            f = None
        L += [f"# {i + 1}. {k}"]
        if f:
            L.append(f's.model("{f}", (-9, 6, {z + 14}), {"height=1.5" if k == "molotov" else "height=1.0"}, name="{k}-model", foot=False{_single(f)})   # it waits in the hand')
        thing = f', thing="{k}-model"' if f else ""
        L += [f'g = s.grenade(s.mark("{k}", {round(t + 0.35, 2)}), (-9, 6, {z + 14}), (1.5, 0, {z}), "{k}"{thing})   # it gives back when it lands and goes off, and where it lies',
              "x, y, z = g['at']", f's.{"cut" if i else "shot"}({round(t, 2)}, (x - 8.5, 1.3, z + 8.5), (x - 1.2, 2.2, z), 46)   # low on the asphalt: it comes toward the lens',
              f's.focus({round(t, 2)}, (x, 0.4, z), 0.7)', "s.shot(g['goes'] - 0.05, (x - 8.2, 1.3, z + 8.2), (x - 0.6, 1.6, z), 43, 0, \"linear\")", "s.focus(g['goes'], 20, 0)",
              f's.shot(g["goes"] + 0.45, (x - {13 if k in ("smoke", "molotov") else 14.5}, 2.4, z + {14 if k in ("smoke", "molotov") else 15}), (x, 4.2, z), 50, 0, "expo-out")', f's.shot({round(t + long[k] - 0.03, 2)}, (x - 14, 2.8, z + 15), (x, 4.4, z), 50, 0, "linear")', ""]
        t += long[k]
    return "\n".join([*L, "s.save()", ""])


def _hits(id, title, ask, low) -> str:
    from .real import MADE
    made = [m for m in MADE if _has(m + "s?", low)] or ["concrete", "metal", "wood", "glass", "dirt", "water"]
    L = _head(id, title, ask, 1.5 * len(made) + 0.6, f's.street("{_when(low)}")', "Every surface answers a bullet in its own way.")
    look = {"metal": ("#6E747C", "Metal"), "wood": ("#8A6340", "Wood"), "glass": ("#9FC0CC", "Glass"), "brick": ("#8E4A36", "Brick"), "dirt": ("#6B5138", "Ground"), "sand": ("#CDB588", "Sand"), "water": ("#2C4A56", "Glass"), "asphalt": ("#3A3A3C", "Asphalt"), "plaster": ("#DAD5CA", "Concrete")}
    for i, m in enumerate(made[:6]):
        c, stuff = look.get(m, ("#BDB6A8", "Concrete"))
        x, t, flat = -40 + 16 * i, round(0.35 + 1.5 * i, 2), m in ("dirt", "sand", "water", "asphalt")
        L += [f's.prop(at=({x}, {0.5 if flat else 5}, -30), scale=(10, {1 if flat else 10}, {10 if flat else 1.2}), color="{c}", material="{stuff}")',
              f's.mark("{m}", {t})', 'for k, (dx, dy) in enumerate(((-1.2, 0.4), (0.9, 1.1), (0.2, -0.7))):', f'    s.bullet_hit({t} + 0.22 * k, ({x} + dx, {"1.02" if flat else "4.6 + dy"}, {"-29 + dy" if flat else "-29.38"}), {(0, 1, 0) if flat else (0, 0, 1)}, "{m}", 1.0)',
              f's.{"cut" if i else "shot"}({round(1.5 * i, 2)}, ({x + 3.6}, {4.4 if flat else 5.6}, -21.5), ({x}, {1.6 if flat else 4.8}, -29.4), 46)', ""]
    return "\n".join([*L, "s.save()", ""])


def _fire(id, title, ask, low) -> str:
    L = _head(id, title, ask, 7, f's.street("{_when(low) if _when(low) != "day" else "dusk"}")', "Simulated flames that never repeat side by side, black smoke that leans with the wind.")
    car = _has(CAR, low)
    L += ([_car_line(), 's.burning(0.3, 6.6, (car["binding"], car["hood"]), 5)', 's.burning(1.4, 5.5, (car["binding"], (0, 2.6, 1)), 4, smoke=0.6)'] if car else ['s.burning(0.4, 6.5, (0, 0.1, -28), 8)', 's.burning(1.0, 5.9, (5, 0.1, -31), 5, smoke=0.6)', 's.burning(1.5, 5.4, (-5, 0.1, -26), 4, smoke=0.4)'])
    L += ["", "s.shot(0, (-10, 3.2, -8), (1, 3.6, -28), 50)", 's.shot(7, (-6, 3.6, -10), (1, 4.2, -28), 48, 0, "linear")', "s.save()", ""]
    return "\n".join(L)


def _hydrant(id, title, ask, low) -> str:
    f = found("hydrant")
    L = _head(id, title, ask, 7, f's.street("{_when(low) if _when(low) != "day" else "golden"}"{CITY})   # for the film only; the game has its own map', "The cap is knocked off, a white column of water stands over the street, breaks into drops and floods the road.")
    L += [f's.model("{f}", (6, 0, -22), height=3.2{_single(f)}, name="hydrant")' if f else 's.prop(at=(6, 1.3, -22), scale=(1.1, 2.6, 1.1), color="#A32A20", material="Metal", binding=s.point("hydrant", (0, 0, 0), kind="prop"))   # with their model: s.model("models/hydrant.glb", (6, 0, -22), height=3.2)',
          'burst = s.mark("burst", 0.9)', "s.hot_sparks(burst, (6, 2.6, -22), 30, (14, 40), (0.15, 0.5), 0.08, direction=(-0.3, 1, 0.3), spread=(50, 50))", 's.debris(burst, (6, 2.9, -22), 5, (0.3, 0.8), (16, 34), 1.0, 60, (1.6, 2.4), 0.0, 0.3, colors=["#6A2018", "#3A3C40"], kind="scrap", material="Metal", spread=26)', "s.hydrant(burst, 5.8, (6, 2.5, -22), high=17)", "",
          "s.handheld(0.35)", "s.shot(0, (7.6, 1.7, -13.0), (5.6, 2.4, -22), 44)   # down the street: water is seen against the sky, not against a wall", 's.shot(burst, (7.5, 1.6, -12.6), (5.6, 2.8, -22), 44, 0, "linear")', 's.shot(burst + 0.7, (8.6, 1.4, -4.5), (4.6, 8.6, -22), 58, 0, "expo-out")', 's.shot(4.0, (7.8, 1.4, -5.2), (4.6, 8.8, -22), 57, 0, "linear")',
          "s.cut(4.05, (1.2, 1.1, -34), (5.0, 5.6, -21), 60)   # from the other side, low over the wet road", 's.shot(7, (0.2, 1.1, -35), (5.0, 5.8, -21), 58, 0, "linear")', "s.save()", ""]
    return "\n".join(L)


def _nitro(id, title, ask, low) -> str:
    L = _head(id, title, ask, 6, f's.street("{_when(low) if _when(low) != "day" else "night"}"{CITY})   # for the film only; flames show best at night', "Backfires at the line, then the nitro opens and the car is gone down the street.")
    L += [_car_line(", rolls=[(0, 0), (go, 0), (6, 34)], spins=[(0, 0), (go, 0.2), (6, 40)]", at="(0, 0, -20)").replace("car = ", 'pops, go = s.mark("backfire", 0.8), s.mark("nitro", 2.2)\ncar = ', 1),
          's.move("car", 0, [(0, (0, 0, 0)), (go, (0, 0, 0), "ease-in"), (go + 0.9, (0, 0, -9), "ease-in"), (go + 1.8, (0, 0, -46), "linear"), (6, (0, 0, -260))], turn=[(0, (0, 0, 0)), (go, (0, 0, 0)), (go + 0.35, (1.9, 0, 0), "expo-out"), (6, (1.0, 0, 0))])   # its nose lifts as it goes',
          "s.backfire(pops, car, 4)", "s.nitro(go, 3.6, car)   # color= the flame; long= how far it stands out", "lamps = s.headlights(0, 5.9, car, power=0.5)", "s.burnout(go - 0.1, 0.55, car, size=5, lamps=lamps)", "",
          "s.handheld(0.35)", "s.shot(0, (5.6, 1.5, -4.0), (0.2, 1.5, -11), 44)", 's.shot(go - 0.05, (5.2, 1.4, -4.6), (0.2, 1.5, -11.4), 42, 0, "linear")', "s.cut(go + 0.55, (9.5, 1.3, -15.0), (0, 1.3, -17.0), 50)   # it drives beside the car: the flames stay in the picture and the smoke is left behind", 's.shot(go + 0.9, (9.3, 1.3, -20.5), (0, 1.3, -22.0), 50, 0, "ease-in")', 's.shot(go + 1.75, (9.0, 1.3, -54), (0, 1.3, -56), 54, 0, "ease-in")',
          "s.cut(go + 1.8, (-7.5, 1.4, -108), (0, 1.8, -70), 46)   # it comes at the camera and tears past", 's.shot(go + 2.22, (-7.5, 1.4, -108), (0, 1.7, -112), 60, 0, "ease-in")', 's.shot(go + 2.55, (-7.5, 1.4, -108), (0, 1.7, -132), 44, 0, "ease-out")', 's.shot(6, (-7.4, 1.5, -109), (0, 2.0, -200), 26, 0, "ease-out")', "s.save()", ""]
    return "\n".join(L)


def _police(id, title, ask, low) -> str:
    L = _head(id, title, ask, 7, f's.street("{_when(low) if _when(low) != "day" else "night"}"{CITY})   # for the film only', "Red and blue take turns, sweep over road and house fronts and light up the fog that hangs in the street.")
    L += [_car_line(", color=\"#E9EDF1\"", at="(1.5, 0, -30)"), "lights = s.police_lights(0, 6.95, car)   # bar=False when the model has its own light bar", "beams = s.headlights(0, 6.9, car, power=0.6, air=0.32)", "s.fog(0, 6.95, (0, 0, -34), density=0.16, lamps=[*lights, *beams])", 's.smoke(0, 6.5, (car["binding"], car["exhaust"][0]), "exhaust", 2.4, lamps=lights)', "",
          "s.handheld(0.35)", "s.shot(0, (-8.5, 2.0, -52), (1.4, 3.0, -30), 50)", 's.shot(3.4, (-6.0, 1.8, -50), (1.4, 3.2, -30), 48, 0, "linear")', "s.cut(3.45, (7.5, 1.4, -12.5), (1.0, 3.4, -30), 46)", 's.shot(7, (6.2, 1.6, -11.0), (0.8, 3.8, -30), 48, 0, "linear")', "s.save()", ""]
    return "\n".join(L)


def _chopper(id, title, ask, low) -> str:
    f = found("heli|chopper|copter")
    L = _head(id, title, ask, 8, f's.street("{_when(low) if _when(low) != "day" else "golden"}"{CITY})   # for the film only', "It comes down between the houses, the wind of its rotor throws the dust of the street out on all sides.")
    L += [f's.helicopter("{f}", (0, 0, -40), length=30)   # its nose toward -Z: turn=(0, 180, 0) or (0, 90, 0)' if f else 's.prop(at=(0, 2.6, -40), scale=(5, 4.6, 13), color="#22262C", material="Metal", binding=s.point("heli", (0, 0, 0), kind="prop"))\ns.prop(at=(0, 3.6, -28), scale=(1.1, 1.1, 14), color="#22262C", material="Metal", binding="heli")\ns.rotor(("heli", (0, 5.6, 0)), 30)   # a stand-in: s.helicopter("models/helicopter.glb", (0, 0, -40), length=30)',
          's.move("heli", 0, [(0, (0, 21, 5)), (5.5, (0, 0.6, 0), "ease-out"), (5.9, (0, 0, 0), "ease-in-out")], turn=[(0, (-5, 0, 3)), (4.5, (2.5, 0, -1)), (5.9, (0, 0, 0))])', 'near = s.mark("near", 1.2)', "s.rotor_wash(0.2, 1.8, (0, 0, -40), 26, power=0.45)", "s.rotor_wash(near, 6.4, (0, 0, -40), 38)", 's.shake(near, 0.3, 5.5)', "",
          "s.handheld(0.5)", "s.shot(0, (-13, 2.2, -12), (0, 17, -39), 58)", 's.shot(4.2, (-13.6, 2.1, -11), (0, 6.0, -40), 56, 0, "ease-in-out")', "s.cut(4.25, (13, 1.6, -68), (0, 4.0, -40), 52)", 's.shot(8, (12, 1.8, -66), (0, 3.6, -40), 50, 0, "linear")', "s.save()", ""]
    return "\n".join(L)


def _atm(id, title, ask, low) -> str:
    f, c = found("atm|cash|till|register"), found("dynamite|tnt|c4|charge|bomb|explosive")
    L = _head(id, title, ask, 7, f's.street("{_when(low) if _when(low) != "day" else "night"}"{CITY})   # for the film only', "A charge tears the front open, the notes shoot up, brake in the air and sail down over the street.")
    L += [f'box = s.model("{f}", (12, 0, -24), height=6.4, turn=(0, -90, 0), name="atm")   # its front must look at the street (-X)' if f else 'box = s.point("atm", (12, 0, -24), kind="prop")\ns.prop(at=(0, 3.2, 0), scale=(2.6, 6.4, 2.8), color="#3E4A58", material="Metal", binding="atm")\ns.prop(at=(-1.35, 4.4, 0), scale=(0.1, 1.2, 1.7), color="#7FB4E8", glow=0.8, binding="atm")   # a stand-in: s.model("models/atm.glb", (12, 0, -24), height=6.4, name="atm")',
          "at = (10.3, 2.6, -24)   # on its front", f'charge = s.model("{c}", at, length=1.5, turn=(0, 0, 0), name="charge", foot=False)' if c else 'charge = s.point("charge", at, kind="prop")\ns.prop(at=(0, 0, 0), scale=(0.35, 0.8, 1.1), color="#B7A98A", material="Fabric", binding="charge")',
          'boom = s.mark("boom", 1.7)', "s.lit_charge(0.1, boom - 0.1, (charge, (0, 0.4, 0)), 0.8)", "s.gone(boom, charge)", 's.real_explosion(boom, at, 10, "grenade", 1.0, fires=0, dust=0.5, smoke=0.6)', "s.wreck(boom, box, burnt=[[0, 0.0], [0.1, 0.3], [1.0, 0.4]], heat=0, dent=0.7)" if f else "", "s.hot_sparks(boom, at, 90, (20, 70), (0.2, 0.9), 0.09, direction=(-1, 0.5, 0), spread=(70, 70))",
          "s.money(boom + 0.03, at, 190, 1.0)", 's.debris(boom, at, 30, (0.1, 0.45), (18, 50), 0.6, 80, (2.2, 3.4), 0.0, 0.5, colors=["#C8DDE6", "#3E4A58", "#20242A"], kind="scrap", material="Metal", direction=(-1, 0.5, 0), spread=60)', "s.burning(boom + 0.25, 4.9, (11.0, 2.4, -24), 1.6, smoke=0.8)", "",
          "s.handheld(0.35)", "s.shot(0, (3.2, 3.2, -19.5), (10.8, 3.2, -24), 40)", 's.shot(boom - 0.2, (3.8, 3.1, -20), (10.8, 3.1, -24), 38, 0, "linear")', "s.cut(boom - 0.15, (-6.0, 2.2, -13), (9.4, 4.2, -24), 50)", 's.shot(boom + 0.5, (-7.2, 2.0, -11.8), (8.0, 6.0, -24), 56, 0, "expo-out")', 's.shot(3.95, (-7.0, 2.0, -12.4), (8.0, 5.2, -24), 55, 0, "linear")',
          "s.cut(4.0, (1.6, 1.6, -15.5), (9.6, 2.6, -24), 50)   # low over the road: the notes sail down and lie there, the box burns", 's.shot(7, (2.6, 1.5, -16.6), (9.8, 2.2, -24), 47, 0, "linear")', "s.save()", ""]
    return "\n".join(L)


def _scrape(id, title, ask, low) -> str:
    L = _head(id, title, ask, 6, f's.street("{_when(low) if _when(low) != "day" else "night"}"{CITY})   # for the film only; sparks show best at night', "A car without a tyre slides past on its bare rim: a dense fan of sparks over the asphalt.")
    L += [_car_line(", spins=[(0, 0), (6, 30)]", at="(1, 0, 34)"), 'slide = s.mark("slide", 0.4)', 's.move("car", 0, [(0, (0, 0, 0), "linear"), (slide, (0, 0, -10), "linear"), (4.2, (2.2, 0, -100), "ease-out"), (5.6, (2.6, 0, -118))], turn=[(0, (0, 0, 2.2)), (2, (0, 14, 2.4)), (3.4, (0, -9, 2.2)), (4.4, (0, -26, 2.0)), (5.6, (0, -40, 1.6))])',
          'rim = (car["binding"], (car["wheels"][0][0], 0.15, car["wheels"][0][2]))   # the corner that drags', "s.scrape(slide, 4.7, rim, (0, 0.22, 1), power=1.0)", 's.scrape(slide + 0.5, 2.6, (car["binding"], (car["wheels"][0][0], 0.2, car["front"][2])), (-0.3, 0.3, 1), power=0.6)', "lamps = s.headlights(0, 5.95, car, power=0.6)", 's.skid(slide, 4.7, rim, 0.6)', "",
          "s.handheld(0.5)", "s.shot(0, (-9.5, 1.0, 50), (-1.0, 1.2, 36), 50)", 's.shot(slide, (-9.0, 0.9, 40), (-1.4, 0.9, 28), 48, 0, "linear")   # low beside the rim, as fast as the car', 's.shot(2.95, (-7.4, 0.8, -21.5), (-0.6, 0.9, -32), 46, 0, "linear")',
          "s.cut(3.0, (-8.8, 0.9, -84), (1.2, 1.4, -42), 32)   # it comes at the camera, sideways, the sparks on this side", 's.shot(4.3, (-9.2, 0.9, -84), (1.6, 1.2, -68), 48, 0, "ease-in-out")', 's.shot(6, (-8.8, 1.1, -84), (2.4, 1.3, -82), 50, 0, "ease-out")', "s.save()", ""]
    return "\n".join(L)


FIRST = {"cut": _cut, "window": _window, "crash": _crash, "station": _station, "hydrant": _hydrant, "nitro": _nitro, "police": _police, "chopper": _chopper, "atm": _atm, "scrape": _scrape, "guns": _guns, "car": _car, "door": _door, "burnout": _burnout, "boom": _boom, "rocket": _rocket, "thrown": _thrown, "hits": _hits, "fire": _fire}


def first(kind: str, id: str, title: str, ask: str) -> str:
    return FIRST[kind](id, title, ask, ask.lower())


# What `flame brief` says about the realistic side: (the words that call for it, the call, what it does)
BLOCKS = [
    (GUN, "s.gunfire(at, gun, kind, shots, rate, target=, made=)", "flash that differs every shot, its light, sparks, volumetric smoke, the empty case, tracer, kick, the hole where it lands. kind: pistol, smg, rifle, shotgun, sniper, minigun, silenced. gun = s.gun(\"models/x.glb\", where, length) or s.stand_in_gun(kind, where)"),
    (HIT + "|walls?|surfaces?|glass|windows?", "s.bullet_hit(at, where, normal, made)", "concrete, brick, metal, wood, glass, dirt, sand, asphalt, water each answer in their own way and keep the hole"),
    (rf"(?:{CAR})(?=.*(?:{BOOM}))|(?:{BOOM})(?=.*(?:{CAR}))|wreck\w*", "s.car_explodes(at, car, power, fuse=)", "fire, and THE CAR ITSELF changes: lifted, doors, hood and wheels fly, glass gone, charred, dented, burns on as a wreck"),
    (CUT, "s.cut_open(at, seconds, where, normal, size, way=)", "thermite, a cutting torch or a laser eats a line into steel: blinding point, sparks that bounce, a seam that glows and cools, the piece falls out"),
    (WINDOW, "s.window_breaks(at, where, size, normal, hit=)", "a clear pane cracks and comes down in real see-through splinters that lie on the ground; material=\"ClearGlass\" is this glass for anything else"),
    (CRASH, "s.car_crash(at, car, speed, deep=, skew=, fire=)", "the nose of the car itself crumples, the tail is thrown up, the bonnet springs open, glass, steam out of the radiator, then an engine fire if you want"),
    (DOOR, "s.door_blown(at, door, leaf=, charge=)", "the leaf breaks its bolts, flies, slams down flat and stays; s.lit_charge for the fuse, s.face(door) for the place the charge sticks"),
    (BOOM, "s.real_explosion(at, where, size, \"fuel\" | \"tnt\" | \"grenade\")", "simulated fire or thrown dust, pieces that drag smoke, dust over the ground, burnt ground"),
    (STATION, "s.station_explodes(at, station)", "pump after pump goes up, burning petrol runs over the ground to the next, then the tank under it: the roof is thrown up and comes down; s.stand_in_station() for the film. Parts of it alone: s.fire_run(at, path, seconds) a trail of petrol, s.fire_jet(at, seconds, where, high) fire out of a broken pipe"),
    (ROCKET, "s.rocket(at, frm, to, size, speed, kind)", "an RPG or missile, all of it: backblast, motor, a line of smoke down the street, the explosion where it lands; kind=None with s.car_explodes(r[\"hit\"], car) when it hits a car"),
    (THROWN, "s.grenade(at, frm, to, \"frag\" | \"molotov\" | \"smoke\" | \"flash\")", "the throw included: arc, jumps, roll, then the blast, the carpet of burning petrol, the thick cloud that hides people, or the white-out"),
    (HYDRANT, "s.hydrant(at, seconds, where, high=)", "a white column of water that breaks into drops, mist, splashes on the road, a wet place that grows"),
    (CHOPPER, "s.rotor_wash(at, seconds, where, size)", "the wind under a rotor: dust thrown out over the ground on all sides, grit, paper and leaves"),
    (NITRO, "s.nitro(at, seconds, car) and s.backfire(at, car, shots)", "blue-white flames with bright knots out of every exhaust; bangs of burning petrol that differ every time"),
    (POLICE, "s.police_lights(at, seconds, car)", "red and blue strobes that take turns, colour over road and houses; gives back lamps for s.fog and s.smoke"),
    (SCRAPE + "|sparks?", "s.scrape(at, seconds, where, way) and s.hot_sparks(at, where, count, ...)", "metal over asphalt: hairs of light as a lens sees them, a flickering light"),
    (ATM + "|money|cash", "s.money(at, where, count)", "bank notes that shoot up, brake and sail down"),
    (BURN, "s.burnout(at, seconds, car, size, lamps=)", "volumetric tyre smoke that lights up in the lamps, rubber and black marks; car = s.car(\"models/car.glb\", where, spins=, steers=)"),
    (FIRE, "s.burning(at, seconds, where, size)", "simulated flames, black smoke in the wind, embers, light that flickers"),
    (r"wreck\w*|destroy\w*|break\w*|gone|broken", "s.wreck(at, what, loose=...)", "any model of the game chars, dents and loses parts; s.gone(at, what) takes something away"),
]


def told(ask: str) -> list[str]:
    low = ask.lower()
    use = [b for b in BLOCKS if _has(b[0], low)]
    show = lambda q: [f"  {q[1]}", f"      {q[2]}"]
    return ["This is for a REALISTIC game: use Flame's realistic side, not the drawn one. No stars, rings of light, ink frames, elements or people in costumes; what a camera would see and nothing else. flame guide realistic",
            "Their words call for:"] + [x for b in use for x in show(b)] + ["Also on that side: " + "; ".join(b[1].split("(")[0] for b in BLOCKS if b not in use) + "; s.street(\"day\" | \"golden\" | \"dusk\" | \"night\") and s.vault() to film it in; s.smoke, s.fog, s.headlights, s.light_beam for the air.",
            "Real models make it: s.model, s.car and s.gun read their .glb files (Studio: File > Export). `flame model <file.glb>` lists the parts. Without a file there are s.stand_in_gun, s.stand_in_car, s.stand_in_vault_door, s.stand_in_dynamite."]


def is_real(data: dict, script: str = "") -> bool:
    return bool(re.search(r"\.(?:gunfire|bullet_hit|real_explosion|rocket|grenade|burnout|hydrant|rotor_wash|nitro|backfire|police_lights|scrape|car_explodes|door_blown|street|vault)\(", script))


def check(data: dict, moving: set[str], markers: dict, script: str, lost: list) -> list[dict]:
    """What a realistic effect needs, and whether this one has it. It counts parts; it cannot see."""
    L, T = [l for l in data["layers"] if l["kind"] not in ("camera", "path", "pose", "sound")], data["durationSeconds"]
    begin = lambda l: markers.get(l.get("startMarker"), 0.0) + l.get("offsetSeconds", 0.0)
    until = lambda l: begin(l) + (l.get("durationSeconds") or 0.5)
    row = lambda what, has, fix: {"what": what, "has": bool(has), "try": fix}
    asked = (data.get("request") or {}).get("prompt", "").lower()
    ids = [re.sub(r"(-\d+)+$", "", l["id"]) for l in L]
    cams = [l for l in data["layers"] if l["kind"] == "camera"]
    turns = sum(len(l["position"]) if isinstance(l.get("position"), list) else 1 for l in cams)
    fire = [l for l in L if l.get("asset") in moving or "fire" in str(l.get("asset", "")) or l["kind"] == "volume"]
    lights, air = [l for l in L if l["kind"] == "light"], [l for l in L if l["kind"] == "volume"]
    drawn = sorted({i for i in ids if re.match(r"ink-frame|star$|rays$|seal|halo|letters|feather|impact-frame|invert|speed-lines", i)})
    wreck = any(l["kind"] == "wreck" for l in L)
    first = min((begin(l) for l in L), default=0)
    big = max((begin(l) for l in lights), default=first)
    props = (data.get("preview") or {}).get("props") or []
    models = [p for p in props if any(a["id"] == p.get("asset") and a["recipe"] == "real-model" for a in data.get("assets", []))]
    things = re.search(rf"\b(?:{GUN}|{CAR}|{DOOR})\b", asked)
    calm = not re.search(r"\.(?:gunfire|real_explosion|car_explodes|car_crash|station_explodes|door_blown)\(", script)
    return [
        row("everything their sentence names is in the scene" + (": nothing here is \"" + '", "'.join(w for w, _ in lost) + '"' if lost else ""), not lost, "; ".join(h for _, h in lost)),
        *([] if re.search(r"\.window_breaks\(", script) and not re.search(rf"\b(?:{BOOM}|{FIRE}|smok\w*)\b", asked) else [row(f"fire and smoke are simulated and volumetric, not one picture ({len(fire)} layers, {len(air)} of real smoke)", len(fire) >= 2 and air, "s.smoke, s.burning, s.real_explosion, s.gunfire; s.fire_sheet for a card of your own")]),
        row("nothing of a cartoon in it" + (f" ({', '.join(drawn)})" if drawn else ""), not drawn, "leave out ink frames, stars, rays, rings of light and letters"),
        *([] if calm and not re.search(r"\.(?:nitro|backfire|burning|cut_open)\(", script) else [row(f"light that falls on the ground and the things round it ({len(lights)} lights)", lights or any("light" in i for i in ids), "s.light(at, seconds, where, power, reach) with every flash and fire")]),
        row("a place it happens in, not an empty floor", len(props) - len(models) >= 4 or "game" in str((data.get("preview") or {}).get("world", "")) or ".their_map(" in script, 's.street("dusk"), s.vault(), or their own map: s.their_map()'),
        *([row("the real thing is there: their own model" + ("" if models else ", now it is a stand-in of Flame"), models, 's.gun("models/x.glb", ...), s.car(...), s.model(...); fine as it is when they have none')] if things else []),
        *([row("the thing that blows up is changed for good", wreck, "s.car_explodes, s.door_blown, or s.wreck(at, what) for anything else; s.gone(at, what)")] if re.search(rf"\b(?:{BOOM}|wreck\w*|destroy\w*)\b", asked) else []),
        *([] if calm else [row(f"smoke or fire stays and drifts after it ({max((until(l) for l in air), default=0) - big:.1f} s)", max((until(l) for l in air), default=0) - big >= 0.8, "give it 1 to 3 seconds more: s.smoke, s.burning, longer Scene seconds")]),
        row(f"a camera that shows it close and shows it whole ({turns} places in {T:g} s)", turns >= max(2, T / 3.5), "s.shot from beside it, then s.cut to where it lands or to what is left"),
        *([] if calm else [row("the picture shakes with the blow", any("shake" in l["id"] or "kick" in l["id"] or l.get("shake") for l in data["layers"]), "s.shake(at, 0.4, 0.3): small for a gun, more for an explosion")]),
    ]


__all__ = ["wants", "first", "found", "told", "check", "is_real"]
