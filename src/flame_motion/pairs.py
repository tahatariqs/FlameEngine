"""What two people do together: blows with their answers, throws, holds. Every function takes the shot first and two of its acts."""
from __future__ import annotations

import math

import numpy as np

from flame.core import FlameError
from flame.xform import unit

from .body import Spot
from .fight import Act, Shot
from .kit import SPINE, STANCES, WEAPONS, _pick, arm, edge, other

PAIRS: dict[str, tuple] = {}


def pair(about: str):
    def keep(fn):
        PAIRS[fn.__name__] = (about, fn)
        fn.__doc__ = fn.__doc__ or about
        setattr(Shot, fn.__name__, fn)
        return fn
    return keep


# way: (hand or leg, the place it goes for, distance between the two when it lands, how high it comes)
BLOWS = {
    "straight": ("hand", "chin", 3.9), "jab": ("hand", "face", 3.9), "hook": ("hand", "cheek", 3.4), "uppercut": ("hand", "chin", 3.0), "hammer": ("hand", "top", 3.3), "palm": ("hand", "chest", 3.7), "lunge": ("hand", "chest", 4.6), "gut": ("hand", "belly", 3.6),
    "front": ("leg", "belly", 3.9), "round": ("leg", "cheek", 3.7), "low": ("leg", "shin", 3.4), "side": ("leg", "chest", 4.2), "spin": ("leg", "chest", 4.2),
}
ANSWERS = "take, slap, cross, duck, lean, slip, hop, miss"


def _strike(a: Act, t: float, way: str, hand: str, power: float, charge: float, through: bool = False) -> str:
    kind = BLOWS[way][0]
    if way == "lunge":
        a.lunge(t, hand, power=power)
        return hand
    if kind == "hand":
        a.punch(t, hand, way={"palm": "straight", "gut": "straight"}.get(way, way), power=power, charge=charge)
        return hand
    a.kick(t, hand, way=way, power=power, charge=charge, through=through)
    return hand + "-foot"


def _to_camera(x: Act, t: float) -> int:
    """1 if somebody's left side looks at the camera's side of the fight, -1 if it is the right one."""
    y, way = math.radians(x.faces(t)), x.shot.fight.way
    return 1 if (np.array([-math.cos(y), -math.sin(y)]) @ np.array([way[1], -way[0]])) * (x.shot.fight.side or 1) > 0 else -1


def _open_up(b: Act, t: float) -> int:
    """Whoever is about to be hit turns the front to the camera's side and has the arm there out of the way, so that the blow is seen to land. Gives back what `hurt` and
    `launched` need to go on from there."""
    from .moves import shown
    if b.shot.fight.side is None:
        return 0
    c = _to_camera(b, t)
    if t > 0.1:
        b.act("open up", [(t - 0.09, "stop", shown(b, c)), (t, "stop", shown(b, c))], back=0.1, moment=t, start=max(0.0, t - 0.24))
    return c


@pair("a blow and what the other one does about it. way = straight, jab, hook, uppercut, hammer, palm, gut, lunge, front, round, low, side, spin; answer = " + ANSWERS)
def trade(s: Shot, a: Act, b: Act, at, way="straight", answer="take", hand="right", power=1.0, charge=0.0, gap=None, step=0.3, side=0.0) -> str:
    """`at` is the contact. The one who strikes steps to the right distance first (step=0 leaves the feet alone)."""
    t = a.time(at)
    kind, spot, reach_ = _pick(BLOWS, way, "blow")
    gap = gap or reach_
    if step:
        a.close(t, b, gap, step, side=side)
    limb = _strike(a, t, way, hand, power, charge, answer in ("duck", "lean", "slip", "hop", "miss"))
    m = 1 if hand == "right" else -1  # seen by the one who is hit, a right hand comes from the left
    if spot == "cheek":
        spot = "left-cheek" if m > 0 else "right-cheek"
    if spot == "shin":
        spot = "left-shin" if m > 0 else "right-shin"
    if answer == "take":
        a.touch(limb, t, (b, spot), hold=0.10, ease_in=0.09, ease_out=0.2, stretch=0.6 if power > 1 else 0.45)
        where = "body" if spot in ("chest", "belly") else "head"
        if way == "uppercut":
            b.lifted(t, power)
        elif way == "low":
            b.keys([(t + 0.07, "snap", {"tilt": 16 * m, "side": -14 * m, "y": -0.6, "nod": 16, **arm("open", out=40)}), (t + 0.25, "stop", {"tilt": 10 * m, "side": -8 * m, "y": -0.5, "nod": 20, **arm("open")})], back=0.3)
        else:
            b.hurt(t, where, power, {"hook": "left" if m > 0 else "right", "round": "left" if m > 0 else "right"}.get(way, "front"), show=_open_up(b, t))
        s.mark("hit", t, who=a.who.id, on=b.who.id, spot=spot, power=power, way=way)
    elif answer == "slap":  # an open hand wipes it past the head
        guard = "left" if m > 0 else "right"
        g, low = guard[0], spot in ("belly", "chest")
        a.touch(limb, t, (b, "chin" if not low else "belly", (-0.95 * m, 0.05, 0.55)), hold=0.02, ease_in=0.09, ease_out=0.16, assist=0.4)
        wind = {f"{g}_raise": 40, f"{g}_out": 58, f"{g}_roll": 0, f"{g}_elbow": 70, "twist": 16 * m, "y": -0.3}
        hit = {f"{g}_raise": 78 if not low else 40, f"{g}_out": 6, f"{g}_roll": 40, f"{g}_elbow": 60, "twist": -16 * m, "turn": -8 * m, "side": -9 * m, "look": 0, "lean": -4, "y": -0.36}
        after = {**hit, f"{g}_out": -26, f"{g}_raise": hit[f"{g}_raise"] - 26, f"{g}_elbow": 74, "twist": -30 * m, "turn": -14 * m}
        b.act("slap", [(t - 0.09, "stop", wind), (t, "hit", hit), (t + 0.085, "stop", after), (t + 0.17, "stop", after)], back=0.2, moment=t, start=max(0.0, t - 0.2))
        b.touch(guard, t, (a, ("right" if m > 0 else "left") + "-wrist"), hold=0.02, ease_in=0.1, ease_out=0.14, assist=0.25, gap=0.4)
        s.mark("slap", t, who=b.who.id, on=a.who.id, power=power * 0.6, way=way)
    elif answer == "cross":
        a.touch(limb, t, (b, "left-forearm"), hold=0.06, ease_in=0.09, ease_out=0.2, gap=0.5)
        b.guard(t, power)
        s.mark("blocked", t, who=a.who.id, on=b.who.id, power=power, way=way)
    elif answer == "duck":
        b.dodge(t, "duck")
        if spot in ("chin", "face", "top", "left-cheek", "right-cheek") or way == "spin":  # it goes through the place where the head has just been
            head = b.ground(t).at((0, 4.1 if "foot" in limb else 4.55, -0.1))
            a.touch(limb, t, (float(head[0]), float(head[1]), float(-head[2])), hold=0.03, ease_in=0.09, ease_out=0.16, assist=0.4)
        s.mark("whoosh", t, who=a.who.id, power=power, way=way)
    elif answer == "lean":
        b.dodge(t, "back", far=0.0)
        a.touch(limb, t, (b, spot, (0, 0, 0.75)), hold=0.03, ease_in=0.09, ease_out=0.2)
        s.mark("whoosh", t, who=a.who.id, power=power, way=way)
    elif answer == "slip":
        b.dodge(t, "right" if m > 0 else "left", far=0.0)
        s.mark("whoosh", t, who=a.who.id, power=power, way=way)
    elif answer == "hop":
        b.hop(t)
        s.mark("whoosh", t, who=a.who.id, power=power, way=way)
    elif answer == "miss":
        s.mark("whoosh", t, who=a.who.id, power=power, way=way)
    else:
        raise FlameError(f"There is no answer called '{answer}'.", "unknown-name", fix="There is: " + ANSWERS)
    return limb


@pair("two fighters face each other: gap studs apart round a place, along a direction in degrees")
def face_off(s: Shot, a, b, gap=8.0, at=(0, 0), along=0.0, **k) -> tuple[Act, Act]:
    r = math.radians(along)
    d = (-math.sin(r) * gap / 2, math.cos(r) * gap / 2)
    A = s.put(a, (at[0] - d[0], at[1] - d[1]), along, **k)
    return A, s.put(b, (at[0] + d[0], at[1] + d[1]), along + 180, **k)


@pair("a weapon's blow and what the other one does about it. way = down, over, across, back, up or stab; answer = take, duck, hop, back, left, right, side")
def cut(s: Shot, a: Act, b: Act, at, way="down", answer="take", power=1.0, gap=None, step=0.3, spot=None, charge=0.0) -> None:
    """`at` is the moment the edge or the point arrives. It stops at the body instead of going through it, and one that misses misses by a
    hand: the distance and the height of the cut are worked out from the length of the weapon and from what the other one does.
    side = out of the way on the side the edge does not go to."""
    from .fight import blade
    t = a.time(at)
    if not a.weapon:
        raise FlameError(f"{a.who.id} holds no weapon to cut with.", "no-weapon", fix='Give one: s.put(fighter, weapon="sword").')
    _pick(dict.fromkeys(("take", "duck", "hop", "back", "left", "right", "side")), answer, "answer")
    tip = max(along + size[2] / 2 for size, along, _ in WEAPONS[a.weapon][0])
    two = WEAPONS[a.weapon][1] == 2
    far = tip + (1.75 if two else 2.2) + (0.4 if way == "stab" else 0.0)  # from the one to where the point gets
    if answer == "side":  # an edge that comes down from the right goes on to the left
        answer = "right" if way == "back" else "left"
    k = 1.0
    if answer == "back":
        gap = gap or far - 0.9
        k = min(2.0, max(0.6, (far + 1.9 - gap) / 1.9))
    elif answer in ("left", "right"):
        gap, k = gap or max(3.6, far - 1.6), 1.25
    elif answer in ("duck", "hop"):
        behind = max(0.0, max(size[2] / 2 - along for size, along, _ in WEAPONS[a.weapon][0]) - 0.6)  # what sticks out behind the hand comes round too
        gap = gap or max(4.2, far - 1.5) + 0.45 * behind
    if step:
        a.close(t, b, gap or (2.9 + 0.9 * tip if way == "stab" else 2.3 + 0.85 * tip), step)
    if way == "stab":
        a.stab(t, power=power, charge=charge)
    else:
        a.slash(t, way, power=power, step=False, charge=charge, high={"duck": 0.8, "hop": -1.5}.get(answer, 0.0) if way in ("across", "back") else 0.0)
    if answer == "take":
        spot = spot or {"over": "head", "up": "chin"}.get(way, "chest")
        lands = edge(a.weapon) if way != "stab" else np.array([0.0, 0.0, -0.96 * tip])
        a.touch("right", t, lambda i: s.where((b, spot), i) - blade(a, s.frames(a, i)).r @ lands, hold=0.10, ease_in=0.1, ease_out=0.16, assist=0.5, stretch=0.4, gap=0, keep=True, aim=(b, spot) if way == "stab" else None)
        b.hurt(t, "head" if spot in ("head", "chin", "face") else "body", power, {"across": "left", "back": "right"}.get(way, "front"), show=_open_up(b, t))
        s.mark("hit", t, who=a.who.id, on=b.who.id, spot=spot, power=power, way="thrust" if way == "stab" else "cut")
    else:
        b.hop(t, high=way == "stab") if answer == "hop" else b.dodge(t, answer, far=k)
        s.mark("whoosh", t, who=a.who.id, power=power, way=way)


@pair("a blade lands and stays: the one drives it on with the whole body, the other holds out against it. slide = how far they are pushed back")
def press(s: Shot, a: Act, b: Act, at, seconds=1.2, spot="throat", way="across", power=1.0, gap=None, step=0.25, slide=0.0, far=0.62, landed=False, arms=True) -> None:
    """`at` is when the edge arrives; far = where on the blade, as a share of its length. landed = it is already there when the shot opens.
    arms = b's arm on that side drops out of the way of the blade."""
    t, T = a.time(at), seconds
    if not a.weapon:
        raise FlameError(f"{a.who.id} holds no weapon to press with.", "no-weapon", fix='Give one: s.put(fighter, weapon="sword").')
    tip = max(along + size[2] / 2 for size, along, _ in WEAPONS[a.weapon][0])
    if step:
        a.close(t, b, gap or 1.5 + far * tip, step)
    if not landed:
        a.slash(t, way, power=power, step=False)
    k = -1 if way == "back" else 1
    drive = {"y": -0.42, "lean": 17, "bend": 5, "nod": 6, "turn": 14 * k, "twist": 12 * k, "fwd": 0.45, "w_plane": 6, "w_angle": 26 * k, "w_lag": 14 * k, "w_reach": 1.3, "w_high": -0.25, **arm("ahead", "left", elbow=40)}
    n = max(2, round(T / 0.42))
    rows = [(t + (0.0 if landed else 0.084), "stop", drive)]
    held = [(t + (0.0 if landed else 0.05), "snap", {"y": -0.5, "lean": -12, "bend": -6, "side": 10 * k, "cock": 12 * k, "nod": -8, "fwd": -0.3})]
    near = "left" if k > 0 else "right"  # the shoulder the blade comes over gives way
    away = {f"{near[0]}_raise": -58, f"{near[0]}_out": 24, f"{near[0]}_roll": 0, f"{near[0]}_elbow": 34, f"{near[0]}_wrist": 0}
    b.act("arm away", [(t, "snap", away), (t + T, "stop", {**away, f"{near[0]}_out": 34})], back=0.25, moment=t, start=max(0.0, t - 0.06), groups=(near,)) if arms else None
    for i in range(1, n + 1):
        u, how = (1 if i % 2 else -0.6), "flow" if i < n else "stop"
        rows.append((t + T * i / n, how, {**drive, "lean": 17 + 5 * u, "fwd": 0.45 + 0.2 * u, "twist": (12 + 5 * u) * k, "y": -0.42 - 0.12 * u}))
        held.append((t + T * i / n, how, {**held[0][2], "lean": -12 - 5 * u, "side": (10 + 4 * u) * k, "y": -0.5 - 0.14 * u}))
    a.act("press", rows, back=0.25, moment=t + 0.05, start=max(0.0, t + (0.0 if landed else 0.03)))
    b.act("hold out", held, back=0.25, moment=t, start=max(0.0, t - 0.06), groups=SPINE)

    def lies(i, along):  # slantwise past the throat: the edge leans on the corner it came from, so that no part of the blade is inside anybody
        c = s.where((b, spot), i)
        ahead = unit((c - s.frames(a, i)["Root"].p) * [1, 0, 1])
        right = np.array([-ahead[2], 0, ahead[0]]) * k
        u = unit(ahead * 0.90 + right * 0.36 + np.array([0, 0.10, 0]))
        return c + right * 0.60 + np.array([0, 0.12, 0]) + u * along

    a.touch("right", t, lambda i: lies(i, -tip * far), aim=lambda i: lies(i, 2.0), hold=T, ease_in=0.0 if landed else 0.1, ease_out=0.16, assist=0.8, stretch=0.4, gap=0)
    a.touch("left", t + (0.0 if landed else 0.1), (a, "blade", -0.55), hold=T, ease_in=0.0 if landed else 0.1, ease_out=0.16, assist=0.0, gap=0)
    a.tremble(t + 0.1, T, 1.1 * power)
    b.tremble(t + 0.1, T, 1.3 * power)
    if slide:
        b.go(t, T, -slide, ease="out")
        a.go(t, T, slide, ease="out")
    s.mark("press", t, who=a.who.id, on=b.who.id, spot=spot, power=power, way="cut")


def _floor(x: float, f: float, yaw=0.0, pitch=0.0, y=0.0) -> Spot:
    return Spot(x, f, y, yaw, pitch)


@pair("strength against strength: the one drives a blade or both fists at the other's face, who holds both wrists. Nobody moves, both shake")
def clinch(s: Shot, a: Act, b: Act, at=0.0, seconds=1.8, power=1.0, sway=0.35) -> None:
    """`a` pushes, `b` holds. `sway` is how far they give way, now to one side, now to the other. The armed hand is held high, the other
    one low, so that from b's right side both faces can be seen with the blade between them. Stand about 4 studs apart."""
    t, T = a.time(at), seconds
    push = {"y": -0.5, "lean": 6, "bend": 8, "nod": 4, "turn": 0, "twist": 0, "fwd": 0.1, "l_raise": 84, "r_raise": 88, "l_out": -10, "r_out": -14, "l_roll": 30, "r_roll": 30, "l_elbow": 38, "r_elbow": 34, "w_hold": 0}
    hold = {"y": -0.72, "lean": -14, "bend": 2, "nod": -4, "turn": 0, "twist": 0, "fwd": -0.1, "l_raise": 78, "r_raise": 78, "l_out": 24, "r_out": 24, "l_roll": 10, "r_roll": 10, "l_elbow": 66, "r_elbow": 66, "w_hold": 0}
    n = max(2, round(T / 0.45))
    for who, base, k in ((a, push, 1), (b, hold, -1)):
        rows = [(t, "stop", base)]
        for i in range(1, n + 1):
            u = (1 if i % 2 else -1) * sway
            rows.append((t + T * i / n, "flow" if i < n else "stop", {**base, "lean": base["lean"] + 9 * u * k, "twist": 14 * u * k, "side": 7 * u, "fwd": base["fwd"] + 0.35 * u * k, "y": base["y"] - 0.08 * (i % 2)}))
        who.act("clinch", rows, back=None, moment=t, start=max(0.0, t - 0.2))
        who.foot("left", max(0.0, t - 0.2), 0.18, _floor(-0.75, 0.95 if k > 0 else 0.85, 4))
        who.foot("right", max(0.0, t - 0.1), 0.18, _floor(0.75, -0.95, -34))
        who.tremble(t + 0.05, T, 1.5 * power)
    # the armed hand comes nearer in jolts, loses ground once and comes nearer still: that is what is watched
    far = 0.95 + (max(p[1] + p[0][2] / 2 for p in WEAPONS[a.weapon][0]) if a.weapon else 0.4)
    k = 0.34 * T / 1.2
    for i, (u, near) in enumerate(((0.0, far + 0.9), (0.24, far + 0.35), (0.52, far + 0.75), (0.74, far))):
        end = (0.24, 0.52, 0.74, 1.0)[i]
        a.touch("right", t + T * u, (b, "face", (-0.30, -0.10, near)), hold=max(0.04, T * (end - u) - 0.12), ease_in=0.10 if i else 0.12, ease_out=0.1, gap=0, assist=0.5, aim=(b, "face") if a.weapon else None, keep=True)
        a.go(t + T * u, 0.12, (0.5, 0.45, -0.35, 0.55)[i] * k * 3, ease="out")
        b.go(t + T * u, 0.12, -(0.5, 0.45, -0.35, 0.55)[i] * k * 3, ease="out")
    a.touch("left", t, (b, "belly", (0.75, -0.25, 1.1)), hold=T, ease_in=0.12, ease_out=0.1, gap=0, assist=0)
    b.touch("left", t, (a, "right-wrist"), hold=T, ease_in=0.12, ease_out=0.1, gap=0.5, assist=0.3)
    b.touch("right", t, (a, "left-wrist"), hold=T, ease_in=0.12, ease_out=0.1, gap=0.5, assist=0.3)
    s.mark("clinch", t, who=a.who.id, on=b.who.id, power=power)


@pair("a foot hooks behind the other one's heel and pulls the leg away")
def hook_leg(s: Shot, a: Act, b: Act, at, leg="right", power=1.0) -> None:
    t = a.time(at)
    o = "left" if leg == "right" else "right"
    m = 1 if leg == "right" else -1
    a.foot(leg, t - 0.3, 0.2, Spot(0.15 * m, 1.9, 0.35, 20 * m, 10), 0.25)
    a.foot(leg, t, 0.16, Spot(0.5 * m, 0.3, 0.1, -10 * m, 24), 0.05, "out")
    a.foot(leg, t + 0.2, 0.22, None, 0.0)
    a.touch(leg + "-foot", t, (b, o + "-calf", (0, -0.35, 0)), hold=0.05, ease_in=0.14, ease_out=0.12, gap=-0.1, assist=0.3)
    b.foot(o, t + 0.02, 0.16, Spot(-0.5 * m, 1.5, 0.9, 0, -30), 0.2, "out")
    s.mark("hook", t, who=a.who.id, on=b.who.id, power=power)


@pair("both palms, or one, land in the middle of somebody and throw them off their feet; back = how far, land = feet, back, wall")
def blast(s: Shot, a: Act, b: Act, at, back=None, height=2.0, air=0.6, land="feet", power=1.8, gap=3.0, step=0.2, turns=0) -> None:
    t = a.time(at)
    if step:
        a.close(t, b, gap, step)
    wind = {"y": -0.85, "lean": 4, "bend": 10, "fwd": -0.35, "turn": -20, "twist": -18, "l_raise": 6, "r_raise": -6, "l_out": 10, "r_out": 14, "l_roll": 30, "r_roll": 30, "l_elbow": 116, "r_elbow": 118}
    hit = {"y": -0.6, "lean": 18, "bend": 10, "fwd": 0.6, "turn": 0, "twist": 0, "nod": -6, "aim_r": (0.35, 3.4, 4.6), "aim_l": (-0.35, 3.4, 4.6), "r_elbow": 6, "l_elbow": 6, "r_wrist": 60, "l_wrist": 60, "r_roll": 0, "l_roll": 0}
    a.act("blast", [(t - 0.09, "stop", wind), (t, "hit", hit), (t + 0.1, "stop", {**hit, "lean": 22, "fwd": 0.75}), (t + 0.45, "stop", {**hit, "lean": 20, "fwd": 0.7})], back=0.4, moment=t, start=max(0.0, t - 0.34))
    a.foot("left", t - 0.1, 0.1, Spot(-0.7, 1.3), 0.15, "in")
    for h in ("right", "left"):
        a.touch(h, t, (b, "chest", (0.3 if h == "left" else -0.3, -0.35, 0)), hold=0.09, ease_in=0.08, ease_out=0.12, stretch=0.6)
    b.launched(t, back or (None if land == "wall" else 12.0), height, air, land, turns, power, show=_open_up(b, t))
    a.pause(t, 0.07 * power)
    a.shake(t, 0.8 * power)
    s.mark("hit", t, who=a.who.id, on=b.who.id, spot="chest", power=power, way="blast")


@pair("somebody is taken off the feet and both roll over the floor in each other's arms; the one who jumped ends on top")
def tumble(s: Shot, a: Act, b: Act, at, seconds=0.7, turns=1.0, far=6.0) -> None:
    """`at` is when they meet. `a` jumps at `b`. They roll the way `a` came."""
    t, T = a.time(at), seconds
    a.close(t, b, 1.5, 0.22)
    dive = {"y": -0.5, "lean": 58, "bend": 4, "nod": -40, "turn": 0, "twist": 0, **arm("ahead", out=16, elbow=30)}
    grab = {"bend": 2, "nod": 4, "turn": 0, "twist": 0, "l_roll": 0, "r_roll": 0}
    arms = {a: {"l_raise": 62, "r_raise": 62, "l_out": 40, "r_out": 40, "l_elbow": 34, "r_elbow": 34}, b: {"l_raise": 30, "r_raise": 24, "l_out": 74, "r_out": 80, "l_elbow": 40, "r_elbow": 30}}
    n = max(6, round(8 * turns))
    lead = 0.95
    rows = {a: [(t, "hit", dive)], b: [(t, "stop", {"lean": -8, "bend": 10, "nod": 10, **arm("open", out=40)})]}
    for i in range(n + 1):
        u = i / n
        q = 90 + 360 * turns * u  # which way up the one on top is: 90 lies on the chest
        for who, k in ((a, 0), (b, 180)):
            ang = math.radians(q - 90 + k)
            rows[who].append((t + 0.12 + (T - 0.12) * u, "flow" if i < n else "stop", {**grab, **arms[who], "tilt": 90 if who is a else -90, "lean": q - 90 if who is a else q - 90, "side": 0, "y": -1.95 + lead * 0.85 * math.cos(ang), "fwd": (lead * math.sin(ang)) * (1 if who is a else -1) + (0.75 if who is a else -0.0)}))
    for who in (a, b):
        who.act("tumble", rows[who], back=None, moment=t, start=max(0.0, t - (0.22 if who is a else 0.02)))
        for side, x in (("left", -0.5), ("right", 0.5)):
            who.foot(side, t + 0.01, 0.16, Spot(x, -0.5 - 0.3 * (x > 0), 0.3, 0, 60, True) if who is a else Spot(x * 2.3, 0.5, 0.35 + 0.3 * (x > 0), -20 * x, 10, True), 0.0)
        who.go(t + 0.02, T, far if who is a else -far, ease="out")
    s.rate(t, t + T)
    s.mark("hit", t, who=a.who.id, on=b.who.id, power=1.0, way="tackle")


@pair("the one lying underneath puts both feet into the other and throws them over the head")
def flip_over(s: Shot, a: Act, b: Act, at, far=7.0, height=3.2, air=0.55) -> None:
    """`a` lies on the back, `b` is over them. `at` is when the legs stretch."""
    t = a.time(at)
    ball = {"y": -2.3, "lean": -104, "bend": 34, "nod": -20, **arm("ahead", out=12, elbow=30)}
    a.act("flip over", [(t - 0.1, "stop", ball), (t, "hit", {**ball, "y": -2.05, "lean": -122, "bend": 18}), (t + 0.12, "stop", {**ball, "lean": -138, "bend": 30}), (t + 0.3, "flow", {**ball, "lean": -92, "bend": 40})], back=None, moment=t, start=max(0.0, t - 0.34))
    for side, x in (("left", -0.4), ("right", 0.4)):
        a.foot(side, max(0.0, t - 0.3), 0.2, Spot(x, 1.1, 1.25, 0, -30, True), 0.0)
        a.foot(side, t - 0.09, 0.09, Spot(x, 1.55, 0.15 + 0.6, 0, -50, True), 0.0, "in")
        a.touch(side + "-foot", t - 0.08, (b, "belly", (x, 0.1, 0)), hold=0.08, ease_in=0.12, ease_out=0.08, assist=0, gap=0.1)
    v = 4 * height / air
    b.act("thrown over", [(t - 0.02, "stop", {"y": 0.0, "lean": 40, "bend": 20, **arm("ahead", elbow=20)}), (t + air * 0.35, "flow", {"y": height * 0.9, "lean": 130, "bend": 20, "nod": 0, "_slope": {"y": (v * 0.5, v * 0.5)}, **arm("wide", elbow=30)}), (t + air * 0.6, "flow", {"y": height * 0.86, "lean": 220, "bend": 34, **arm("wide", elbow=40)}),
                          (t + air, "flow", {"y": -0.5, "lean": 384, "bend": 24, "_slope": {"y": (-v, -v)}, **arm("wide", out=50)}), (t + air + 0.09, "stop", {"y": -1.3, "lean": 398, "bend": 26, "nod": -20, **arm("back", out=40)}), (t + air + 0.1, "wrap", {"y": -1.3, "lean": 38, "bend": 26, "nod": -20, **arm("back", out=40)}), (t + air + 0.4, "stop", {"y": -1.1, "lean": 30, "bend": 20, "nod": -16, **arm("open")})], back=0.3, moment=t + 0.05, start=max(0.0, t - 0.2))
    b.go(t, air, far, ease="even")
    s.rate(t, t + air)
    for side, x in (("left", -0.5), ("right", 0.5)):
        b.foot(side, t, 0.16, Spot(x, 0.2, 0.5, 0, 40, True), 0.0)
        b.foot(side, t + air * 0.6, air * 0.4, Spot(x * 1.4, 0.7 if x < 0 else -0.6, yaw=-20 * x), 0.0)
    s.mark("throw", t, who=a.who.id, on=b.who.id, power=1.4)
    s.mark("land", t + air, who=b.who.id, power=1.0)


@pair("two hands on somebody else's shaft: the one holds the weapon, the other takes hold of it and both pull")
def wrestle(s: Shot, a: Act, b: Act, at, seconds=1.0, power=1.0, grips=(1.9, 2.9), sway=0.7) -> None:
    """`a` holds the weapon, `b` catches it at `at`. The shaft lies between them at the height of the belly, past b's side that looks at the camera, and rocks as they pull."""
    t, T, f = b.time(at), seconds, s.fight
    out = np.array([f.way[1], 0.0, f.way[0]]) * (f.side or 1)  # the camera's side
    ca, cb = (_to_camera(x, t) for x in (a, b))
    base = {"y": -0.7, "lean": 2, "bend": 6, "turn": 26 * cb, "twist": 4 * cb, "look": -18 * cb, "l_raise": 62, "r_raise": 62, "l_out": 12, "r_out": 12, "l_roll": 10, "r_roll": 10, "l_elbow": 60, "r_elbow": 60}
    n = max(2, round(T / 0.3))
    rows = [(t, "snap", base)]
    for i in range(1, n + 1):
        u = (1 if i % 2 else -1) * sway
        rows.append((t + T * i / n, "flow" if i < n else "stop", {**base, "fwd": 0.45 * u, "lean": -14 * u, "twist": base["twist"] + 10 * u, "x": 0.2 * u, "y": -0.7 - 0.12 * (i % 2)}))
    b.act("wrestle", rows, back=0.2, moment=t, start=max(0.0, t - 0.2))
    pull = {"w_hold": 1, "w_plane": 90, "w_angle": 0, "w_lag": 4, "w_reach": 1.15, "w_high": -0.6, "y": -0.6, "lean": 8, "bend": 6, "turn": 20 * ca, "twist": 6 * ca, "look": -16 * ca, **arm("open", "left", out=30)}
    held = [(t, "flow", pull)]
    for i in range(1, n + 1):
        u = (1 if i % 2 else -1) * sway
        held.append((t + T * i / n, "flow" if i < n else "stop", {**pull, "fwd": -0.4 * u, "lean": 8 + 12 * u, "twist": pull["twist"] - 8 * u}))
    a.act("wrestle", held, back=0.2, moment=t, start=max(0.0, t - 0.1))

    def lies(end, i):
        p, q = s.frames(a, i)["Root"].p, s.frames(b, i)["Root"].p
        along, k = unit((q - p) * [1, 0, 1]), math.sin((s.ts[i] - t) / 0.3 * math.pi) * 0.5 * sway
        return p + along * 1.35 + out * (0.45 * -ca) + [0, 0.35 - k, 0] if end == "hand" else q + out * 1.35 + [0, 0.45 + k, 0]
    a.touch("right", t, lambda i: lies("hand", i), hold=T, ease_in=0.1, ease_out=0.1, gap=0.0, assist=0.3, keep=True, aim=lambda i: lies("tip", i))
    a.touch("left", t + 0.06, (a, "blade", 0.95), hold=T - 0.06, ease_in=0.1, ease_out=0.1, gap=0.0, assist=0.0)
    for h, d in zip(("left", "right"), grips):
        b.touch(h, t, (a, "blade", d), hold=T, ease_in=0.1, ease_out=0.1, gap=0.0, assist=0.4)
    a.tremble(t, T, 1.0 * power)
    b.tremble(t, T, 1.0 * power)
    s.mark("catch", t, who=b.who.id, on=a.who.id, power=power)


@pair("two weapons meet between the two; way = how each one cuts, seconds = how long they stay locked and push")
def clash(s: Shot, a: Act, b: Act, at, ways=("down", "down"), seconds=0.0, power=1.0, gap=None, step=0.25) -> None:
    t = a.time(at)
    from .fight import blade  # the second blade meets the first one, and in a lock it stays there, wherever that is pushed
    la, lb = (min(1.9, max(q[1] for q in WEAPONS[x.weapon][0])) for x in (a, b))
    if step:
        over = sum(max(q[1] + q[0][2] / 2 for q in WEAPONS[x.weapon][0]) for x in (a, b)) - la - lb  # what reaches on past the place where they meet
        a.close(t, b, gap or 4.5 + 0.64 * (la + lb) + 0.45 * over, step)
    for who, way in zip((a, b), ways):
        who.slash(t, way, power=power, stopped=True)
        if seconds:
            lock = {"y": -0.7, "lean": 17, "bend": 10, "nod": -4, "turn": -14, "twist": -10, "fwd": 0.3, "w_plane": 84, "w_angle": 6, "w_lag": 58, "w_reach": 1.36, "w_high": -0.85, **arm("back", "left", elbow=50, out=34)}
            n = max(2, round(seconds / 0.4))
            rows = [(t + 0.0835, "stop", lock)] + [(t + 0.0835 + seconds * i / n, "flow" if i < n else "stop", {**lock, "lean": 17 + (6 if i % 2 else -5) * (1 if who is a else -1), "fwd": 0.3 + (0.25 if i % 2 else -0.2) * (1 if who is a else -1), "w_high": -0.85 + 0.2 * (i % 2), "twist": -10 + (6 if i % 2 else -6)}) for i in range(1, n + 1)]
            who.act("lock", rows, back=0.25, moment=t + 0.05, start=t + 0.03)
            who.tremble(t + 0.1, seconds, 1.2 * power)
    b.touch("right", t + (0.084 if seconds else 0), lambda i: blade(a, s.frames(a, i)).at((0, 0, -la)) + blade(b, s.frames(b, i)).r[:, 2] * lb, hold=max(0.04, seconds - 0.08), ease_in=0.12, ease_out=0.2, assist=0.9, stretch=0.4, gap=0, keep=True)
    s.mark("clash", t, who=a.who.id, on=b.who.id, power=power)


__all__ = ["BLOWS", "PAIRS", "Spot", "STANCES", "other", "pair", "trade"]
