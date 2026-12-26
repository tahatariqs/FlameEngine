"""The air of places, and the voice of interfaces. A place is a quiet bed plus things that happen in it now and then, at uneven times and
from different sides, with room left for silence: a place that never stops talking is not believable."""
from __future__ import annotations

import numpy as np

from .core import digest


def _now_and_then(s, w, secs, every, name, make, first=1.0):
    """Calls make(i, seconds, side) at uneven intervals of about `every` seconds."""
    rng = np.random.default_rng(int(digest(s.d["id"], s.d["seed"], name)[:8], 16))
    t, i = first * rng.uniform(0.5, 1.3), 1
    log = s.now_and_then.setdefault(name, {"every": every, "takes": []})  # a game plays these at its own uneven times
    while t < secs - 0.3:
        have = len(s.d["layers"])
        make(i, float(round(t, 3)), float(round(rng.uniform(-0.85, 0.85), 2)), rng)
        log["takes"].append([l["name"] for l in s.d["layers"][have:]])
        t += every * rng.uniform(0.55, 1.6)
        i += 1


def _bed(add, secs, part, source, g, why, **kw):
    f = min(1.0, secs * 0.2)
    add(part, source, 0, secs, g, why, fade=(f, f), loop=secs > 9, **kw)


def _real(s, add, secs, of, g, why, **kw):
    f = min(1.0, secs * 0.2)
    s._real(add, of, 0, secs, g, why, f"real-{of}", fade=(f, f), loop=secs > 9, **kw)


def forest(s, add, w, secs):
    _bed(add, secs, "leaves", "wind", -20, "wind in the leaves", speed=0.7, howl=0.03, bright=0.9)
    _bed(add, secs, "birds", "birds", -17, "small birds, different sides", rate=0.7)
    _now_and_then(s, w, secs, 5, "twig", lambda i, t, p, r: add(f"twig-{i}", "fracture", t, 0.25, -26, "a twig", material="wood", size=0.4, rate=14, rough=0, pan_=p))
    _now_and_then(s, w, secs, 7, "wing", lambda i, t, p, r: add(f"wing-{i}", "flap", t, 0.6, -27, "something small takes off", size=0.4, rate=11, pan_=p), 3)


def night(s, add, w, secs):
    _bed(add, secs, "air", "wind", -25, "cool still air", speed=0.4, howl=0.1, bright=0.3)
    _real(s, add, secs, "night", -13, "a real night outdoors", take=1)
    _bed(add, secs, "crickets", "crickets", -19, "crickets near and far", count=7)
    _now_and_then(s, w, secs, 8, "owl", lambda i, t, p, r: add(f"owl-{i}", "screech", t, 0.6, -25, "far away", size=3, pitch=420, rough=0.05, turn=0.1, pan_=p, send=0.8), 3)


def ocean(s, add, w, secs):
    _bed(add, secs, "waves", "waves", -10, "long swells", size=2.2, rate=0.16)
    _bed(add, secs, "wind", "wind", -20, "air over open water", speed=1.4, howl=0.1)
    _bed(add, secs, "lap", "stream", -25, "water close by", size=0.6)


def beach(s, add, w, secs):
    _bed(add, secs, "waves", "waves", -9, "waves breaking and hissing back over sand", size=1.2, foam=0.9)
    _bed(add, secs, "wind", "wind", -24, "a light breeze", speed=0.7, howl=0)
    _now_and_then(s, w, secs, 6, "gull", lambda i, t, p, r: add(f"gull-{i}", "screech", t, 0.45, -24, "a gull", size=1, pitch=1500, rough=0.25, turn=-0.5, pan_=p, send=0.5), 2)


def night_forest(s, add, w, secs):
    night(s, add, w, secs)
    _bed(add, secs, "leaves", "wind", -26, "leaves moving in the dark", speed=0.5, howl=0.02, bright=0.8)
    _now_and_then(s, w, secs, 6, "twig", lambda i, t, p, r: add(f"twig-{i}", "fracture", t, 0.25, -27, "something steps on a twig", material="wood", size=0.4, rate=12, rough=0, pan_=p, send=0.6), 2)


def train(s, add, w, secs):
    """Inside a carriage: the floor, the wheels finding every joint in the rail in pairs, and the carriage's own rattles."""
    _real(s, add, secs, "train", -5, "a real carriage, from inside")
    t, i = 0.35, 1
    while t < secs - 0.4:
        for k, (dt, g) in enumerate(((0, -17), (0.14, -20))):
            add(f"joint-{i}{'ab'[k]}", "drop", t + dt, 0.35, g, "wheels over a joint in the rail", material="wood", floor="metal", size=3.2, hard=0.2)
        t, i = t + 0.86, i + 1
    _now_and_then(s, w, secs, 5, "rattle", lambda i, t, p, r: [add(f"rattle-{i}{c}", "strike", t + d, 0.15, -33 - g, "something loose in the carriage", material="wood", size=0.5, hard=0.5, pan_=p) for c, d, g in (("a", 0, 0), ("b", 0.07, 3), ("c", 0.12, 6))], 2)


def cave(s, add, w, secs):
    _bed(add, secs, "deep", "rumble", -25, "the weight of rock", size=6, rough=0.1, rate=0.7)
    _bed(add, secs, "air", "wind", -26, "air finding its way through", speed=0.5, howl=0.7, bright=0.1)
    _now_and_then(s, w, secs, 1.7, "drip", lambda i, t, p, r: add(f"drip-{i}", "drops", t, 0.6, -23 - 6 * float(r.random()), "a drop", size=1.6, rate=3, pan_=p, send=1.1), 0.8)
    _now_and_then(s, w, secs, 9, "stone", lambda i, t, p, r: add(f"stone-{i}", "rubble", t, 0.9, -25, "a stone lets go somewhere", size=0.6, rate=5, pan_=p, send=1.0), 4)


def hospital(s, add, w, secs):
    _bed(add, secs, "hum", "mains", -31, "a tube light that never dies", chain=[{"fx": "tremolo", "rate": 1.3, "depth": 0.3, "shape": "random", "seed": 4}])
    _bed(add, secs, "air", "wind", -27, "air in empty ducts", speed=0.35, howl=0.15, bright=0.1)
    add("under", "growl", secs * 0.35, min(5.0, secs * 0.4), -33, "something wrong, far below", who="wyrm", size=11, breath=0.3, fade=(1.5, 2.0) if secs > 6 else (0.3, 0.4), send=1.4, chain=[{"fx": "speed", "rate": 0.4}, {"fx": "lowpass", "hz": 500}])
    _now_and_then(s, w, secs, 7, "flicker", lambda i, t, p, r: add(f"flicker-{i}", "arc", t, 0.35, -27, "the light flickers", rate=22, size=0.4, power=0.4, pan_=p), 2)
    _now_and_then(s, w, secs, 10, "drip", lambda i, t, p, r: add(f"drip-{i}", "drops", t, 0.5, -25, "a tap", size=1.2, rate=3, pan_=p, send=0.9), 3)
    _now_and_then(s, w, secs, 13, "far", lambda i, t, p, r: [
        lambda: add(f"door-{i}", "strike", t, 1.4, -25, "a door, two floors away", material="armor", size=5, hard=0.35, pan_=p, send=1.3, chain=[{"fx": "lowpass", "hz": 700}]),
        lambda: add(f"wheel-{i}", "scrape", t, 1.5, -29, "a trolley moves by itself", material="metal", size=0.7, speed=0.4, rough=0.3, pan_=[[0, p], [1.5, -p]], send=1.0, fade=(0.5, 0.6)),
        lambda: add(f"breath-{i}", "voice", t, 1.3, -32, "breath, close, with nobody there", say="gasp", who="woman", power=0.1, pan_=p, send=0.7)][i % 3](), 6)


def city(s, add, w, secs):
    _bed(add, secs, "traffic", "rumble", -21, "traffic, streets away", size=1.5, rough=0.7, rate=0.8)
    _bed(add, secs, "air", "hiss", -34, "the city breathing", slope=-3)
    _now_and_then(s, w, secs, 5, "car", lambda i, t, p, r: add(f"car-{i}", "engine", t, 3.0, -23, "a car goes by", rpm=[[0, 2100], [1.5, 2000], [3, 1750]], load=0.25, pan_=[[0, -0.8 if p < 0 else 0.8], [3, 0.8 if p < 0 else -0.8]], fade=(1.2, 1.4), chain=[{"fx": "lowpass", "hz": 1600}]), 2)
    _now_and_then(s, w, secs, 11, "far", lambda i, t, p, r: add(f"voices-{i}", "voice", t, 0.6, -31, "someone laughs", say="ha", who="people", pan_=p, send=0.6), 5)


def windy(s, add, w, secs):
    _bed(add, secs, "wind", "wind", -11, "gusts", speed=1.8, howl=0.45)


def storm(s, add, w, secs):
    _bed(add, secs, "rain", "rain", -9, "rain on everything", size=2.0)
    _bed(add, secs, "wind", "wind", -11, "wind leaning on it", speed=2.5, howl=0.45)
    _now_and_then(s, w, secs, 7, "thunder", lambda i, t, p, r: add(f"thunder-{i}", "thunder", t, 5, -12, "far off", size=3, height=float(r.choice([1500, 2600, 3800])), bright=0.4, pan_=p), 1.5)


def factory(s, add, w, secs):
    _bed(add, secs, "machines", "motor", -23, "machines behind the wall", pitch=62, size=3, rough=0.6)
    _bed(add, secs, "belt", "clockwork", -22, "a belt that never stops", rate=2.4, size=3, ring=0.3)
    _bed(add, secs, "air", "rumble", -23, "the building shaking", size=3, rate=3)
    _now_and_then(s, w, secs, 4, "steam", lambda i, t, p, r: add(f"steam-{i}", "hatch", t, 1.1, -21, "a press lets go of its steam", size=3, pan_=p, send=0.7), 1.5)


def space_(s, add, w, secs):
    _bed(add, secs, "void", "warp", -17, "endless and slow", size=6, turn=-0.05, rough=0.15)
    _bed(add, secs, "glow", "aura", -25, "far light", mood="ice", size=4, rate=0.12)
    _now_and_then(s, w, secs, 6, "star", lambda i, t, p, r: add(f"star-{i}", "sparkle", t, 1.6, -26, "something glints", rate=4, ring=1.8, pan_=p, send=1.2), 2)


def dungeon(s, add, w, secs):
    cave(s, add, w, secs)
    _now_and_then(s, w, secs, 8, "chain", lambda i, t, p, r: add(f"chain-{i}", "loot", t, 0.8, -26, "a chain shifts", count=7, size=0.9, material="metal", pan_=p, send=1.0), 3)
    _now_and_then(s, w, secs, 9, "links", lambda i, t, p, r: s._real(add, "chain", t, 1.4, -23, "real links dragging", f"links-{i}", pan_=p, send=1.0), 5)
    _bed(add, secs, "torch", "fire", -25, "a torch", size=0.6)


def room(s, add, w, secs):
    _bed(add, secs, "air", "hiss", -38, "a quiet room is never silent", slope=-4)
    _bed(add, secs, "clock", "clockwork", -29, "a clock on the wall", rate=2, size=0.5, material="wood", ring=0.3)


def field(s, add, w, secs):
    _bed(add, secs, "grass", "wind", -18, "wind over grass", speed=0.9, howl=0.02, bright=0.7)
    _bed(add, secs, "birds", "birds", -23, "larks", rate=0.5, pitch=3900)
    _bed(add, secs, "insects", "crickets", -29, "insects", count=4, rate=3)


def underwater(s, add, w, secs):
    _bed(add, secs, "pressure", "underwater", -9, "pressure and bubbles", size=3)
    _bed(add, secs, "glow", "aura", -27, "light from above", mood="ice", size=6, rate=0.1)
    _now_and_then(s, w, secs, 9, "whale", lambda i, t, p, r: add(f"call-{i}", "osc", t, 2.6, -25, "something very large, very far", pitch=[[0, 130], [1.2, 190, "smooth"], [2.6, 85, "smooth"]], count=4, rough=0.006, pan_=p, send=1.3, fade=(0.7, 0.9)), 3)


def volcano(s, add, w, secs):
    _bed(add, secs, "deep", "rumble", -14, "pressure below", size=7, rough=0.6, rate=3)
    _bed(add, secs, "lava", "underwater", -17, "thick bubbles", size=5, rate=16)
    _bed(add, secs, "fire", "fire", -19, "burning rock", size=4)


def magic(s, add, w, secs):
    _bed(add, secs, "glow", "aura", -18, "the place hums", mood="holy", size=3, rate=0.2)
    _bed(add, secs, "air", "wind", -28, "still air", speed=0.4, howl=0.1)
    _now_and_then(s, w, secs, 3.2, "glint", lambda i, t, p, r: add(f"glint-{i}", "sparkle", t, 1.4, -24, "motes of light", rate=9, ring=1.0, pan_=p, send=0.8), 1)


def train(s, add, w, secs):
    """Inside a carriage at speed: two axles over every rail joint, the body leaning, air along the windows."""
    _bed(add, secs, "roll", "rumble", -15, "steel wheels under the floor", size=4, rough=0.35, rate=5)
    _bed(add, secs, "air", "wind", -25, "air along the windows", speed=1.9, howl=0.12, bright=0.25)
    t, i = 0.35, 1
    while t < secs - 0.4:
        for k, (d, g) in enumerate(((0.0, -19), (0.13, -21.5))):
            add(f"joint-{i}-{k + 1}", "strike", t + d, 0.28, g - (i % 3) * 0.7, "wheels over a rail joint", material="wood", size=3.2 + 0.25 * (i % 2), hard=0.3, ring=0.25, pan_=-0.25 if k == 0 else 0.2, chain=[{"fx": "lowpass", "hz": 900}])
        t, i = t + 0.98 + 0.03 * (i % 3), i + 1
    _now_and_then(s, w, secs, 7, "creak", lambda i, t, p, r: add(f"creak-{i}", "creak", t, 0.8, -27, "the carriage leans", material="wood", size=3, speed=0.7, squeak=0.2, pan_=p), 3)


PLACES = {k: (a, f) for k, a, f in (
    ("forest", "leaves, birds, a twig now and then", forest), ("night", "crickets, still air, an owl", night), ("night-forest", "the woods after dark: crickets, leaves, an owl, a twig", night_forest), ("train", "inside a moving carriage: rails, floor, rattles", train), ("ocean", "long swells and wind", ocean), ("beach", "breaking waves, gulls", beach),
    ("cave", "drips, deep air, falling stones", cave), ("hospital", "abandoned and unsettling: a dying light, ducts, a far door", hospital), ("city", "distant traffic, a car, voices", city),
    ("wind", "wind alone", windy), ("storm", "rain, wind, thunder", storm), ("factory", "belts, motors, steam", factory), ("space", "endless and slow", space_), ("dungeon", "a cave with chains and a torch", dungeon),
    ("room", "a quiet room with a clock", room), ("field", "wind over grass, larks, insects", field), ("underwater", "pressure, bubbles, a far call", underwater), ("volcano", "deep pressure, lava, fire", volcano),
    ("magic", "a humming, glinting place", magic), ("train", "inside a carriage at speed: wheels, rail joints, air", train))}

# --- interface: (part, source, offset, seconds, gain, why, params). Quiet and short on purpose: they are heard hundreds of times ---
BUTTONS = {
    "hover": [("tick", "blip", 0, 0.12, -17, "barely there", dict(tune="one", pitch=1320, ring=0.06, material="soft", bright=0.3))],
    "press": [("key", "click", 0, 0.12, -9, "the finger lands", dict(material="plastic", size=0.7)), ("note", "blip", 0.004, 0.2, -12, "it answers", dict(tune="one", pitch=660, ring=0.12, material="soft"))],
    "release": [("key", "click", 0, 0.1, -14, "and lifts", dict(material="plastic", size=0.45, hard=0.5)), ("note", "blip", 0, 0.16, -15, "a step up", dict(tune="one", pitch=880, ring=0.09, material="soft"))],
    "tab": [("key", "click", 0, 0.1, -11, "a page over", dict(material="wood", size=0.4)), ("air", "whoosh", -0.03, 0.14, -20, "it slides", dict(size=0.2, speed=3))],
    "type": [("key", "click", 0, 0.09, -10, "a letter", dict(material="plastic", size=0.45, hard=0.6))],
    "select": [("wood", "blip", 0, 0.25, -9, "picked", dict(tune="one", pitch=740, ring=0.14, material="wood")), ("glint", "blip", 0.02, 0.4, -16, "a glint on it", dict(tune="one", pitch=1480, ring=0.25, material="glass"))],
    "confirm": [("yes", "blip", 0, 0.7, -7, "two steps up: yes", dict(tune="yes", pitch=587, ring=0.35, material="soft", bright=0.6)), ("body", "click", 0, 0.12, -13, "something to push against", dict(material="wood", size=0.8))],
    "error": [("no", "blip", 0, 0.5, -8, "two steps down: no", dict(tune="no", pitch=294, ring=0.16, material="digital", bright=0.35)), ("thud", "strike", 0, 0.2, -13, "it does not give", dict(material="rubber", size=1.0))],
    "open": [("air", "whoosh", 0.02, 0.3, -13, "it slides in", dict(size=0.6, speed=1.8, peak=0.6)), ("rise", "blip", 0.02, 0.5, -11, "up", dict(tune="open", pitch=440, ring=0.22, material="soft"))],
    "close": [("air", "whoosh", 0, 0.24, -14, "it slides away", dict(size=0.6, speed=1.6, peak=0.35)), ("fall", "blip", 0, 0.4, -12, "down", dict(tune="close", pitch=440, ring=0.16, material="soft")), ("shut", "click", 0.12, 0.1, -13, "shut", dict(material="wood", size=0.7))],
    "reward": [("notes", "blip", 0, 1.7, -6, "a hand over a harp, every string rings on", dict(tune="run", pitch=293.66, ring=1.2, material="soft", bright=0.45)), ("dust", "sparkle", 0.35, 1.4, -14, "glitter falling after", dict(ring=0.7, turn=0.5)), ("body", "sub", 0, 0.5, -13, "worth something", dict(size=1.0))],
    "level-up": [("rush", "charge", -0.35, 0.4, -12, "it builds", dict(mood="holy", size=1, power=0.5)), ("notes", "blip", 0, 2.2, -5, "all the way up", dict(tune="far", pitch=293.66, ring=1.4, material="soft", bright=0.5, speed=0.9)), ("light", "release", 0.02, 1.6, -9, "a burst of light", dict(mood="holy", size=2)), ("dust", "sparkle", 0.2, 1.8, -12, "glitter", dict(ring=1.0, turn=0.6))],
    "notify": [("two", "blip", 0, 1.2, -8, "look here", dict(tune="up", pitch=440, ring=0.8, material="soft", bright=0.5, speed=0.7))],
    "coin": [("coins", "loot", 0, 0.7, -6, "coins", dict(count=4, size=0.3)), ("shine", "sparkle", 0.03, 0.7, -15, "the shine", dict(ring=0.5, turn=0.6))],
    "buy": [("coins", "loot", 0, 0.9, -8, "money changes hands", dict(count=9, size=0.35)), ("yes", "blip", 0.16, 1.1, -10, "done", dict(tune="run", pitch=293.66, ring=0.7, material="soft", bright=0.4, speed=1.6)), ("drawer", "strike", 0.05, 0.3, -13, "a drawer shuts", dict(material="wood", size=1.4))],
    "equip": [("cloth", "cloth", 0, 0.3, -12, "a strap", dict(size=0.7, speed=2)), ("metal", "strike", 0.09, 0.6, -9, "it locks", dict(material="armor", size=0.7, hard=0.8)), ("ring", "blade", 0.08, 0.7, -17, "and shines", dict(size=0.8, ring=0.5))],
}
