"""What Flame Motion has for a wish and a script does not use yet. A new agent does not know what is in the box, so `start` and `make` tell it: only what fits
the words of the person or what the scene plainly lacks, a few lines at most, each with the call that does it."""
from __future__ import annotations

import re

from .ask import WEAPON, _clean, is_drive, is_fight

ARMED = r"weapon=|weapons=\(|whole_fight"
FITS = [  # (words of the person, what the script must have, what says that it is used already, the call, what it gives)
    (r"slic\w*|in half|half|cut (?:him|her|them|it) |execut\w+|behead\w*|gore|gory|brutal|blood\w*|kill\w*|dismember\w*", ARMED, r"\.split\(|whole_fight|\.finish\(|last_loop", 'act.split(cut, opens=1.0, by=other)', "a body parts exactly where the blade went, through the arms too, with flesh inside, blood that pours and a pool that grows"),
    (r"cars?|vehicles?|trucks?|vans?|driv\w+|drift\w*|races?|racing|jeep|bus|police", None, r"\.car\(", 'c = f.car("red"); s.drive(c, [(0, (0, 0)), (1.5, (0, 70))], drift=1.0); s.chase(c, "low")', "a car on springs: wheels roll, it leans, drifts, jumps, crashes; smoke, tyre marks and engine sound come by themselves"),
    (r"burn ?-?outs?|(?:tyre|tire|wheel)s? ?-?(?:smok\w*|spin\w*)|smok\w* (?:tyre|tire)s?|donuts?|doughnuts?", r"\.car\(", r"burnout=|donut=", "s.drive(c, [(2.3, (0, 0)), (2.8, (0, 14))], burnout=(0.2, 2.3)), or donut=(0.2, 3.0, 2)", "the car stands or whirls round while its rear wheels disappear in a wall of smoke"),
    (r"walls?|crater|thrown|throws?|slam\w*|smash\w*|through", None, r"into=\"wall\"|into='wall'|launch\(|burst\(|whole_fight", 'f.launch(a, b, into="wall")', "somebody is struck through the air into a wall: crater, cracks and dust that stay for the rest of the film"),
    (r"web|webs|threads?|strings?|puppet\w*|wires?|spider\w*", None, r"\.weave\(|whole_fight|\.hang\(", "f.weave(a, b), f.snare(a, b)", "living threads that hang, tear, burn and tie somebody up"),
    (r"fire|flames?|burn\w*|lightning|ice|water|shadow|wind|magic|powers?|element\w*|anime", None, r"element=|\.elements\b", 'f.fighter("hero", element="fire")', "every blow of that person answers in their element, as simulated fire, water or lightning of Flame FX"),
    (r"slow ?-?mo\w*|matrix|bullet time|dodg\w+", None, r"\.slow\(|\.slip\(|whole_fight", "s.slow(0.8, 1.1, 0.25), or f.slip(a, b)", "slow motion round one moment, on bodies, effects and sound together"),
    (r"doors?|break\w* in|kick\w* (?:the|a) door|ambush\w*|surpris\w*", None, r"\.breach\(|\.ambush\(|whole_fight", "s.breach(at), or f.ambush(a, b)", "a door is kicked to planks that fly and stay lying there"),
    (r"train|subway|metro", None, r"place\(\"train\"|place\('train'", 'f.place("train")', "a whole railway carriage with doors, curtains, compartments and a tunnel (s.day)"),
    (r"city|street|road|town", None, r"place\(", 'f.place("street")', "a city street with lit windows, lamps, shops and a road"),
    (r"forest|woods?|jungle|night|moon", None, r"place\(", 'f.place("forest")', "a forest at night with a moon, mist and grass"),
    (r"samurai|ninja|knight|suit|robot|wizard|king|monk|demon", None, r"wear=", 'f.fighter("a", wear="samurai")', "dressed people; flame motion blocks wear lists the clothes"),
    (r"stairs?|roof\w*|rooftop|skyscraper", None, r"place\(", 'f.place("rooftop")', "the roof of a tower over a city full of lit windows"),
    (r"combos?|barrage|punch\w*|fists?|boxing|boxers?|brawl\w*|rush\w*|ora", r"\.fighter\(", r"whole_fight|\.storm\(", "f.storm(a, b, blows=8)", "a storm of fists, each sooner than the last, and then the big one"),
    (r"(?:big|huge|giant|massive|oversized) (?:\w+ )?(?:sword|scythe|axe|hammer|spear|blade|weapon|katana|staff)", ARMED, r"weapon_size", 'f.weapon_size("scythe", 1.4)', "a bigger weapon; reach and distances follow"),
    (r"loop\w*|idle|walk cycle|run cycle", r"\bMove\(", r"\.idle\(|\.walk\(|\.run\(|loop", "m.idle(), m.walk(speed=6), m.run(speed=18)", "movement that loops without a seam and whose feet never slide"),
]
ALWAYS = [  # what a scene with several shots should have, whatever was asked for: (what it must have, used already, the call, what it gives)
    (r"\.fighter\(", r"place\(", 'f.place("rooftop")', "a finished place with light, instead of an empty floor"),
    (r"\.fighter\(", r"whole_fight|\.follow\(|angle=|turn=|spiral|last_loop|flurry", 's.film(0, "full", angle=20).film(1.6, "waist", angle=140, how="glide")', "a long take: the camera goes round them while they fight, instead of a cut"),
    (r"\.fighter\(", r"whole_fight|\.impact\(|finish|launch|last_loop|neck", "s.impact(hit)", "a drawn black and white picture on the one heaviest blow"),
]


def fitting(script: str, words: str, most: int = 4) -> list[str]:
    """The calls that fit and are not in the script, one line each."""
    t, code = _clean(words or ""), "\n".join(line.split("#")[0] if not line.lstrip().startswith("#") else "" for line in script.splitlines())
    code = re.sub(r"(about|title)=(\"[^\"]*\"|'[^']*')", "", code)
    out = [(call, gives) for want, needs, used, call, gives in FITS if re.search(rf"\b(?:{want})(?![\w-])", t) and (needs is None or re.search(needs, code)) and not re.search(used, code)]
    if "Fight(" not in code:  # one body alone: only what a Move can do, and that there is more
        out = [q for q in out if q[0].startswith("m.")]
        if is_fight(words or "") or is_drive(words or ""):
            out.insert(0, ('from flame_motion import Fight', "this wish is a scene, not one move: flame motion start <id> --ask \"their words\" writes all of it"))
    else:
        out += [(call, gives) for needs, used, call, gives in ALWAYS if re.search(needs, code) and not re.search(used, code)]
        if re.search(ARMED, code) is None and any(w in t.split() for w in WEAPON) and "whole_fight" not in code:
            out.append(('f.fighter("hero", weapon="katana")', "the weapon they asked for: sword, katana, greatsword, spear, axe, hammer, dagger, rod, staff"))
    return [f"{call}: {gives}" for call, gives in out[:most]]
