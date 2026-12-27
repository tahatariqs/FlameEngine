"""What a game needs beyond single sounds: footsteps for every floor, engines, places, menus. Each one is an ordinary recipe, built here."""
from __future__ import annotations

import math

from .core import FlameError
from .kit import Sound
from .places import BUTTONS, PLACES
from .sources import MATERIALS

GROUPS = {  # level, who gives way to whom (5 leads), dB it steps back when a leader sounds, how many at once, and how loud its loudest moment is meant to be
    "Combat": (1.0, 5, 0, 10, -15), "Abilities": (1.0, 4, 3, 8, -17), "Cinematic": (1.0, 5, 0, 3, -14), "Dialogue": (1.0, 5, 0, 4, -18), "Destruction": (1.0, 3, 4, 8, -18), "Vehicles": (1.0, 3, 4, 8, -21),
    "Interface": (1.0, 4, 0, 6, -25), "Footsteps": (1.0, 2, 6, 8, -28), "Environment": (1.0, 1, 8, 8, -29), "Music": (1.0, 1, 7, 6, -23)}
OF_BUS = {"impacts": "Combat", "weapons": "Combat", "creatures": "Combat", "movement": "Combat", "abilities": "Abilities", "voices": "Dialogue", "destruction": "Destruction", "water": "Environment", "ambience": "Environment",
          "footsteps": "Footsteps", "vehicles": "Vehicles", "interface": "Interface", "music": "Music"}
REVERB = {"cave": "Cave", "dungeon": "StoneCorridor", "hospital": "Hallway", "city": "City", "factory": "Hangar", "room": "LivingRoom", "field": "Plain", "forest": "Forest", "night": "Forest", "underwater": "UnderWater", "volcano": "Mountains", "magic": "Cave", "space": "Arena"}
SPACE = {"cave": "cave", "dungeon": "tunnel", "hospital": "corridor", "city": "outdoor", "factory": "hall", "room": "room", "underwater": "underwater", "space": "void", "magic": "hall", "forest": "forest", "night": "forest"}
SURFACES = {  # action: seconds, how it is made
    "step": 0.45, "land": 0.6, "jump": 0.45, "hit": 1.0, "drop": 1.3, "break": 1.8, "slide": 4.0, "drag": 5.0, "roll": 5.0}
FLOORS = [m for m in MATERIALS if m not in ("steel", "bell", "armor", "bamboo", "bone", "flesh", "crystal")] + ["water", "gravel", "leaves"]
BRITTLE = {"glass", "crystal", "ice", "bone", "stone", "concrete", "wood", "metal", "plastic"}


def surface(what: str, material: str, size: float = 1.0) -> dict:
    """One action on one material, for a person-sized thing unless size says otherwise."""
    if what not in SURFACES:
        raise FlameError(f"There is no surface sound '{what}'.", "unknown-surface", f"materials.{material}", "It can be: " + ", ".join(SURFACES))
    if material not in FLOORS and material not in MATERIALS:
        raise FlameError(f"There is no material '{material}'.", "unknown-material", "materials", "Known: " + ", ".join(FLOORS))
    solid = {"water": "mud", "gravel": "stone", "leaves": "grass"}.get(material, material)
    loop = what in ("slide", "drag", "roll")
    s = Sound(f"{what}-{material}", SURFACES[what] * (1 if loop or size <= 2 else (size / 2) ** 0.3), space="outdoor" if not loop else "none", loop=loop, about=f"{what} on {material}")
    soft = material in ("grass", "leaves", "snow", "mud", "sand", "dirt", "cloth", "water")
    if what == "step":
        s.layer("foot", "step", 0.01, 0.42, -3, bus="footsteps", why="heel and ball", material=material, size=size)
        if soft:
            s.layer("brush", "cloth", 0.0, 0.3, -17, bus="footsteps", why="the foot brushes through it", size=0.6, speed=2, bright=0.4)
    elif what == "land":
        s.layer("feet", "step", 0.01, 0.55, -2, bus="footsteps", why="both feet", material=material, size=size * 1.7, speed=2)
        s.layer("weight", "sub", 0.01, 0.4, -9, bus="footsteps", why="knees taking it", size=size)
        s.layer("cloth", "cloth", 0.0, 0.35, -15, bus="footsteps", why="clothes catching up", size=size, speed=2)
    elif what == "jump":
        s.layer("push", "step", 0.01, 0.3, -6, bus="footsteps", why="pushing off", material=material, size=size * 0.9, speed=2.4)
        s.layer("air", "whoosh", 0.03, 0.35, -11, bus="footsteps", why="leaving the ground", size=0.8, speed=1.8)
    elif what == "hit":
        if material == "water":
            s.splash(0.02, size=1.2 * size)
        else:
            s.layer("contact", "strike", 0.01, 0.9, 0, bus="impacts", why="what it is made of", material=solid, size=size, hard=0.75)
            s.layer("snap", "crack", 0.01, 0.15, -9, bus="impacts", why="the first instant", size=0.6 * size, bright=0.75 if not soft else 0.35)
            s.layer("body", "punch", 0.01, 0.3, -7, bus="impacts", why="how hard", size=size, power=0.7)
            s.layer("bits", "rubble", 0.05, 0.6, -15 if not soft else -11, bus="destruction", why="what comes loose", material=solid if solid in ("stone", "concrete", "wood", "ice", "glass", "metal") else "dirt", size=0.3 * size, rate=[[0, 40], [0.5, 2]])
    elif what == "drop":
        t = 0.01
        for i, g in enumerate((0, -5, -10, -15, -20)):  # it bounces lower and quicker each time
            s.layer(f"bounce-{i + 1}", "strike", t, 0.7, g, bus="impacts", why="the fall" if not i else "a bounce", material=solid, size=size * 0.7, hard=0.8 - 0.1 * i)
            t += 0.26 * 0.62 ** i * size ** 0.3 * (0.5 if soft else 1)
            if soft and i:
                break
    elif what == "break":
        if solid not in BRITTLE:
            s.layer("give", "tear" if solid == "cloth" else "rubble", 0.01, 1.2, 0, bus="destruction", why="it comes apart", **({"material": "cloth"} if solid == "cloth" else {"material": solid, "size": size}))
        else:
            s.shatter(0.02, solid, size=1.6 * size)
    elif what == "slide":
        s.layer("face", "scrape", 0, s.seconds, -3, bus="impacts", why="surface against surface", material=solid, size=size * 0.8, speed=1.6, rough=0.45)
        s.layer("grit", "hiss", 0, s.seconds, -15, bus="impacts", why="dust under it")
    elif what == "drag":
        s.layer("face", "scrape", 0, s.seconds, -3, bus="impacts", why="something heavy pulled along", material=solid, size=size * 2.5, speed=0.6, rough=0.8)
        s.layer("weight", "rumble", 0, s.seconds, -11, bus="impacts", why="its weight", size=size * 1.5, rough=0.6)
    elif what == "roll":
        s.layer("ball", "roll", 0, s.seconds, -2, bus="impacts", why="over and over", material=solid, size=size * 1.6, speed=1.2)
    return s.d


PARTS = {"wind": True, "road": True, "skid": True, "shift": True, "start": True, "backfire": None, "nitro": False}  # what an engine brings besides its loops, and whether it does unless told otherwise
ENGINE = {"idle", "redline", "cylinders", "size", "rough", "turbo", "gears", "fast", "seed", "rpm", "pull", "coast", "lead", *PARTS}


def engine(name: str, o: dict) -> tuple[list[tuple[str, dict]], dict]:
    """Steady loops of one engine at several speeds, pulling and coasting; the game blends the two nearest. Any part may be the ID of a
    sound of your own instead: {"skid": "my-skid"}, or the engine itself: {"rpm": [900, 3000, 7000], "pull": ["a", "b", "c"], "coast": [...]}."""
    where = f"engines.{name}"
    if odd := sorted(set(o) - ENGINE):
        raise FlameError(f"The engine '{name}' has no setting called {', '.join(odd)}.", "unknown-setting", where, "It can have: " + ", ".join(sorted(ENGINE)))
    idle, red, turbo = float(o.get("idle", 900)), float(o.get("redline", 6500)), float(o.get("turbo") or 0)
    if not 60 <= idle < red <= 20000:
        raise FlameError(f"The engine '{name}' cannot idle at {idle:g} and end at {red:g}.", "engine", where, "Give idle and redline in turns a minute, idle first.")
    make = {"cylinders": int(o.get("cylinders", 4)), "size": float(o.get("size", 1)), "rough": float(o.get("rough", 0.6))}
    lead = {"lead": bool(o.get("lead", False))}  # a real supercar in front: a V10 for 5, 10 or 12 cylinders, else a V8
    out, d = [], {"rpm": [], "pull": [], "coast": [], "gears": int(o.get("gears", 5)), "fast": float(o.get("fast", 120))}
    if o.get("pull"):
        d |= {"rpm": [float(r) for r in o.get("rpm") or []], "pull": list(o["pull"]), "coast": list(o.get("coast") or o["pull"])}
        if not len(d["rpm"]) == len(d["pull"]) == len(d["coast"]) or d["rpm"] != sorted(set(d["rpm"])) or len(d["rpm"]) < 2:
            raise FlameError(f"The engine '{name}' needs one speed for each of its loops, slowest first.", "engine", where, 'For example "rpm": [900, 2500, 7000], "pull": ["car-1", "car-2", "car-3"], "coast": ["calm-1", "calm-2", "calm-3"].')
    else:
        n = max(3, math.ceil(math.log(red / idle) / math.log(1.6)) + 1)
        d["rpm"] = [round(idle * (red / idle) ** (i / (n - 1))) for i in range(n)]
        for i, r in enumerate(d["rpm"]):
            turn = 120 / r  # every cylinder has fired once
            for kind, load in (("pull", 1.0), ("coast", 0.08)):
                q = f"{name}-{kind}-{i + 1}"
                s = Sound(q, round(turn * round(2.6 / turn), 5), space="none", loop=True, seed=int(o.get("seed", 7)), about=f"{name} at {r} turns a minute, {'pulling' if load > 0.5 else 'coasting'}")
                s.engine(0, s.seconds, rpm=r, load=load, turbo=turbo if load > 0.5 else 0, top=red, **make, **lead)
                out.append((q, s.d))
                d[kind].append(q)
    for part, usual in PARTS.items():
        on = o.get(part, turbo > 0 or lead["lead"] if usual is None else usual)
        if not on:
            continue
        if isinstance(on, str):
            d[part] = on
            continue
        q, loop = f"{name}-{part}", part in ("wind", "road", "skid")
        s = Sound(q, {"shift": 0.7, "start": 3.2, "backfire": 0.8, "nitro": 1.6}.get(part, 5.0), space="none", loop=loop, about=f"{name}: {part}")
        if part == "wind":
            s.layer("air", "wind", 0, 5, -4, bus="vehicles", why="air over the body", speed=2.2, gust=0.25, howl=0.12, bright=0.7)
        elif part == "road":
            s.layer("tyres", "rumble", 0, 5, -5, bus="vehicles", why="tyres on the road", size=1.0, rough=0.8, rate=9)
            s.layer("grain", "hiss", 0, 5, -12, bus="vehicles", why="the grain of the road")
        elif part == "skid":
            s.skid(0, 5, size=make["size"], **lead)
        elif part == "shift":
            s.gear_change(0.01, turbo=turbo, size=make["size"], **lead)
        elif part == "start":
            s.start_engine(0.01, idle=idle, turbo=turbo, seconds=3.1, cylinders=make["cylinders"], size=make["size"], **lead)
        elif part == "backfire":
            s.crackle(0.01, 0.75, 1.3, size=make["size"]) if lead["lead"] else s.backfire(0.01, 3, size=make["size"])
        else:
            s.nitro(0.22, 1.35, size=make["size"])
            roar = Sound(f"{q}-loop", 3.0, space="none", loop=True, about=f"{name}: nitro, held")
            roar.nitro(0, 3.0, size=make["size"])
            roar.d["layers"] = [{**l, "at": 0} for l in roar.d["layers"] if l["name"].split("/")[1] in ("flame", "rush", "howl")]
            for l in roar.d["layers"]:  # the climb is over; this is what it climbs to
                l["params"] = {k: v[-1][1] if isinstance(v, list) else v for k, v in l["params"].items()}
                l["chain"] = [{k: v[-1][1] if isinstance(v, list) else v for k, v in c.items()} for c in l["chain"]]
            roar.d["moments"] = []
            out.append((f"{q}-loop", roar.d))
            d["nitroLoop"] = f"{q}-loop"
        out.append((q, s.d))
        d[part] = q
    return out, d


def zone(name: str, o: dict, taken: set) -> tuple[list[tuple[str, dict, dict]], dict]:
    """A place as a loop that never ends and small things that happen around you at uneven times, never the same way twice."""
    out: list = []
    d = {"volume": float(o.get("volume", 1))}
    place = o.get("place")
    if place:
        if place not in PLACES:
            raise FlameError(f"There is no place called '{place}'.", "unknown-place", f"zones.{name}.place", "Places: " + ", ".join(PLACES))

        def bed(p, q):
            secs = float(o.get("seconds", 24))
            s = Sound(q, secs, space=SPACE.get(p, "outdoor"), loop=True, about=f"The air of a {p}, without end")
            s.ambience(p, 0, secs)
            events = {n for v in s.now_and_then.values() for t in v["takes"] for n in t}
            s.d["layers"] = [{k: v for k, v in l.items() if k != "fade"} for l in s.d["layers"] if l["name"] not in events]
            return s.d

        def things(p, only):
            every = max([1.0])
            s = Sound(f"{name}-{p}-things", 600, space=SPACE.get(p, "outdoor"))
            s.ambience(p, 0, 120)
            by = {l["name"]: l for l in s.d["layers"]}
            got = []
            for what, v in s.now_and_then.items():
                ids = []
                for i, t in enumerate(v["takes"][:int(o.get("takes", 4))]):
                    ls = [dict(by[n]) for n in t]
                    first = min(float(l.get("at", 0)) for l in ls)
                    for l in ls:
                        l["at"] = round(float(l.get("at", 0)) - first + 0.02, 3)
                        l.pop("pan", None)
                        l.pop("loop", None)
                    r = Sound(f"{name}-{what}-{i + 1}", max(l["at"] + l["seconds"] for l in ls) + 0.9, space=SPACE.get(p, "outdoor"), about=ls[0].get("why", what))
                    r.d["layers"] = ls
                    ids.append(r.d)
                loud = max(l.get("gain", -20) if not isinstance(l.get("gain"), list) else -20 for l in ids[0]["layers"])
                got.append({"sound": f"{name}-{what}", "every": round(max(every, float(v["every"])), 1), "near": 14, "far": 60} | only)
                out.append((f"{name}-{what}", ids, {"group": "Environment", "far": 160, "level": round((loud + 23) * 0.5, 1)}))
            return got
        out.append((f"{name}-bed", [bed(place, f"{name}-bed")], {"group": "Environment", "flat": True, "loop": True}))
        d["bed"] = f"{name}-bed"
        night = o.get("night", "night" if place in ("forest", "field") else None)
        d["events"] = things(place, {"day": True} if night else {})
        if night:
            if night not in PLACES:
                raise FlameError(f"There is no place called '{night}'.", "unknown-place", f"zones.{name}.night", "Places: " + ", ".join(PLACES) + ", or false for the same air day and night")
            out.append((f"{name}-night", [bed(night, f"{name}-night")], {"group": "Environment", "flat": True, "loop": True}))
            d["night"] = f"{name}-night"
            if night != place:
                d["events"] += things(night, {"night": True})
        d["underwater"] = bool(o.get("underwater", place == "underwater")) or None
        d["reverb"] = o.get("reverb", REVERB.get(place))
    elif o.get("sound"):
        if o["sound"] not in taken:
            raise FlameError(f"The zone '{name}' wants the sound '{o['sound']}', which is not packed.", "not-found", f"zones.{name}.sound", "Add it to sounds in game.json.")
        d |= {"bed": o["sound"], "reverb": o.get("reverb"), "underwater": o.get("underwater")}
    else:
        raise FlameError(f"The zone '{name}' has no place and no sound.", "zone", f"zones.{name}", 'Give "place": "forest", or "sound": "<your sound id>".')
    for e in o.get("events") or []:
        if e.get("sound") not in taken:
            raise FlameError(f"The zone '{name}' wants the sound '{e.get('sound')}', which is not packed.", "not-found", f"zones.{name}.events", "Add it to sounds in game.json.")
        d.setdefault("events", []).append({"every": 8} | e)
    return out, {k: v for k, v in d.items() if v is not None}


def menu(kind: str, pitch: float = 1.0) -> dict:
    if kind not in BUTTONS:
        raise FlameError(f"There is no menu sound '{kind}'.", "unknown-button", "interface.kinds", "Kinds: " + ", ".join(BUTTONS))
    parts = BUTTONS[kind]
    first = -min(0.0, min(p[2] for p in parts))
    s = Sound(f"ui-{kind}", round(max(p[2] + p[3] for p in parts) + first + 0.05, 3), space="none", about=f"Menu: {kind}")
    s.button(first, kind, pitch)
    return s.d
