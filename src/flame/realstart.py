"""The realistic side for somebody who has never seen Flame: hears that a sentence means a game that looks like a film (guns, burnouts, cars that blow up, a vault, grenades), writes a first scene for it out of the models that
lie in the buyer's folder, and says what a realistic effect still lacks. The drawn side is in `craft`."""
from __future__ import annotations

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
# the first scenes there are, most special first: (its name, what it takes to be meant)
KINDS = [("door", (DOOR, BOOM + "|blow\\w*|breach\\w*|break\\w*|crack\\w*|open\\w*|rob\\w*")), ("car", (CAR, BOOM + "|wreck\\w*|destroy\\w*")), ("hits", (HIT,)), ("guns", (GUN,)), ("burnout", (BURN,)), ("boom", (BOOM,)), ("fire", (FIRE,))]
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
            if f.lower().endswith(".glb") and not f.startswith("stand-in") and re.search(rf"(?:^|[^a-z])(?:{words})", re.sub(r"[_\-. ]+", " ", f.lower())):
                p = (Path(at) / f).relative_to(root).as_posix()
                if best is None or len(p) < len(best):
                    best = p
        if seen > limit:
            break
    return best


def _head(id, title, ask, seconds, stage, about) -> list[str]:
    return [f'"""{title}. {about} Run `flame make {id}`, then `flame look {id}` and `flame watch {id}`."""', "from flame.kit import Scene", "", f's = Scene("{id}", "{title}", {seconds:g}, palette="ember", world="city-day",', f"          prompt={ask!r})", stage, ""]


def _when(low: str) -> str:
    return "night" if _has(r"night|dark|midnight", low) else "dusk" if _has(r"dusk|sunset|evening|golden hour", low) else "day"


SWAP = "# Stand-ins of Flame are used where no model was found: put their own .glb into the project and name it here. `flame model <file.glb>` says how large it is and what its parts are called."


WALLS = ('color="#BDB6A8", material="Concrete"', 'color="#6E747C", material="Metal"', 'color="#A9A294", material="Concrete"')


def _guns(id, title, ask, low) -> str:
    kinds = [k for k, w in KNOWN.items() if _has(w, low)]
    if _has(r"light|small", low) and _has(r"heavy|big", low) or not kinds:
        kinds = [k for k in ("pistol", "rifle", "sniper") if k in kinds or not kinds or len(kinds) < 3] if not (len(kinds) >= 3) else kinds
    kinds = kinds[:4]
    each, burst = 3.4, {"pistol": (3, 2.6), "smg": (12, 12), "rifle": (9, 9), "shotgun": (2, 1.1), "sniper": (2, 0.9), "minigun": (34, 26), "silenced": (3, 2.4)}
    L = _head(id, title, ask, each * len(kinds) + 0.8, f's.street("{_when(low) if _when(low) != "day" else "dusk"}", sun=(-0.62, 0.34, 0.36))   # for the film only; the low sun stands behind the smoke and lights what the shots land in. The game has its own map', "Every gun is seen from beside its muzzle first, then where its shots land.")
    miss = False
    for i, k in enumerate(kinds):
        z, t, (n, rate), far = -10 - 95 * i, round(0.5 + each * i, 2), burst[k], 26 if k in ("pistol", "silenced", "shotgun", "smg") else 46
        land = round(t + ((n - 1) / rate) * (0.55 if n > 4 else 1) - 0.12, 2)   # the last shots are seen where they land
        f = found({"smg": "smg|uzi|mp5", "rifle": "rifle|ak|ar15|ar 15|m4", "sniper": "sniper|m82|awp|barrett", "pistol": "pistol|handgun|glock|1911|deagle|revolver", "minigun": "minigun|m134|lmg", "silenced": "silenced|suppress"}.get(k, k))
        miss |= f is None
        L += [f"# {i + 1}. The {k}",
              (f'g = s.gun("{f}", (0, 4.4, {z}), {LONG[k]}, name="{k}")   # held at eye height, its barrel toward -Z' if f else f'g = s.stand_in_gun("{k}", (0, 4.4, {z}), name="{k}")   # with their model: g = s.gun("models/{k}.glb", (0, 4.4, {z}), {LONG[k]}, name="{k}")'),
              f's.point("wall-{i + 1}", (0.3, 4.6, {z - far}))', f's.prop(at=(0, 5, {z - far - 2}), scale=(13, 10, 4), {WALLS[i % 3]})   # something its shots land in',
              f'shots = s.gunfire(s.mark("{k}", {t}), g, "{k}", shots={n}, rate={rate}, target="wall-{i + 1}", made="{("concrete", "metal", "concrete")[i % 3]}", normal=(0, 0, 1))',
              "mx, my, mz = g[\"muzzle\"]",
              f's.{"cut" if i else "shot"}({round(each * i, 2) if i else 0}, (3.0 + 0.25 * g["length"], 4.4 + my + 0.5, {z} + mz * 0.55), (mx, 4.4 + my, {z} + mz), 48)   # beside the muzzle, close',
              f's.shot({round(land - 0.05, 2)}, (2.6 + 0.25 * g["length"], 4.4 + my + 0.35, {z} + mz * 0.7), (mx, 4.4 + my, {z} + mz), 46, 0, "linear")',
              f's.cut({land}, (3.4, 5.3, {z - far + 5.0}), (0.3, 4.6, {z - far}), 44)   # where they land',
              f's.cut({round(max(land + 0.75, t + (n - 1) / rate + 0.35), 2)}, (-2.4, 4.4 + my + 0.2, {z} + mz - 1.6), (mx, 4.4 + my, {z} + mz * 0.7), 46)   # the smoke that is left at the barrel', ""]
    if miss:
        L.insert(6, SWAP)
    return "\n".join([*L, "s.save()", ""])


def _car_line(rest="", at="(3, 0, -26)") -> str:
    f = found("cars?|sedan|coupe|suv|taxi|truck|van|police|muscle")
    return f'car = s.car("{f}", {at}{rest})' if f else f'car = s.stand_in_car(where={at}{rest})   # with their model: s.car("models/car.glb", {at})\n' + SWAP


def _car(id, title, ask, low) -> str:
    f = found("cars?|sedan|coupe|suv|taxi|truck|van|police|muscle")
    when = "day" if _has(r"\bday|noon|sunny|morning", low) else _when(low) if _when(low) != "day" else "dusk"
    one = lambda name, at, color, turn="": f's.car("{f}", {at}, name="{name}", color="{color}"{turn})' if f else f's.stand_in_car("{name}", {at}, color="{color}")'
    L = _head(id, title, ask, 10.5, f's.street("{when}", sun=(-0.75, 0.32, -0.55))   # for the film only; the game has its own map. After sunset the fire is the only warm light: "day" is flatter', "The car itself changes: it is lifted, loses its hood, doors and wheels, chars and stays there as a wreck.")
    L += ["# 1. It stands there, a small fire starts under it, and it goes up.", _car_line(at="(5, 0, -26)"), one("parked", "(13.0, 0, -4)", "#8D949B"), one("parked2", "(-13.2, 0, 6)", "#20344F", ", turn=(0, 180, 0)" if f else ""), 'boom = s.mark("boom", 1.8)',
          "m = s.car_explodes(boom, car, power=1.1, fuse=1.4)   # power=1.6 throws it higher; it gives back when it hangs highest and when it slams back", 's.mark("lands", m["down"])', "",
          "# 2. What stands near feels it: the parked cars rock on their springs, glass rains, sparks drift for seconds.", 's.rocked("parked", boom + 0.05, (5, 0, -26))', 's.rocked("parked2", boom + 0.07, (5, 0, -26))',
          's.debris(boom + 0.01, (5, 3.6, -26), 80, size=(0.07, 0.24), speed=(22, 62), up=0.45, colors=["#CFE4E6", "#9FC0C4", "#E8F2F0"], material="Glass", kind="splinter", life=(1.6, 3.2), radius=2.6)',
          "s.embers(boom + 0.9, 7.5, (4, 2, -26), rate=30, box=(26, 3, 26), size=0.15, rise=4)", "",
          "# 3. The camera: somebody across the road, low; then from behind it, against the last light; then what became of the car.", "s.handheld(0.4)", "s.shot(0, (-6.5, 1.8, -46), (5.5, 2.8, -25), 40)", 's.shot(boom - 0.05, (-7, 1.7, -47.5), (5.5, 3.6, -25), 46, 0, "ease-in-out")',
          's.shot(boom + 0.4, (-8, 1.6, -50.5), (5.5, 6.6, -25), 54, 0, "expo-out")', 's.shot(4.1, (-9, 1.6, -52.5), (5.5, 7.6, -25), 55, 0, "linear")', "s.cut(4.15, (-5.6, 1.6, 6.5), (4.7, 6.0, -24), 50)", 's.shot(6.6, (-4.6, 1.8, 4.5), (4.7, 6.2, -24), 50, 0, "linear")',
          "s.cut(6.65, (-6.8, 2.1, -40.5), (5, 2.7, -25.5), 44)", 's.shot(10.5, (-1.8, 3.6, -43.5), (5, 2.4, -26), 41, 0, "ease-in-out")', "s.save()", ""]
    return "\n".join(L)


def _door(id, title, ask, low) -> str:
    f, c = found("vault|safe|armou?red door|bank door|steel door|gate"), found("dynamite|tnt|c4|charge|bomb|explosive")
    L = _head(id, title, ask, 9, "s.vault(hole=(11, 11))   # a bank's vault room for the film only; hole = the opening in its back wall, as wide and high as the leaf", "The door itself is torn out, flies, falls flat and stays there.")
    if not (f and c):
        L.append(SWAP)
    L += [f'door = s.model("{f}", (0, 0, -22.6), height=13)   # its front must look toward +Z: turn=(0, 180, 0). Modelled open? pose=<second of its own animation>' if f else 'door = s.stand_in_vault_door((0, 0, -22.2), 13)   # with their model: door = s.model("models/vault.glb", (0, 0, -22.6), height=13)',
          (f'spot = s.face(door, out=0.35)\ncharge = s.model("{c}", spot, length=2.6, turn=(90, 0, 0), name="charge", foot=False)\nfuse = (charge, (1.3, 0.2, 0.2))' if c else "charge, fuse = s.stand_in_dynamite(s.face(door, out=0.6), turn=(0, 0, 90))   # s.face(door, \"handle\") = the front of one of its parts"),
          'boom = s.mark("boom", 2.0)', "s.lit_charge(0.1, boom - 0.1, fuse)",
          'm = s.door_blown(boom, door, charge=charge)   # leaf=("door", "hinge") = words the names of the parts that fly are made of; `flame model <file>` lists them' if f else "m = s.door_blown(boom, door, charge=charge)   # it knows which part is the leaf", 's.mark("lands", m["down"])', "",
          "# The camera: the burning fuse close, then from the side of the room, never in the way of the door.", "s.shot(0, (3.4, 7.2, -13.5), (0.2, 6.3, -20.5), 44)", 's.shot(1.45, (2.6, 6.9, -15), (0.2, 6.3, -20.5), 42, 0, "linear")', "s.cut(1.5, (15, 7.2, 13), (0.6, 4.6, -15), 52)", 's.shot(9, (12.5, 6.6, 8), (0.4, 4.6, -18), 50, 0, "ease-in-out")', "s.save()", ""]
    return "\n".join(L)


def _burnout(id, title, ask, low) -> str:
    keys = ", rolls=[(0, 0), (launch, 0.3), (9, 20)], spins=[(0, 0), (spin, 0.1), (9, 60)]"
    line = _car_line(keys).replace("(3, 0, -26)", "(0, 0, -24)")
    if "s.car(\"" in line.split("#")[0]:
        line = line.replace("spins=[(0, 0), (spin, 0.1), (9, 60)]", "spins=[(0, 0), (spin, 0.1), (9, 60)], steers=[(0, 0), (1.6, -14), (2.6, 16), (3.8, -16), (launch, 0)]")
    L = _head(id, title, ask, 9, f's.street("{_when(low) if _when(low) != "day" else "dusk"}")   # for the film only; a low sun and lamps show the smoke best', "The rear wheels spin, thick volumetric smoke swallows the car, it breaks out of it.")
    L += ['spin, launch = s.mark("spin", 0.8), s.mark("launch", 5.0)', line,
          's.move("car", 0, [(0, (0, 0, 0)), (spin, (0, 0, 0)), (launch, (0.6, 0, -4)), (6.2, (0.2, 0, -26), "ease-in"), (9.0, (0, 0, -120), "linear")],',
          "       turn=[(0, (0, 0, 0)), (spin, (1.0, 0, 0)), (1.6, (1.0, 7, 0)), (2.6, (1.0, -9, 0)), (3.8, (1.0, 10, 0)), (launch, (1.4, 0, 0)), (6.5, (0.3, 0, 0))])   # it squats, wags its tail, goes",
          "lamps = s.headlights(0, 8.9, car, reach=60, power=0.55)", 'red = s.lamp((car["binding"], car["tail"]), (0, 0.05, 1), None, "#FF2A14", 0.9, 22, 150)   # the tail lights colour the smoke',
          "s.burnout(spin, launch - spin + 1.2, car, size=15, lamps=[*lamps, red])", 's.smoke(0.0, spin + 0.5, (car["binding"], car["exhaust"][1]), "exhaust", 2.0)', "",
          "s.shot(0, (6.2, 1.8, -13.5), (1.5, 1.8, -20), 50)   # low, at the wheel that spins", 's.shot(2.3, (7.4, 2.0, -11.5), (1.2, 2.2, -20), 52, 0, "linear")', "s.cut(2.4, (-13, 4.4, -40), (0, 3.0, -22), 52)", 's.shot(4.75, (-9, 3.6, -43), (0, 3.0, -23), 52, 0, "linear")', "s.cut(4.8, (9, 3.0, -52), (0, 3, -30), 50)   # it comes out of its own smoke", 's.shot(9, (8, 3.4, -60), (0, 3, -110), 52, 0, "ease-in-out")', "s.save()", ""]
    return "\n".join(L)


def _boom(id, title, ask, low) -> str:
    kind = "grenade" if _has(r"grenades?|frag\w*", low) else "tnt" if _has(r"dynamite|tnt|c4|bombs?|rpgs?|rockets?|missiles?|airstrikes?", low) else "fuel"
    size = {"grenade": 10, "tnt": 22, "fuel": 26}[kind]
    L = _head(id, title, ask, 7, f's.street("{_when(low)}")   # for the film only; the game has its own map', "One white flash, the fire or the dust that belongs to what blows up, pieces that drag smoke, a burnt road.")
    L += ['boom = s.mark("boom", 1.0)', "at = (0, 0.5, -30)", 's.prop(at=(0, 1.6, -30), scale=(2.4, 3.2, 2.4), color="#7A2A20", material="Metal", binding=s.point("barrel", (0, 0, 0), kind="prop"))   # what blows up; their own: s.model("models/tank.glb", at, height=4, name="barrel")', 's.gone(boom, "barrel")',
          f's.real_explosion(boom, at, {size}, "{kind}")   # "fuel" burns and boils up black, "tnt" is a flash and thrown dust, "grenade" is small and sharp', "s.burning(boom + 0.4, 5.4, (0.6, 0, -30), 4)   # it goes on burning", "",
          f"s.shot(0, (-12, 3, {-30 + size * 1.25:g}), (0, 3.5, -30), 50)", f's.shot(3.6, (-13, 3.2, {-30 + size * 1.35:g}), (0, {size * 0.28:.1f}, -30), 52, 0, "ease-out")', "s.cut(4.0, (-8, 3.4, -14), (0, 2.4, -30), 46)", "s.save()", ""]
    return "\n".join(L)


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


FIRST = {"guns": _guns, "car": _car, "door": _door, "burnout": _burnout, "boom": _boom, "hits": _hits, "fire": _fire}


def first(kind: str, id: str, title: str, ask: str) -> str:
    return FIRST[kind](id, title, ask, ask.lower())


# What `flame brief` says about the realistic side: (the words that call for it, the call, what it does)
BLOCKS = [
    (GUN, "s.gunfire(at, gun, kind, shots, rate, target=, made=)", "flash that differs every shot, its light, sparks, volumetric smoke, the empty case, tracer, kick, the hole where it lands. kind: pistol, smg, rifle, shotgun, sniper, minigun, silenced. gun = s.gun(\"models/x.glb\", where, length) or s.stand_in_gun(kind, where)"),
    (HIT + "|walls?|surfaces?|glass|windows?", "s.bullet_hit(at, where, normal, made)", "concrete, brick, metal, wood, glass, dirt, sand, asphalt, water each answer in their own way and keep the hole"),
    (rf"(?:{CAR})(?=.*(?:{BOOM}))|(?:{BOOM})(?=.*(?:{CAR}))|wreck\w*", "s.car_explodes(at, car, power, fuse=)", "fire, and THE CAR ITSELF changes: lifted, doors, hood and wheels fly, glass gone, charred, dented, burns on as a wreck"),
    (DOOR, "s.door_blown(at, door, leaf=, charge=)", "the leaf breaks its bolts, flies, slams down flat and stays; s.lit_charge for the fuse, s.face(door) for the place the charge sticks"),
    (BOOM, "s.real_explosion(at, where, size, \"fuel\" | \"tnt\" | \"grenade\")", "simulated fire or thrown dust, pieces that drag smoke, dust over the ground, burnt ground"),
    (BURN, "s.burnout(at, seconds, car, size, lamps=)", "volumetric tyre smoke that lights up in the lamps, rubber and black marks; car = s.car(\"models/car.glb\", where, spins=, steers=)"),
    (FIRE, "s.burning(at, seconds, where, size)", "simulated flames, black smoke in the wind, embers, light that flickers"),
    (r"wreck\w*|destroy\w*|break\w*|gone|broken", "s.wreck(at, what, loose=...)", "any model of the game chars, dents and loses parts; s.gone(at, what) takes something away"),
]


def told(ask: str) -> list[str]:
    low = ask.lower()
    use = [b for b in BLOCKS if _has(b[0], low)]
    show = lambda q: [f"  {q[1]}", f"      {q[2]}"]
    return ["This is for a REALISTIC game: use Flame's realistic side, not the drawn one. No stars, rings of light, ink frames, elements or people in costumes; what a camera would see and nothing else. flame guide realistic",
            "Their words call for:"] + [x for b in use for x in show(b)] + ["Also on that side: " + "; ".join(b[1].split("(")[0] for b in BLOCKS if b not in use) + "; s.street(\"day\" | \"dusk\" | \"night\") and s.vault() to film it in; s.smoke, s.fog, s.headlights, s.light_beam for the air.",
            "Real models make it: s.model, s.car and s.gun read their .glb files (Studio: File > Export). `flame model <file.glb>` lists the parts. Without a file there are s.stand_in_gun, s.stand_in_car, s.stand_in_vault_door, s.stand_in_dynamite."]


def is_real(data: dict, script: str = "") -> bool:
    return bool(re.search(r"\.(?:gunfire|bullet_hit|real_explosion|car_explodes|door_blown|street|vault)\(", script))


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
    calm = not re.search(r"\.(?:gunfire|real_explosion|car_explodes|door_blown)\(", script)
    return [
        row("everything their sentence names is in the scene" + (": nothing here is \"" + '", "'.join(w for w, _ in lost) + '"' if lost else ""), not lost, "; ".join(h for _, h in lost)),
        row(f"fire and smoke are simulated and volumetric, not one picture ({len(fire)} layers, {len(air)} of real smoke)", len(fire) >= 2 and air, "s.smoke, s.burning, s.real_explosion, s.gunfire; s.fire_sheet for a card of your own"),
        row("nothing of a cartoon in it" + (f" ({', '.join(drawn)})" if drawn else ""), not drawn, "leave out ink frames, stars, rays, rings of light and letters"),
        row(f"light that falls on the ground and the things round it ({len(lights)} lights)", lights or any("light" in i for i in ids), "s.light(at, seconds, where, power, reach) with every flash and fire"),
        row("a place it happens in, not an empty floor", len(props) - len(models) >= 4 or "game" in str((data.get("preview") or {}).get("world", "")) or ".their_map(" in script, 's.street("dusk"), s.vault(), or their own map: s.their_map()'),
        *([row("the real thing is there: their own model" + ("" if models else ", now it is a stand-in of Flame"), models, 's.gun("models/x.glb", ...), s.car(...), s.model(...); fine as it is when they have none')] if things else []),
        *([row("the thing that blows up is changed for good", wreck, "s.car_explodes, s.door_blown, or s.wreck(at, what) for anything else; s.gone(at, what)")] if re.search(rf"\b(?:{BOOM}|wreck\w*|destroy\w*)\b", asked) else []),
        row(f"smoke or fire stays and drifts after it ({max((until(l) for l in air), default=0) - big:.1f} s)", max((until(l) for l in air), default=0) - big >= 0.8, "give it 1 to 3 seconds more: s.smoke, s.burning, longer Scene seconds"),
        row(f"a camera that shows it close and shows it whole ({turns} places in {T:g} s)", turns >= max(2, T / 3.5), "s.shot from beside it, then s.cut to where it lands or to what is left"),
        *([] if calm else [row("the picture shakes with the blow", any("shake" in l["id"] or "kick" in l["id"] or l.get("shake") for l in data["layers"]), "s.shake(at, 0.4, 0.3): small for a gun, more for an explosion")]),
    ]


__all__ = ["wants", "first", "found", "told", "check", "is_real"]
