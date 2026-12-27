"""The blocks: punches, swings, spells, jumps, falls, gestures and cycles. Each one is a few poses in time; `kit` does the rest."""
from __future__ import annotations

import math

from flame.core import FlameError

from .body import Spot
from .kit import BLOCKS, STANCES, WEAPONS, Move, _pick, arm, block, mirrored, other

HANDS = {"left": 1, "right": 1}


def _for(hand: str, p: dict) -> dict:
    """Poses are written for the right hand."""
    _pick(HANDS, hand, "hand")
    return p if hand == "right" else mirrored(p)


def _spot(hand: str, s: Spot) -> Spot:
    return s if hand == "right" else Spot(-s.x, s.fwd, s.y, -s.yaw, s.pitch, s.air)


# --- fists and feet -----------------------------------------------------------------------------------------------------------
PUNCHES = {  # wind-up, contact, follow-through; fwd is the weight going in
    "straight": ({"turn": -48, "twist": -30, "lean": -2, "bend": 2, "fwd": -0.22, "y": -0.36, **arm("cocked", "right"), **arm("guard", "left")},
                 {"turn": 26, "twist": 34, "lean": 10, "bend": 4, "fwd": 0.55, "y": -0.42, "aim_r": (0.0, 3.7, 4.8), "r_elbow": 3, "r_roll": 0, **arm("chin", "left")},
                 {"turn": 32, "twist": 40, "lean": 13, "bend": 6, "fwd": 0.68, "y": -0.46, "aim_r": (-0.7, 3.55, 4.8), "r_elbow": 10, "r_roll": 10, **arm("chin", "left")}),
    "jab": ({"turn": -36, "twist": -18, "fwd": -0.05, **arm("guard", "right", out=8), **arm("guard", "left")},
            {"turn": -16, "twist": 14, "lean": 8, "bend": 8, "fwd": 0.36, "y": -0.32, "aim_r": (0.0, 4.2, 4.6), "r_elbow": 3, "r_roll": 0, **arm("guard", "left")},
            {"turn": -18, "twist": 12, "lean": 8, "bend": 8, "fwd": 0.34, "y": -0.32, "aim_r": (0.0, 4.1, 4.6), "r_elbow": 14, "r_roll": 0, **arm("guard", "left")}),
    "hook": ({"turn": -54, "twist": -38, "lean": 2, "fwd": -0.1, "y": -0.44, "side": -8, **arm("guard", "left"), "r_raise": 58, "r_out": 58, "r_roll": 30, "r_elbow": 96},
             {"turn": 20, "twist": 24, "lean": 10, "bend": 8, "fwd": 0.55, "y": -0.36, "side": 6, "r_raise": 88, "r_out": 16, "r_roll": 80, "r_elbow": 62, **arm("chin", "left")},
             {"turn": 58, "twist": 48, "lean": 10, "bend": 8, "fwd": 0.42, "y": -0.42, "side": 10, "r_raise": 84, "r_out": -4, "r_roll": 88, "r_elbow": 98, **arm("chin", "left")}),
    "uppercut": ({"turn": -46, "twist": -30, "lean": 18, "bend": 22, "tilt": -6, "side": -14, "fwd": 0.0, "y": -1.0, "nod": -4, "r_raise": -26, "r_out": 14, "r_roll": 0, "r_elbow": 78, **arm("chin", "left")},
                 {"turn": 26, "twist": 28, "lean": -8, "bend": -12, "fwd": 0.6, "y": 0.02, "nod": -16, "r_raise": 104, "r_out": -2, "r_roll": 8, "r_elbow": 66, **arm("guard", "left")},
                 {"turn": 38, "twist": 36, "lean": -13, "bend": -18, "fwd": 0.46, "y": 0.1, "nod": -24, "r_raise": 164, "r_out": -4, "r_roll": 10, "r_elbow": 40, **arm("hip", "left", elbow=80)}),
    "hammer": ({"turn": -34, "twist": -26, "lean": -14, "bend": -20, "fwd": -0.2, "y": -0.04, "nod": 4, "r_raise": 188, "r_out": 16, "r_roll": 0, "r_elbow": 62, **arm("ahead", "left", elbow=20)},
               {"turn": 26, "twist": 26, "lean": 24, "bend": 26, "fwd": 0.42, "y": -0.72, "nod": 18, "r_raise": 72, "r_out": -8, "r_roll": 10, "r_elbow": 16, **arm("hip", "left")},
               {"turn": 32, "twist": 32, "lean": 32, "bend": 34, "fwd": 0.46, "y": -0.92, "nod": 24, "r_raise": 40, "r_out": -14, "r_roll": 10, "r_elbow": 14, **arm("hip", "left")}),
}


@block("fight", "a fist: way = straight, jab, hook, uppercut, hammer; charge holds the wind-up, power scales the weight behind it")
def punch(m: Move, at, hand="right", way="straight", power=1.0, charge=0.0):
    t, (wind, hit, follow) = m.time(at), (_for(hand, q) for q in _pick(PUNCHES, way, "punch"))
    power = max(0.3, min(2.0, power)) * (0.55 if way == "jab" else 1)
    w, r = m.wind(0.10 + 0.12 * power), m.rush(0.05 + 0.045 * power)
    top = t - r
    rows = [(top - charge, "stop", wind)] if charge else []
    rows += [(top, "stop", _more(wind, STANCES[m._stance_at(t)][0], 1.12) if charge else wind), (t, "hit", hit), (t + 0.075, "stop", follow), (t + 0.075 + m.rest(0.05 + 0.13 * power), "stop", _more(follow, STANCES[m._stance_at(t)][0], 0.94))]
    m.act(f"{way} punch", rows, back=m.rest(0.24 + 0.2 * power), moment=t, start=top - charge - w)
    front = "left" if hand == "right" else "right"
    if power > 0.7 and STANCES[m.first][1].fwd - STANCES[m.first][2].fwd > 0.6 and front == "left":
        s = STANCES[m._stance_at(t)][1]
        m.foot("left", top - 0.02, r + 0.02, Spot(s.x, s.fwd + 0.5 * power, yaw=s.yaw), 0.22, "in")
        m.foot("left", t + 0.2 + m.rest(0.14 * power), 0.24, None, 0.14)
    m.pause(t, 0.05 * power if power > 0.6 else 0)
    if power > 0.6:
        m.shake(t, 0.45 * power)
    m.mark("hit", t)


def _more(p: dict, base: dict, k: float) -> dict:
    """The same pose a little further away from the stance, or a little closer."""
    return {c: v if isinstance(v, (tuple, dict)) else base.get(c, 0.0) + (v - base.get(c, 0.0)) * k for c, v in p.items()}


KICKS = {  # body and foot at the chamber and at contact. The foot is given in the air, as (right, up, forward), toes down
    "front": ({"lean": 4, "bend": 10, "fwd": 0.05, "y": -0.12, "turn": 6, **arm("guard")}, (0.35, 1.9, 0.75, 20), {"lean": -22, "bend": 8, "fwd": 0.42, "y": -0.06, "turn": 22, **arm("fists", out=34)}, (0.1, 3.0, 2.35, -48)),
    "round": ({"turn": 6, "twist": -26, "lean": 2, "tilt": 12, "y": -0.16, "fwd": 0.0, "l_raise": 44, "l_out": 26, "l_roll": 20, "l_elbow": 90, "r_raise": 24, "r_out": 60, "r_roll": 0, "r_elbow": 70}, (1.55, 2.0, -0.1, 50), {"turn": 74, "twist": -18, "lean": 0, "tilt": 36, "side": -16, "y": 0.04, "fwd": 0.3, "r_raise": -58, "r_out": 58, "r_elbow": 16, "l_raise": 34, "l_out": 48, "l_roll": 20, "l_elbow": 84}, (0.15, 3.75, 2.3, 60)),
    "low": ({"turn": 2, "twist": -20, "y": -0.3, **arm("guard")}, (1.3, 0.7, -0.4, 40), {"turn": 62, "twist": -16, "tilt": 14, "y": -0.3, "fwd": 0.28, "r_raise": -20, "r_out": 40, "r_elbow": 30, **arm("chin", "left")}, (0.0, 0.95, 2.05, 45)),
    "side": ({"turn": 58, "twist": -34, "tilt": 6, "bend": 16, "y": -0.24, **arm("chin")}, (0.5, 2.1, 0.5, 0), {"turn": 92, "twist": -50, "tilt": 52, "side": 0, "y": 0.0, "fwd": 0.42, **arm("guard", "left"), "r_raise": 6, "r_out": 22, "r_elbow": 40}, (0.1, 3.2, 2.6, -10)),
}


@block("fight", "a leg: way = front, round, side, low, spin (a whole turn first); the other foot carries the body; through=True: it meets nothing, so the leg sweeps on past instead of stopping in the air")
def kick(m: Move, at, leg="right", way="round", power=1.0, charge=0.0, through=False):
    t, spin = m.time(at), way == "spin"
    chamber, a, hit, z = _pick({**KICKS, "spin": KICKS["side"]}, way, "kick")
    chamber, hit = _for(leg, chamber), _for(leg, hit)
    w, r = m.wind(0.16 + 0.08 * power), m.rush(0.11 if not spin else 0.13)
    top = t - r
    yaw = {"front": 0, "round": 60, "low": 50, "side": 86, "spin": 86}[way]
    A, Z = _spot(leg, Spot(a[0], a[2], a[1], yaw * 0.4, a[3])), _spot(leg, Spot(z[0], z[2], z[1], yaw, z[3]))
    if spin:
        s = 1 if leg == "right" else -1
        base = STANCES[m._stance_at(t)][0].get("turn", 0)
        turned = {"turn": -s * 230, "twist": -s * 20, "y": -0.3, "look": -s * 40, **arm("chin")}
        over = {**hit, "turn": -s * 268, "tilt": s * 44, "twist": s * 34}
        if through:  # the arm over the leg swings back against it, out of the picture of the kick
            g = "r" if leg == "right" else "l"
            over |= {f"{g}_raise": -46, f"{g}_out": 44, f"{g}_roll": 0, f"{g}_elbow": 24}
        rows = [(top - w, "stop", {"turn": s * 34, "twist": s * 26, "y": -0.42, **arm("guard")}), (top, "flow", turned), (t, "hit", over), (t + 0.10, "stop", {**over, "tilt": s * 38, "turn": -s * 290}),
                (t + 0.36, "stop", {"turn": -s * 360 + base}), (t + 0.37, "wrap", {})]
        m.flow(top - w, t)
        m.act("spin kick", rows, back=0.3, moment=t, start=top - w - 0.26)
        pivot = other(leg)
        q = STANCES[m._stance_at(t)][1 if pivot == "left" else 2]
        m.foot(pivot, top - w + 0.04, w + r * 0.5, Spot(q.x * 0.4, 0.3, yaw=-s * 170), 0.12)
        m.foot(pivot, t + 0.16, 0.26, None, 0.16)
        m.foot(leg, top - 0.17, 0.17, _spot(leg, Spot(0.3, 0.2, 1.7, 90, 0)), 0.1)
        if through:  # a hook with the heel: up on one side, over at head height, down on the other
            m.foot(leg, top - 0.02, r * 0.5, _spot(leg, Spot(-1.9, 1.4, 3.3, 40, -10)), 0.0, "in")
            m.foot(leg, top - 0.02 + r * 0.5, r * 0.5 + 0.02, _spot(leg, Spot(0.1, 2.7, 4.15, 90, -10)), 0.0, "even")
            m.foot(leg, t, 0.09, _spot(leg, Spot(2.1, 1.6, 3.7, 130, -10)), 0.0, "even")
            m.foot(leg, t + 0.09, 0.3, None, 0.15)
        else:
            m.foot(leg, top, r, _spot(leg, Spot(0.2, 2.6, 3.4, 90, -10)), 0.0, "in")
            m.foot(leg, t + 0.05, 0.36, None, 0.3)
    else:
        rows = [(top - charge, "stop", chamber)] if charge else []
        past = through and way in ("round", "low")
        k = 1 if leg == "right" else -1
        on = {**hit, "turn": hit["turn"] + 46 * k, "twist": hit.get("twist", 0) - 14 * k} if past else _more(hit, STANCES[m._stance_at(t)][0], 1.08)
        rows += [(top, "flow", chamber), (t, "flow" if past else "hit", hit), (t + 0.09, "stop", on), (t + 0.26, "stop", _more(chamber, STANCES[m._stance_at(t)][0], 0.7))]
        m.act(f"{way} kick", rows, back=m.rest(0.34), moment=t, start=top - charge - w)
        m.foot(leg, top - charge - w * 0.75, w * 0.75, A, 0.1, "smooth")
        m.foot(leg, top, r, Z, 0.0, "in")
        if past:
            m.foot(leg, t, 0.09, _spot(leg, Spot(-1.8, 1.5, z[1] - 0.45, yaw + 50, z[3])), 0.0, "even")
            m.foot(leg, t + 0.09, 0.3, None, 0.1)
        else:
            m.foot(leg, t + 0.07, 0.18, A, 0.0, "out")
            m.foot(leg, t + 0.25, 0.24, None, 0.05)
        pivot = other(leg)
        q = STANCES[m._stance_at(t)][1 if pivot == "left" else 2]
        m.foot(pivot, top - 0.06, r + 0.04, Spot(q.x * 0.6, q.fwd * 0.55 + 0.1, yaw=(yaw + 20) * (1 if leg == "right" else -1)), 0.05)
        m.foot(pivot, t + 0.46, 0.2, None, 0.08)
    if not through:
        m.pause(t, 0.055 * power)
        m.shake(t, 0.5 * power)
    m.mark("hit", t)


@block("fight", "arms up against a blow that lands at `at`; push is how far the blow drives the body back")
def block_hit(m: Move, at, hold=0.35, push=0.5):
    t = m.time(at)
    up = {"y": -0.46, "lean": 12, "bend": 14, "nod": 10, "fwd": 0.05, **arm("cover")} if not m.weapon else {"y": -0.42, "lean": 4, "bend": 4, "w_plane": 24, "w_angle": 8, "w_lag": 74, "w_reach": 0.86, "w_high": 0.35, **arm("cover", "left")}
    hurt = up | {"fwd": -0.5 * push, "lean": 2 - 10 * push, "bend": 20, "y": -0.6, "nod": 16}
    m.act("block", [(t - 0.05, "stop", up), (t, "flow", up), (t + 0.07, "stop", hurt), (t + 0.07 + hold, "stop", _more(hurt, STANCES[m._stance_at(t)][0], 0.75))], back=0.36, moment=t, start=t - 0.24)
    m.pause(t, 0.04 * push)
    m.mark("blocked", t)


@block("fight", "both forearms crossed in front of the face against a heavy blow that lands at `at`; the feet slide back with it")
def guard(m: Move, at, power=1.0, hold=0.3):
    t = m.time(at)
    x = {"y": -0.5, "lean": 10, "bend": 12, "nod": 16, "turn": 0, "twist": 0, "l_raise": 78, "r_raise": 84, "l_out": -12, "r_out": -16, "l_roll": 72, "r_roll": 78, "l_elbow": 92, "r_elbow": 88}
    hurt = x | {"lean": -8 * power, "bend": 24, "nod": 26, "y": -0.72, "fwd": -0.3 * power, "l_elbow": 108, "r_elbow": 104}
    m.act("guard", [(t - 0.05, "snap", x), (t, "flow", x), (t + 0.08, "stop", hurt), (t + 0.08 + hold, "stop", _more(hurt, {}, 0.9))], back=0.34, moment=t, start=max(0, t - 0.2))
    if power > 0.9:
        m.go(t + 0.03, 0.34, -1.5 * power, ease="out")
        for side, q in (("left", Spot(-0.62, 0.75, yaw=-6)), ("right", Spot(0.62, -0.55, yaw=-40))):
            m.foot(side, t + 0.03, 0.3, q, 0.03, "out", 6, when=t + 0.37)
    m.pause(t, 0.05 * power)
    m.shake(t, 0.5 * power)
    m.mark("blocked", t)


@block("fight", "a blow from below lands under the chin: the head goes back, the body rises onto the toes, bent like a bow, and hangs there")
def lifted(m: Move, at, power=1.0, hang=0.34):
    t = m.time(at)
    bow = {"lean": -9 * power, "bend": -24, "nod": -58, "fwd": -0.25, "y": 0.2, "l_raise": -18, "r_raise": -30, "l_out": 62, "r_out": 70, "l_elbow": 26, "r_elbow": 18}
    m.act("lifted", [(t, "stop", {}), (t + 0.085, "snap", bow), (t + 0.085 + hang, "stop", {**bow, "lean": -13 * power, "bend": -29, "y": 0.1, "l_raise": -34, "r_raise": -44, "l_out": 74, "r_out": 80})], back=0.4, moment=t + 0.05, start=max(0, t - 0.02))
    for side, x in (("left", -0.5), ("right", 0.5)):
        m.foot(side, t + 0.01, 0.075, Spot(x, 0.1 if x < 0 else -0.25, 0.04, yaw=-x * 16, pitch=46), 0.02)
        m.foot(side, t + 0.1 + hang, 0.24, None, 0.12)
    m.pause(t, 0.07 * power)
    m.shake(t, 0.8 * power)
    m.mark("hurt", t)


@block("fight", "a small jump over something that sweeps along the floor at `at`; high = knees at the chest, over a thrust")
def hop(m: Move, at, high=False, air=0.34):
    t = m.time(at)
    H, A = (2.3, max(air, 0.5)) if high else (1.25, air)
    t0, v = t - A / 2, 4 * H / A
    tuck = {"y": H, "lean": 14, "bend": 26 if high else 16, "nod": 10, "_slope": {"y": (0.0, 0.0)}, **arm("wide", out=62, elbow=40), "l_raise": 40, "r_raise": 40}
    m.act("hop", [(t0 - 0.05, "stop", {"y": -0.8, "lean": 20, "bend": 16, **arm("back")}), (t0, "flow", {"y": 0.05, "lean": 6, "bend": -4, "_slope": {"y": (v, v)}, **arm("wide", out=40, elbow=30)}), (t, "flow", tuck), (t0 + A, "flow", {"y": 0.0, "lean": 8, "bend": 6, "_slope": {"y": (-v, -v)}, **arm("wide", out=50, elbow=30)}), (t0 + A + 0.09, "stop", {"y": -0.9, "lean": 22, "bend": 18, **arm("open")})], back=0.26, moment=t, start=max(0, t0 - 0.16))
    up = 1.35 if high else 0.95
    for side, x in (("left", -0.5), ("right", 0.5)):
        m.foot(side, t0 + 0.01, A * 0.42, Spot(x, 0.75, up, 0, 6, True), 0.0)
        m.foot(side, t0 + A * 0.6, A * 0.4, None, 0.0)
    m.mark("hop", t0)
    m.mark("land", t0 + A)


@block("fight", "a kick out of a run with the whole body behind it, through the air; it lands at `at`, forward studs after the take-off")
def fly_kick(m: Move, at, leg="right", forward=6.0, height=1.5, power=1.4, air=None):
    t = m.time(at)
    A = air or 0.42
    t0, k = t - A, 1 if leg == "right" else -1
    v = 3.2 * height / A
    p = lambda q: _for(leg, q)
    up = p({"y": height * 0.8, "lean": 10, "bend": 20, "turn": 34, "twist": -20, "tilt": 8, "nod": 4, "_slope": {"y": (v * 0.5, v * 0.5)}, **arm("chin")})
    fly = p({"y": height, "turn": 84, "twist": -46, "tilt": 58, "side": 6, "lean": 0, "bend": 0, "nod": 0, "fwd": 0.2, **arm("guard", "left", elbow=120), "r_raise": -24, "r_out": 34, "r_elbow": 20})
    m.act("flying kick", [(t0 - 0.06, "stop", {"y": -0.9, "lean": 30, "bend": 18, **arm("back")}), (t0, "flow", {"y": 0.1, "lean": 16, "bend": 4, "_slope": {"y": (v, v)}, **arm("ahead", elbow=50, out=20)}), (t0 + A * 0.6, "flow", up), (t, "hit", fly), (t + 0.12, "stop", {**fly, "y": height * 0.92}), (t + 0.4, "stop", {"y": -0.95, "lean": 18, "bend": 16, "turn": 20 * k, **arm("open")})], back=0.3, moment=t, start=max(0, t0 - 0.2))
    if forward:
        m.go(t0 - 0.02, A + 0.02, forward, ease="even")
    o = other(leg)
    m.foot(leg, t0, 0.1, _spot(leg, Spot(0.45, -0.7, 0.1, 0, 60, True)), 0.0, "out")
    m.foot(o, t0 - 0.02, A * 0.6, _spot(leg, Spot(-0.2, 0.4, 1.1, 20, 20, True)), 0.0, "out")
    m.foot(leg, t0 + 0.1, A - 0.1 - m.rush(0.09), _spot(leg, Spot(0.4, 0.3, 1.5, 60, 10, True)), 0.0)
    m.foot(leg, t - m.rush(0.09), m.rush(0.09), _spot(leg, Spot(2.55, 0.15, 1.35, 88, 0, True)), 0.0, "in")
    m.foot(o, t + 0.12, 0.26, None, 0.0)
    m.foot(leg, t + 0.16, 0.24, None, 0.1)
    m.pause(t, 0.06 * power)
    m.shake(t, 0.6 * power)
    m.mark("takeoff", t0)
    m.mark("hit", t)


@block("fight", "pushed or landing with speed: the feet slide over the floor for some studs, low, one hand reaching down; back = away from where it faces")
def skid(m: Move, at, back=5.0, seconds=0.6, hand="left", down=False):
    t, T = m.time(at), seconds
    m.let_go(t)
    g = hand[0]
    low = {"y": -1.05, "lean": 34, "bend": 20, "nod": -18, "turn": -26, "twist": -8, "fwd": 0.25, **arm("back", other(hand), out=44, elbow=24), f"{g}_raise": 46, f"{g}_out": 22, f"{g}_roll": 0, f"{g}_elbow": 14}
    m.act("skid", [(t + 0.09, "snap", low), (t + T * 0.7, "stop", {**low, "y": -1.2, "lean": 38}), (t + T, "stop", {**low, "y": -1.0, "lean": 28})], back=0.34, moment=t + 0.05, start=max(0, t - 0.04))
    m.go(t, T, -back, ease="out")
    for side, q in (("left", Spot(-0.78, 1.05, yaw=10)), ("right", Spot(0.78, -0.75, yaw=-52))):
        m.foot(side, t + 0.01, T - 0.01, q, 0.02, "out", 4, when=t + T)
    if down:
        m.hand(hand, t + 0.14, (-0.9 if hand == "left" else 0.9, 0.2, 1.5), hold=T - 0.2, ease_in=0.1)
    m.mark("skid", t)


@block("fight", "out of a crouch straight through somebody: coils low, then the whole body is one line behind one open hand")
def lunge(m: Move, at, hand="right", power=1.0):
    t, h, o = m.time(at), hand[0], other(hand)
    s = 1 if hand == "right" else -1
    begin, top = m.room(t, t - 0.3, t - 0.085)
    coil = {"y": -1.25, "lean": 36, "bend": 22, "nod": -14, "turn": -34 * s, "twist": -30 * s, "fwd": -0.3, f"{h}_raise": -16, f"{h}_out": 16, f"{h}_roll": 0, f"{h}_elbow": 118, f"{h}_wrist": 40, **arm("ahead", o, out=18, elbow=40)}
    line = {"y": -0.42, "lean": 28 + 4 * power, "bend": 8, "nod": -14, "turn": 24 * s, "twist": 26 * s, "fwd": 1.0 + 0.25 * power, "x": 0.1 * s, f"{h}_raise": 92, f"{h}_out": -4, f"{h}_roll": 0, f"{h}_elbow": 0, f"{h}_wrist": 72, **arm("back", o, out=34, elbow=16)}
    m.act("lunge", [(top, "stop", coil), (t, "hit", line), (t + 0.12, "stop", {**line, "fwd": line["fwd"] + 0.25, "lean": line["lean"] + 3}), (t + 0.3 + 0.08 * power, "stop", {**line, "fwd": line["fwd"] + 0.2})], back=0.34, moment=t, start=begin)
    front, back_ = ("left", "right") if s > 0 else ("right", "left")
    m.foot(front, top, t - top, Spot(-0.55 * s, 1.75, yaw=-4 * s), 0.16, "in")
    m.foot(back_, top + 0.02, t - top, Spot(0.5 * s, 0.05, yaw=-20 * s, pitch=-48), 0.05, "in")
    for f in (front, back_):
        m.foot(f, t + 0.36 + 0.08 * power, 0.26, None, 0.16)
    m.pause(t, 0.06 * power)
    m.shake(t, 0.7 * power)
    m.mark("hit", t)


def shown(m: Move, show: int) -> dict:
    """How somebody opens up to the camera's side for a blow: the front turned there, the arm on that side behind the back."""
    if not show:
        return {}
    near = "left" if show > 0 else "right"
    return {"turn": 30 * show, "look": -14 * show, **(arm("back", near, out=46, elbow=28) if near == "left" or not m.weapon else {})}


@block("fight", "struck so hard that it flies: thrown back through the air for some studs (back; for a wall as far as the wall is); land = feet, back, wall; turn over = whole turns in the air")
def launched(m: Move, at, back=None, height=2.0, air=0.6, land="feet", turns=0, power=1.5, show=0, begun=False):
    t, A = m.time(at), air
    m.let_go(t)
    end = t + A
    if land == "wall" and hasattr(m, "wall_behind"):  # in a scene the wall is really there
        far = m.wall_behind(t)
        if far is None or far < 2 or abs((back or far) - far) > 0.8:
            m.told.append(("no-wall", f"it flies into a wall at {end:.2f} s, but " + ("behind it there is none." if far is None else f"the wall behind it is {max(0.0, far):.1f} studs away" + (f", not {back:g}." if back else ".")), "Leave `back` out and stand in front of a wall made with f.box, or land=\"feet\"."))
        else:
            m.shot.own.append({"id": "wall", "t": end, "who": m.who.id, "power": power})
        back = back or (far if far and far >= 2 else None)
    back = back or 10.0
    v = 4 * height / A
    dent = {"y": 0.12, "lean": 16, "bend": 46, "nod": 26, "fwd": -0.55, **arm("wide", out=62, elbow=30)}  # the body is bent round the fist before it leaves the ground
    fold = {"y": height * 0.4, "lean": 14, "bend": 44, "nod": 34, "fwd": -0.3, **arm("ahead", out=14, elbow=16)}
    fly = {"y": height, "lean": 14, "bend": 46, "nod": 36, "fwd": -0.2, **arm("ahead", out=22, elbow=10), "_slope": {"y": (0.0, 0.0)}}
    spin = -360 * turns
    if land == "feet":
        rows = [(t, "stop", shown(m, show)), (t + 0.045, "snap", dent | shown(m, show)), (t + 0.10, "flow", fold), (t + A * 0.5, "flow", {**fly, "lean": spin * 0.5 + (0 if turns else 14)}), (end, "flow", {"y": -0.35, "lean": spin + 24, "bend": 20, "nod": -12, "_slope": {"y": (-v, -v)}, **arm("wide", out=54, elbow=30)})]
        rows += [(end + 0.09, "stop", {"y": -1.35, "lean": spin + 40, "bend": 26, "nod": -26, **arm("back", out=50)})] + ([(end + 0.1, "wrap", {"y": -1.35, "lean": 40, "bend": 26, "nod": -26, **arm("back", out=50)})] if turns else []) + [(end + 0.36, "stop", {"y": -1.2, "lean": 34, "bend": 22, "nod": -24, **arm("back", out=40)})]
    elif land == "wall":  # flat against it, arms and legs thrown wide, a moment stuck in it, and only then the weight comes back
        slam = {"y": height * 0.55, "lean": -6, "bend": -14, "nod": -34, "fwd": -0.12, **arm("wide", out=78, elbow=26)}
        stuck = {**slam, "bend": 10, "nod": 30, "y": height * 0.5, "l_out": 70, "r_out": 62, "l_raise": 40, "r_raise": 50, "l_elbow": 34, "r_elbow": 44}
        s0 = 0.26 + 0.12 * power
        sit = {"y": -1.75, "lean": -14, "bend": 26, "nod": 30, "l_raise": 20, "r_raise": 26, "l_out": 34, "r_out": 40, "l_elbow": 14, "r_elbow": 10}
        rows = [(t, "stop", shown(m, show)), (t + 0.045, "snap", dent | shown(m, show)), (t + 0.10, "flow", fold), (t + A * 0.5, "flow", fly), (end, "hit", slam), (end + 0.1, "stop", stuck), (end + s0, "stop", {**stuck, "y": height * 0.44, "nod": 34}), (end + s0 + 0.3, "hit", sit), (end + s0 + 0.42, "stop", {**sit, "y": -1.6, "bend": 34, "nod": 44}), (end + s0 + 0.62, "stop", {**sit, "y": -1.8, "bend": 28, "nod": 38})]
        m.stays = True
    else:
        _pick({"feet": 1, "back": 1, "wall": 1}, land, "landing")
        flat = {"lean": -90, "bend": -3, "nod": -80, "y": -2.6, "l_raise": 10, "r_raise": 24, "l_out": 62, "r_out": 74, "l_elbow": 14, "r_elbow": 34}
        rows = [(t, "stop", shown(m, show)), (t + 0.045, "snap", dent | shown(m, show)), (t + 0.10, "flow", fold), (t + A * 0.5, "flow", {**fly, "lean": -60}), (end, "hit", {**flat, "nod": -20, "bend": 10}), (end + 0.12, "flow", {**flat, "y": -2.0, "bend": 16, "nod": -30, "l_raise": 40, "r_raise": 50}), (end + 0.28, "hit", flat), (end + 0.7, "stop", flat)]
        m.stays = True
    if begun:  # the picture starts in the middle of it: thrown there since the last one
        rows = [(t, "flow", {**fly, "y": height * 0.9}), *(q for q in rows if q[0] > t + 0.11)]
    m.act("launched", rows, back=0.4 if land == "feet" else None, moment=t + 0.05, start=max(0, t - 0.01))
    m.go(t + 0.07, A - 0.04, -back, ease="even")
    if land == "back":
        m.go(end, 0.35, -back * 0.16, ease="out")
    for side, x in (("left", -0.5), ("right", 0.5)):
        s = 1 if x > 0 else -1
        m.foot(side, t + 0.07, 0.07, Spot(x, 1.05, 0.5, 0, -10, True), 0.0, "out")
        m.foot(side, t + 0.13, A * 0.5, Spot(x * 1.1, 1.75 if s > 0 else 1.45, 1.15 if s > 0 else 0.8, 0, 10, True), 0.0)
        if land == "feet":
            m.foot(side, end - A * 0.3, A * 0.3, Spot(x * 1.5, 0.7 if s < 0 else -0.65, yaw=-20 * s), 0.0)
        elif land == "wall":
            m.foot(side, end - A * 0.25, A * 0.25, Spot(x * 1.7, 0.3 if s > 0 else 0.1, 0.15, -14 * s, -24, True), 0.0, "in")
            m.foot(side, end + s0 + 0.04, 0.26, Spot(x * 1.2, 1.5 + 0.2 * s, yaw=-14 * s, pitch=-10), 0.0, "in", when=end + s0 + 0.3)
        else:
            m.foot(side, end - 0.05, 0.2, Spot(x * 1.2, 0.0, 0.1, -10 * s, -40, True), 0.0)
    m.flow(t + 0.08, end)
    m.shake(end, 0.4 * power)
    m.mark("launched", t)
    m.mark("land", end)


@block("weapon", "turn what is held round in the hand; way = front (a wheel before the body), side (a wheel beside it), over (round over the head)")
def twirl(m: Move, at, seconds=0.8, turns=2, way="front", hand_high=0.0):
    """The arm is stretched and the other hand lets go, so that nothing of the body is inside the wheel."""
    _armed(m, "twirl")
    t, T = m.time(at), seconds
    long = max(along + size[2] / 2 for size, along, _ in WEAPONS[m.weapon][0]) > 3.4
    base = _pick({"front": {"w_plane": 90, "w_turn": 90, "w_ahead": 2.0, "w_side": 0.7, "w_high": (0.75 if long else 0.15) + hand_high, "turn": 4, "twist": 6, "lean": -5, "bend": -3},
                  "side": {"w_plane": 90, "w_turn": 0, "w_ahead": 0.9, "w_side": 2.6, "w_high": (0.7 if long else 0.1) + hand_high, "turn": 10, "twist": -14, "lean": 0, "bend": 0, "tilt": 3},
                  "over": {"w_plane": 0, "w_turn": 0, "w_ahead": 0.3, "w_side": 0.7, "w_high": 2.15 + hand_high, "turn": -8, "twist": -6, "lean": -3, "bend": -5, "nod": -12}}, way, "way to twirl")
    body = {"y": -0.2 if long else -0.34, "w_hold": 1, "w_reach": 0.0, "w_angle": 0, "w_free": 1, **base, **arm("back", "left", out=46, elbow=36)}
    n = max(3, round(4 * turns))
    rows = [(t + T * i / n, "stop" if i in (0, n) else "flow", {**body, "w_lag": 360 * turns * i / n, "side": 5 * math.sin(2 * math.pi * i / n), "y": body["y"] - 0.12 * math.sin(math.pi * i / n) ** 2, "twist": base["twist"] + 9 * math.sin(4 * math.pi * i / n)}) for i in range(n + 1)]
    m.act("twirl", rows + [(t + T + 0.005, "wrap", {**body, "w_lag": 0})], back=0.24, moment=t, start=max(0, t - 0.2))
    if way != "over" and STANCES[m._stance_at(t)][1].fwd > 0.5:
        m.foot("left", max(0, t - 0.2), 0.18, Spot(-0.6, 0.35, yaw=4), 0.1)
        m.foot("left", t + T + 0.02, 0.2, None, 0.1)
    m.flow(t - 0.17, t + T + 0.2)
    m.mark("twirl", t)


@block("fight", "a heavy foot comes down on a place in front; at is when it lands")
def stomp(m: Move, at, leg="right", forward=2.0, power=1.2):
    t = m.time(at)
    p = lambda q: _for(leg, q)
    m.act("stomp", [(t - 0.12, "stop", p({"y": -0.1, "lean": -10, "bend": 14, "turn": 8, "nod": 24, **arm("open", out=44)})), (t, "hit", p({"y": -0.42, "lean": 16, "bend": 16, "fwd": 0.7, "nod": 20, **arm("back", out=40)})), (t + 0.2, "stop", p({"y": -0.5, "lean": 19, "bend": 18, "fwd": 0.8, "nod": 18, **arm("back", out=36)}))], back=0.3, moment=t, start=max(0, t - 0.36))
    m.foot(leg, t - 0.34, 0.24, _spot(leg, Spot(0.5, 1.4, 1.5, 0, -12)), 0.1)
    m.foot(leg, t - 0.09, 0.09, _spot(leg, Spot(0.45, forward, yaw=0)), 0.0, "in")
    m.pause(t, 0.03 * power)
    m.shake(t, 0.5 * power)
    m.mark("stomp", t)


@block("moving", "up a wall in some steps, over backwards or forwards in the air, and down; side = the wall is on the left or right; at is the first step on it")
def wall_run(m: Move, at, side="right", out=5.5, height=5.0, seconds=0.45, air=0.5, forward=6.0, turns=1):
    t, T = m.time(at), seconds
    k = 1 if side == "right" else -1  # tilt is positive to the left: feet to a wall on the right mean leaning left
    side_on = {"tilt": 62 * k, "lean": 14, "bend": 10, "nod": -6, "look": 20 * k}
    rows = [(t - 0.08, "stop", {"y": -0.7, "lean": 26, "bend": 14, **arm("back")}), (t, "flow", {"y": 0.4, **side_on, "tilt": 30 * k, **arm("open", elbow=80)}), (t + T * 0.5, "flow", {"y": height * 0.62, **side_on, "l_raise": 50, "r_raise": -30, "l_elbow": 80, "r_elbow": 80}), (t + T, "flow", {"y": height, **side_on, "tilt": 80 * k, "l_raise": -30, "r_raise": 50, "l_elbow": 80, "r_elbow": 80}),
            (t + T + air * 0.5, "flow", {"y": height * 0.95, "tilt": 20 * k, "lean": 190 * turns, "bend": 34, "nod": 10, **arm("fold", elbow=70)}), (t + T + air, "flow", {"y": -0.2, "tilt": 0, "lean": 360 * turns + 20, "bend": 16, **arm("wide", out=60)}), (t + T + air + 0.1, "stop", {"y": -1.3, "tilt": 0, "lean": 360 * turns + 34, "bend": 26, "nod": -18, **arm("open", out=60)}), (t + T + air + 0.105, "wrap", {"y": -1.3, "lean": 34, "bend": 26, "nod": -18, **arm("open", out=60)})]
    m.act("wall run", rows, back=0.34, moment=t, start=max(0, t - 0.24))
    m.go(t - 0.16, 0.16, forward * 0.1, out * k, ease="in")
    m.go(t, T, forward * 0.55, 0, ease="even")
    m.go(t + T, air, forward * 0.35, -out * k, ease="even")
    legs = ("left", "right") if side == "right" else ("right", "left")
    n = 4
    for i in range(n):
        f = legs[i % 2]
        x = -0.42 if f == "left" else 0.42
        m.foot(f, max(0, t - 0.1 + T * i / n), T / n * 0.9, Spot(x, 0.95, 0.35, 0, -10, True), 0.0)
        m.foot(f, t - 0.1 + T * (i + 1) / n, T / n * 0.8, Spot(x, -0.7, 0.2, 0, 30, True), 0.0)
    for f, x in (("left", -0.45), ("right", 0.45)):
        m.foot(f, t + T + 0.05, air * 0.4, Spot(x, 0.7, 1.0, 0, 10, True), 0.0)
        m.foot(f, t + T + air * 0.62, air * 0.38, None, 0.0)
    m.flow(t - 0.1, t + T + air)
    m.mark("wall", t)
    m.mark("land", t + T + air)


@block("moving", "from the back onto the feet in one go: the legs swing over, the hands push, the body flies up; at is when the feet land")
def kip_up(m: Move, at, seconds=0.5):
    t, T = m.time(at), seconds
    ball = {"y": -2.0, "lean": -128, "bend": 40, "nod": -10, "l_raise": 172, "r_raise": 172, "l_out": 10, "r_out": 10, "l_elbow": 110, "r_elbow": 110}
    m.act("kip up", [(t - T * 0.62, "stop", ball), (t - T * 0.25, "flow", {"y": -0.9, "lean": -62, "bend": -34, "nod": -30, **arm("up", elbow=20)}), (t, "hit", {"y": -0.95, "lean": -6, "bend": -20, "nod": 0, "fwd": 0.2, **arm("up", out=40, elbow=20)}), (t + 0.12, "stop", {"y": -1.05, "lean": 20, "bend": 18, **arm("open", out=40)})], back=0.3, moment=t, start=max(0, t - T))
    for side, x in (("left", -0.45), ("right", 0.45)):
        m.foot(side, max(0, t - T), T * 0.38, Spot(x, 1.35, 1.5, 0, 0, True), 0.0)
        m.foot(side, t - T * 0.6, T * 0.6, Spot(x * 1.3, 0.35 if x < 0 else -0.15, yaw=-10 * x), 0.0, "in")
    m.go(t - T * 0.6, T * 0.6, 1.6, ease="even")
    m.mark("land", t)


@block("fight", "get out of the way: way = back, left, right, duck; at is when the blow passes")
def dodge(m: Move, at, way="back", far=1.0):
    t = m.time(at)
    S = STANCES[m._stance_at(t)]
    if way == "duck":
        low = {"y": -1.5, "lean": 28, "bend": 26, "nod": -12, "fwd": -0.4, **arm("open", "left", elbow=18, out=26), "l_raise": 52, **arm("back", "right", out=44)}  # a hand near the floor and one out behind: the face stays free
        m.act("duck", [(t - 0.06, "snap", low), (t + 0.14, "stop", _more(low, S[0], 1.03))], back=0.3, moment=t, start=t - 0.22)
    else:
        s = _pick({"back": 0, "left": 1, "right": -1}, way, "way to dodge")
        lean = {"lean": -26, "bend": -10, "nod": -12, "y": -0.36, "fwd": -0.35, **arm("open", out=52, elbow=26), "l_raise": 34, "r_raise": 34} if not s else {"tilt": 24 * s, "side": 18 * s, "y": -0.5, "x": -0.35 * s, "lean": 8, "cock": -8 * s, **arm("open", out=56, elbow=34), "l_raise": 30, "r_raise": 30}  # the hands stay under the chin: the face is what shows how close it was
        d = 2.2 * far
        m.go(t - 0.2, 0.3, *((-d, 0) if not s else (0, -d * s)), ease="out")
        m.act("dodge", [(t - 0.24, "stop", {"y": -0.55, "lean": 10 if not s else 6, "tilt": -8 * s, **arm("open", elbow=70)}), (t, "flow", lean), (t + 0.14, "stop", _more(lean, S[0], 0.8))], back=0.32, moment=t, start=t - 0.36)
        first, last = ("right", "left") if way != "left" else ("left", "right")
        m.foot(first, t - 0.22, 0.2, None, 0.3)
        m.foot(last, t - 0.16, 0.24, None, 0.34)
    m.mark("dodge", t)


@block("fight", "a blow lands on this character: at the head, the body or the back, from the front, left or right; power 2 staggers")
def hurt(m: Move, at, where="head", power=1.0, side="front", show=0):
    """show = 1 or -1: the left or the right side looks at the camera, so the front turns there and that arm stays out of the way while the blow lands."""
    t, seen = m.time(at), shown(m, show)
    s = _pick({"front": 0, "left": -1, "right": 1}, side, "side")  # a blow from the left turns the body to its right
    p = 0.6 + 0.5 * power
    if where == "head":
        a = {"lean": -10 * p, "bend": -22 * p, "nod": -34 * p, "look": 46 * s * p, "twist": 26 * s * p, "side": 14 * s, "fwd": -0.3 * p, "y": -0.16, **arm("open", out=34 + 12 * p, elbow=54)}
        b = {"lean": 4, "bend": 14 * p, "nod": 22, "look": 14 * s, "twist": 12 * s, "fwd": -0.35 * p, "y": -0.36, **arm("open", out=20, elbow=70)}
    elif where == "body":
        a = {"lean": 13 * p, "bend": 30 * p, "nod": 24 * p, "twist": 18 * s, "fwd": -0.55 * p, "y": -0.34, **arm("wide", out=58, elbow=34)}  # the arms fly apart: what hit the body is to be seen
        b = {"lean": 14 * p, "bend": 32 * p, "nod": 30, "fwd": -0.5 * p, "y": -0.52, **arm("fold", elbow=118)}
    else:
        _pick({"head": 1, "body": 1, "back": 1}, where, "place")
        a = {"lean": 6, "bend": -30 * p, "nod": -30, "fwd": 0.5 * p, "y": -0.2, **arm("back", out=52)}
        b = {"lean": 18, "bend": 18 * p, "nod": 20, "fwd": 0.42 * p, "y": -0.45, **arm("open", out=30)}
    m.act("hurt", [(t, "stop", seen), (t + 0.045, "snap", a | seen), (t + 0.13, "stop", _more(a, {}, 0.94) | seen), (t + 0.34 * p, "stop", b), (t + 0.5 * p, "stop", _more(b, {}, 0.85))], back=0.42, moment=t + 0.05, start=max(0, t - 0.02))
    if power > 1.2:
        d = -1 if where != "back" else 1
        first, last = ("right", "left") if d < 0 else ("left", "right")  # it stumbles after its own weight
        m.go(t + 0.07, 0.46, 1.4 * p * d)
        m.foot(first, t + 0.03, 0.2, None, 0.26)
        m.foot(last, t + 0.14, 0.3, None, 0.26)
    m.pause(t + 0.045, 0.05 * power)  # it hangs where the body is bent round the fist, not where the fist only touches it
    m.mark("hurt", t)


@block("fight", "a blow that takes the feet away: thrown back through the air onto the floor; power is how far. Follow it with get_up, or leave it down")
def knock_down(m: Move, at, power=1.0, stay=0.6):
    t, air = m.time(at), 0.42 + 0.14 * power
    land = t + air
    fly = {"lean": -46, "bend": 26, "nod": 34, "y": 0.9 + 0.6 * power, **arm("ahead", out=16, elbow=18)}
    down = {"lean": -90, "bend": -3, "nod": -80, "y": -2.6, "l_raise": 10, "r_raise": 24, "l_out": 62, "r_out": 74, "l_elbow": 14, "r_elbow": 34}
    hop = down | {"lean": -80, "y": -1.7, "bend": 14, "nod": -50, "l_raise": 50, "r_raise": 60, "l_out": 50, "r_out": 60}
    m.act("knock-down", [(t, "stop", {}), (t + 0.06, "snap", {"lean": -4, "bend": 40, "nod": 30, "fwd": -0.3, "y": 0.1, **arm("ahead")}), (t + air * 0.5, "flow", fly), (land, "hit", down), (land + 0.11, "stop", hop), (land + 0.24, "hit", down), (land + 0.25 + stay, "stop", down)], back=None, moment=land, start=max(0, t - 0.02))
    m.go(t + 0.03, air + 0.25, -(3.2 + 2.4 * power), ease="out")
    for side, x, late in (("left", -0.6, 0), ("right", 0.55, 0.02)):
        m.foot(side, t + late, 0.2, Spot(x, 0.75, -0.42, 0, -10, True), 0.0)
        m.foot(side, land - 0.12, 0.16, Spot(x * 1.2, 0.12, -1.62, x * 24, 18, True), 0.0)
    m.pause(t + 0.06, 0.06 * power)
    m.shake(t + 0.06, 0.7 * power)
    m.shake(land, 0.6 * power)
    m.mark("hurt", t)
    m.mark("floor", land)
    m.stays = True


@block("fight", "from lying on the back to standing again; way = push (over the side) or kip (a spring up)")
def get_up(m: Move, at, seconds=1.1, way="push"):
    t = m.time(at)
    m.stays = False
    S = STANCES[m._stance_at(t + seconds)]
    if way == "kip":
        T = min(seconds, 0.9)
        rows = [(t + T * 0.36, "stop", {"lean": -128, "bend": 34, "nod": -20, "y": -2.3, **arm("up", elbow=60)}), (t + T * 0.62, "flow", {"lean": -34, "bend": -30, "nod": 10, "y": -0.3, "fwd": 0.6, **arm("up", out=30)}), (t + T, "hit", {"y": -0.9, "lean": 26, "bend": 20, "fwd": 0.2, **arm("open", out=40)})]
        for side, x in (("left", -0.5), ("right", 0.5)):
            m.foot(side, t, T * 0.36, Spot(x, 0.6, 0.55, 0, 40, True), 0.0)
            m.foot(side, t + T * 0.36, T * 0.6, None, 0.2, "in")
        m.act("kip up", rows, back=0.34, moment=t + T, start=t)
        m.go(t + T * 0.3, T * 0.6, 1.4)
        m.mark("land", t + T)
    else:
        _pick({"push": 1, "kip": 1}, way, "way to get up")
        T = seconds
        rows = [(t + T * 0.26, "stop", {"lean": -52, "bend": 30, "turn": -14, "tilt": -20, "nod": 10, "y": -2.3, **arm("back", "right", out=34, elbow=10), **arm("open", "left")}), (t + T * 0.55, "flow", {"lean": 34, "bend": 26, "turn": -12, "y": -1.45, "nod": 12, "fwd": 0.2, "r_raise": 46, "r_out": 12, "r_elbow": 10, "l_raise": 62, "l_out": 4, "l_roll": 40, "l_elbow": 60}),
                (t + T * 0.8, "flow", {"lean": 24, "bend": 20, "y": -0.7, "nod": 8, **arm("open", elbow=40)}), (t + T, "stop", {"y": S[0].get("y", 0) - 0.12, "bend": 6, **arm("hang")})]
        m.foot("left", t + T * 0.04, T * 0.24, Spot(-0.55, 0.95, yaw=6), 0.2)
        m.foot("right", t + T * 0.16, T * 0.28, Spot(0.6, -0.5, yaw=-24), 0.3)
        m.foot("left", t + T * 0.7, T * 0.22, None, 0.12)
        m.foot("right", t + T * 0.9, T * 0.2, None, 0.12)
        m.act("get up", rows, back=0.3, moment=t + T * 0.8, start=t)
    m.mark("up", t + (T if way != "kip" else min(seconds, 0.9)))


@block("fight", "a last fall: way = back, knees (first the knees, then the face); it stays down")
def die(m: Move, at, way="knees", seconds=1.5):
    t = m.time(at)
    if way == "back":
        return knock_down(m, at, 0.5, 0.6)
    _pick({"back": 1, "knees": 1}, way, "way to fall")
    T = seconds
    knees = {"y": -1.42, "lean": 4, "bend": 18, "nod": 34, "fwd": -0.1, **arm("hang", elbow=8)}
    flat = {"y": -2.7, "lean": 90, "bend": 2, "nod": 82, "look": 0, "cock": 0, "fwd": 0.9, "l_raise": 128, "r_raise": 40, "l_out": 34, "r_out": 30, "l_elbow": 34, "r_elbow": 12}
    m.act("die", [(t + 0.1, "snap", {"bend": 30, "nod": 26, "lean": 8, "y": -0.3, **arm("fold")}), (t + T * 0.26, "stop", {"bend": 22, "nod": 30, "lean": 6, "y": -0.42, "x": 0.12, "side": 8, **arm("fold", elbow=96)}), (t + T * 0.46, "hit", knees), (t + T * 0.52, "stop", _more(knees, {}, 1.03)), (t + T * 0.72, "stop", knees | {"bend": 12, "side": -8, "nod": 38}), (t + T, "hit", flat), (t + T + 0.5, "stop", flat)], back=None, moment=t + T, start=max(0, t - 0.02))
    for side, x in (("left", -0.62), ("right", 0.62)):
        m.foot(side, t + T * 0.28 + (0.04 if x > 0 else 0), T * 0.18, Spot(x, -0.95, 0.03, yaw=-x * 10, pitch=74), 0.05)
        m.foot(side, t + T * 0.76, T * 0.24, Spot(x, -0.6, 0.12, yaw=-x * 20, pitch=88), 0.0)
    m.shake(t + T, 0.35)
    m.stays = True
    m.mark("knees", t + T * 0.46)
    m.mark("floor", t + T)


# --- weapons -------------------------------------------------------------------------------------------------------------------
# way: (plane, angle at the top of the wind-up, at contact, after it, body wound up, body at contact, body after)
WAYS = {
    "down": (52, 142, -4, -112, {"turn": -48, "twist": -34, "lean": -6, "bend": -8, "fwd": -0.25, "y": -0.2, "side": -6}, {"turn": 16, "twist": 14, "lean": 15, "bend": 14, "fwd": 0.45, "y": -0.52}, {"turn": 38, "twist": 38, "lean": 22, "bend": 22, "fwd": 0.55, "y": -0.72}),
    "across": (6, 138, 4, -122, {"turn": -56, "twist": -42, "lean": 2, "bend": 0, "fwd": -0.2, "y": -0.4}, {"turn": 12, "twist": 10, "lean": 10, "bend": 8, "fwd": 0.4, "y": -0.46}, {"turn": 46, "twist": 46, "lean": 10, "bend": 8, "fwd": 0.5, "y": -0.5}),
    "back": (10, -128, -4, 122, {"turn": 36, "twist": 44, "lean": 6, "bend": 8, "fwd": 0.05, "y": -0.42}, {"turn": -2, "twist": -4, "lean": 10, "bend": 6, "fwd": 0.42, "y": -0.44}, {"turn": -40, "twist": -36, "lean": 4, "bend": -2, "fwd": 0.45, "y": -0.36}),
    "up": (-46, 128, 14, -116, {"turn": -48, "twist": -34, "lean": 14, "bend": 20, "side": -14, "fwd": -0.05, "y": -0.85}, {"turn": 8, "twist": 10, "lean": 4, "bend": 2, "fwd": 0.36, "y": -0.3}, {"turn": 30, "twist": 30, "lean": -10, "bend": -14, "fwd": 0.4, "y": 0.0}),
    "over": (89, 158, 6, -56, {"turn": -16, "twist": -10, "lean": -14, "bend": -20, "fwd": -0.25, "y": 0.02, "nod": 2}, {"turn": 0, "twist": 2, "lean": 24, "bend": 24, "fwd": 0.5, "y": -0.7, "nod": 12}, {"turn": 2, "twist": 6, "lean": 34, "bend": 34, "fwd": 0.52, "y": -1.0, "nod": 20}),
}


def _armed(m: Move, what: str) -> tuple[bool, float]:
    if not m.weapon:
        how = f's.put({m.who.id}, ..., weapon="sword"); hands stay empty from shot to shot until they are given something' if hasattr(m, "who") else f'Move("{m.id}", weapon="sword")'
        raise FlameError(f"{what} needs something to swing.", "no-weapon", fix=f"Say what is held: {how}. There is: " + ", ".join(WEAPONS))
    return WEAPONS[m.weapon][1] == 2, m.weight


@block("weapon", "a cut: way = down, up, across, back (left to right), over (straight down); step puts a foot into it, charge holds the wind-up, high moves the whole cut up or down, stopped = something hard stops it and it springs back")
def slash(m: Move, at, way="down", power=1.0, charge=0.0, step=True, high=0.0, stopped=False):
    two, W = _armed(m, "slash")
    t = m.time(at)
    plane, a0, a1, a2, wound, hit, after = _pick(WAYS, way, "cut")
    w, r = m.wind(0.17 + 0.09 * power), m.rush(0.075 + 0.05 * power)
    out = 1.5 if not two else 1.28
    begin, top = m.room(t, t - r - charge - w, t - r)
    sgn = 1 if a0 > a2 else -1
    off = lambda name, **k: {} if two else arm(name, "left", **k)
    hi = {"over": 0.35, "down": 0.1, "up": -0.3}.get(way, 0.0) - (0.15 if two else 0)
    wound, hit, after = ({**q, "y": min(0.1, q["y"] + 0.35 * high)} for q in (wound, hit, after))
    P0 = {**wound, "w_plane": plane, "w_angle": a0 if not two else a0 * 0.86, "w_lag": 62 * sgn, "w_reach": 1.12, "w_high": hi + high * 0.7, **(off("back", out=50) if way == "back" else off("ahead", elbow=24, out=10))}
    P1 = {**hit, "w_plane": plane, "w_angle": a1, "w_lag": 6 * sgn, "w_reach": out, "w_high": hi * 0.6 + high, **(off("back", out=62) if way == "back" else off("open", out=52))}
    P2 = {**after, "w_plane": plane, "w_angle": a2 if not two else a2 * 0.84, "w_lag": -46 * sgn, "w_reach": 1.16, "w_high": hi * 0.4 - 0.1 + high * 0.8, **off("back")}
    if stopped:  # the edge arrives slanted, not stretched out, and nothing follows through
        P1 = {**P1, "w_lag": 52 * sgn, "w_angle": a1 + 4 * sgn, "y": P1["y"] + 0.1, "w_high": P1["w_high"] + 0.1}
        P2 = {**P1, "w_angle": a1 + 34 * sgn, "w_lag": 66 * sgn, "w_reach": 1.2, "w_high": P1["w_high"] + 0.25, "fwd": P1["fwd"] - 0.4, "lean": P1["lean"] - 14, "bend": P1["bend"] - 6, "turn": P1["turn"] - 14 * sgn, "twist": P1["twist"] - 12 * sgn}
    m.edge_was = (1.0 if a2 > 0 else -1.0, t)  # the side this cut ends on
    base = STANCES[m._stance_at(t)][0]
    rows = [(top - charge, "stop", P0)] if charge else []
    rows += [(top, "stop", _more(P0, base, 1.05) if charge else P0), (t, "hit", P1), (t + r * 1.15, "stop", P2), (t + r * 1.15 + m.rest(0.09 + 0.08 * power), "stop", {**P2, "w_angle": P2["w_angle"] - 9 * sgn, "w_lag": -30 * sgn} if not stopped else P2)]
    m.act(f"slash {way}", rows, back=m.rest(0.34 + 0.12 * power), moment=t, start=begin)
    if step:
        s = STANCES[m._stance_at(t)][1]
        m.foot("left", top - 0.03, t - top + 0.03, Spot(s.x, s.fwd + 0.55 * power, yaw=s.yaw), 0.3, "in")
        m.foot("left", t + m.rest(0.42), 0.28, None, 0.16)
    m.flow(begin, t + r * 1.15)
    m.pause(t, 0.05 * power * W)
    m.shake(t, 0.4 * power * W)
    m.mark("swing", top + r * 0.3)
    m.mark("hit", t)


@block("weapon", "a thrust with the point first; hold keeps it out, for a point that is stuck")
def stab(m: Move, at, power=1.0, charge=0.0, hold=0.14):
    two, W = _armed(m, "stab")
    t = m.time(at)
    w, r = m.wind(0.17 + 0.08 * power), m.rush(0.07 + 0.03 * power)
    begin, top = m.room(t, t - r - charge - w, t - r)
    off = lambda name, **k: {} if two else arm(name, "left", **k)
    P0 = {"turn": -58, "twist": -34, "lean": 0, "bend": 2, "fwd": -0.35, "y": -0.52, "w_plane": 0, "w_angle": 78, "w_lag": -78 + 92, "w_reach": 0.8, "w_high": -0.2, **off("ahead", elbow=14)}
    P0 |= {"w_lag": 4}
    P1 = {"turn": 8, "twist": 8, "lean": 18, "bend": 12, "fwd": 0.75, "y": -0.62, "w_plane": 0, "w_angle": -6 if not two else 0, "w_lag": -6, "w_reach": 1.66 if not two else 1.42, "w_high": 0.0, **off("back", out=34)}
    rows = [(top - charge, "stop", P0)] if charge else []
    rows += [(top, "stop", P0), (t, "snap", P1), (t + 0.14, "stop", {**P1, "fwd": 0.8, "lean": 20}), *([(t + hold, "stop", {**P1, "fwd": 0.84, "lean": 21})] if hold > 0.2 else [])]
    m.act("stab", rows, back=m.rest(0.4), moment=t, start=begin)
    s = STANCES[m._stance_at(t)][1]
    m.foot("left", top - 0.03, t - top + 0.03, Spot(s.x, s.fwd + 0.8 * power, yaw=s.yaw), 0.26, "in")
    m.foot("left", t + 0.16 + hold, 0.26, None, 0.14)
    m.pause(t, 0.05 * power * W)
    m.shake(t, 0.4 * power * W)
    m.mark("hit", t)


@block("weapon", "a whole turn with the blade out; turns = 1, 2, 3")
def spin_slash(m: Move, at, turns=1, seconds=None, high=0.0):
    two, W = _armed(m, "spin_slash")
    t, n = m.time(at), max(1, min(4, int(turns)))
    T = seconds or m.rush(0.34) * n + 0.08
    a, z = t - T * 0.5, t + T * 0.5
    blade = {"w_plane": 4, "w_angle": 30, "w_lag": 26, "w_reach": 1.5 if not two else 1.3, "w_high": -0.1 + high, **({} if two else arm("wide", "left"))}
    wind = {"turn": -52, "twist": -40, "y": -0.6, "lean": 8, "w_plane": 6, "w_angle": 120, "w_lag": 50, "w_reach": 1.1, **({} if two else arm("ahead", "left", elbow=30))}
    d = 360 * n
    base = STANCES[m._stance_at(z)][0].get("turn", 0)
    m.act("spin slash", [(a, "stop", wind), (a + T * 0.14, "flow", {**blade, "turn": 0, "y": -0.5, "lean": 6}), (z, "flow", {**blade, "turn": d, "w_turn": d, "look": 0, "y": -0.45, "lean": 6}), (z + 0.12, "stop", {**blade, "turn": d + 34, "w_turn": d, "twist": 24, "w_angle": -84, "w_lag": -30, "y": -0.72, "lean": 12, "bend": 10}),
                         (z + 0.3, "stop", {"turn": d + base, "w_turn": d, "y": -0.5}), (z + 0.31, "wrap", {"y": -0.5})], back=0.2, moment=t, start=a - m.wind(0.24))
    m.flow(a, z)
    # the feet run round under the body
    k = 5 * n  # never half a turn at once: then nobody could say which way round a foot goes
    for i in range(k):
        side = "left" if i % 2 else "right"
        q0 = a + (z - a) * i / k
        ang = d * (i + 1.4) / k
        x, f = (-0.62 if side == "left" else 0.62), 0.1
        c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        m.foot(side, q0, (z - a) / k * 1.5, Spot(x * c - f * s, f * c + x * s, yaw=ang), 0.16)
    m.foot("left", z + 0.06, 0.22, None, 0.14)
    m.foot("right", z + 0.2, 0.22, None, 0.14)
    for i in range(n):
        m.mark("hit", a + T * (0.12 + 0.88 * (i + 0.25) / n))


@block("weapon", "several cuts that flow into each other: hits is a list of moments, ways a list of cuts (left out: they alternate)")
def combo(m: Move, hits, ways=None):
    ts = [m.time(x) for x in hits]
    if any(b - a < 0.2 for a, b in zip(ts, ts[1:])):
        raise FlameError("Two hits of a combo are less than 0.2 s apart, too close for an arm to swing back.", "too-fast", fix="Leave at least 0.25 s between hits.")
    names = list(ways or [])
    if not m.weapon:
        for i, t in enumerate(ts):
            w = names[i] if i < len(names) else ("jab" if i == 0 and len(ts) > 2 else "hammer" if i == len(ts) - 1 and i > 1 else ("straight", "hook")[i % 2])
            (kick if w in KICKS else punch)(m, t, "right" if (i % 2) == (0 if w != "jab" else 1) else "left", way=w, power=1.0 if i < len(ts) - 1 else 1.4)
        return
    for i, t in enumerate(ts):
        w = names[i] if i < len(names) else ("over" if i == len(ts) - 1 and i > 1 else ("down", "back")[i % 2])
        slash(m, t, w, power=0.85 if i < len(ts) - 1 else 1.4, step=i != 1)


@block("weapon", "pull the weapon from the hip or the back; at is when it is out")
def draw(m: Move, at, place="hip"):
    two, _ = _armed(m, "draw")
    t = m.time(at)
    _pick({"hip": 1, "back": 1}, place, "place")
    reach = {"w_hold": 0, "twist": 26, "turn": 12, "bend": 12, "look": 10, "r_raise": 34, "r_out": -44, "r_roll": 30, "r_elbow": 56, "y": -0.3} if place == "hip" else {"w_hold": 0, "twist": -10, "bend": -6, "r_raise": 168, "r_out": 22, "r_roll": 20, "r_elbow": 132, "l_raise": 10, "y": -0.2}
    flash = {"twist": -34, "turn": -30, "lean": 6, "w_hold": 1, "w_plane": 12 if place == "hip" else 78, "w_angle": 74 if place == "hip" else 24, "w_lag": 24, "w_reach": 1.5 if not two else 1.2, "w_high": 0.1, "y": -0.4}
    if not m.events:  # it begins with empty hands
        m.first, ready = "relaxed", m.first
        stance(m, t - m.rush(0.13) - m.wind(0.24), ready, m.rush(0.13) + m.wind(0.24))
    m.armed_from = t - m.rush(0.13)
    m.mark("grab", m.armed_from)
    m.act("draw", [(t - m.rush(0.13), "stop", reach), (t, "snap", flash), (t + 0.22, "stop", flash)], back=0.36, moment=t, start=t - m.rush(0.13) - m.wind(0.24))
    m.mark("drawn", t)


# --- magic and throwing -----------------------------------------------------------------------------------------------------
CASTS = {  # gather, release, after
    "push": ({"turn": -46, "twist": -30, "lean": -4, "bend": 6, "fwd": -0.3, "y": -0.55, "l_raise": 24, "l_out": -8, "l_roll": 34, "l_elbow": 104, "r_raise": 8, "r_out": 10, "r_roll": 30, "r_elbow": 112},
             {"turn": -4, "twist": -4, "lean": 16, "bend": 10, "fwd": 0.6, "y": -0.5, "aim_r": (0.4, 4.2, 4.6), "aim_l": (-0.4, 4.2, 4.6), "r_elbow": 4, "l_elbow": 4, "r_wrist": 72, "l_wrist": 72, "r_roll": 0, "l_roll": 0}),
    "point": ({"turn": -40, "twist": -30, "lean": -4, "fwd": -0.2, "y": -0.36, "r_raise": 50, "r_out": 10, "r_roll": 40, "r_elbow": 136, **arm("back", "left")},
              {"turn": 14, "twist": 20, "lean": 10, "bend": 6, "fwd": 0.42, "y": -0.42, "aim_r": (0.2, 4.6, 6), "r_elbow": 2, "r_roll": 0, "r_wrist": 0, **arm("back", "left", out=44)}),
    "raise": ({"lean": 22, "bend": 28, "nod": 20, "y": -1.0, "l_raise": 34, "r_raise": 34, "l_out": -6, "r_out": -6, "l_roll": 40, "r_roll": 40, "l_elbow": 70, "r_elbow": 70},
              {"lean": -10, "bend": -20, "nod": -30, "y": 0.06, "l_raise": 146, "r_raise": 146, "l_out": 34, "r_out": 34, "l_elbow": 14, "r_elbow": 14}),
    "slam": ({"lean": -10, "bend": -22, "nod": -16, "y": 0.04, "fwd": -0.1, **arm("up", out=10, elbow=40)},
             {"lean": 36, "bend": 40, "nod": 10, "y": -1.35, "fwd": 0.35, "l_raise": 62, "r_raise": 62, "l_out": 8, "r_out": 8, "l_elbow": 6, "r_elbow": 6, "l_roll": 0, "r_roll": 0}),
    "sweep": ({"turn": 34, "twist": 40, "lean": 4, "y": -0.42, "r_raise": 74, "r_out": -44, "r_roll": 40, "r_elbow": 62, **arm("back", "left")},
              {"turn": -18, "twist": -24, "lean": 6, "bend": -4, "fwd": 0.3, "y": -0.36, "r_raise": 86, "r_out": 34, "r_elbow": 6, "r_roll": 0, "r_wrist": 30, **arm("back", "left", out=40)}),
    "burst": ({"lean": 16, "bend": 36, "nod": 34, "y": -0.95, **arm("fold", elbow=124)},
              {"lean": -8, "bend": -24, "nod": -26, "y": -0.2, **arm("wide", out=96, elbow=6, wrist=20)}),
    "clap": ({"lean": -6, "bend": -14, "y": -0.2, "l_raise": 86, "r_raise": 86, "l_out": 74, "r_out": 74, "l_elbow": 20, "r_elbow": 20},
             {"lean": 14, "bend": 12, "fwd": 0.36, "y": -0.44, "aim_r": (0.22, 4.4, 2.6), "aim_l": (-0.22, 4.4, 2.6), "r_elbow": 26, "l_elbow": 26, "r_roll": 40, "l_roll": 40}),
}


@block("magic", "let a spell go: way = push (both hands), point, raise, slam (hands to the floor), sweep, burst, clap; charge gathers it first, hold keeps the pose after")
def cast(m: Move, at, way="push", charge=0.35, hold=0.3, hand="right", power=1.0):
    t = m.time(at)
    gather, go = (_for(hand, p) for p in _pick(CASTS, way, "way to cast"))
    base = STANCES[m._stance_at(t)][0]
    r, w = m.rush(0.08 + 0.03 * power), m.wind(0.26)
    top = t - r
    rows = [(top - charge, "stop", gather)] if charge > 0.05 else []
    rows += [(top, "stop", _more(gather, base, 1.14)), (t, "snap", go), (t + 0.10, "stop", _more(go, base, 1.05)), (t + 0.10 + max(0.05, hold), "stop", _more(go, base, 0.97))]
    m.act(f"cast {way}", rows, back=m.rest(0.45), moment=t, start=top - max(0, charge) - w)
    if way in ("push", "point", "clap", "slam"):
        s = STANCES[m._stance_at(t)][1]
        m.foot("left", top - 0.04, r + 0.04, Spot(s.x - 0.1, s.fwd + 0.6 * power, yaw=s.yaw), 0.26, "in")
        m.foot("left", t + hold + 0.2, 0.3, None, 0.14)
    if way == "slam":
        for side, x in (("left", -0.55), ("right", 0.55)):
            m.hand(side, t, (x, 0.35, 1.9), hold=hold, ease_in=r, ease_out=0.42)
    m.pause(t, 0.04 * power)
    m.shake(t, 0.5 * power)
    if charge > 0.05:
        m.mark("gather", top - charge)
    m.mark("cast", t)


@block("magic", "gather power for some seconds: way = low (fists down, a shout), chest (hands round a ball), sky (arms raised)")
def charge(m: Move, at, seconds=1.2, way="low", power=1.0):
    t, T = m.time(at), max(0.4, seconds)
    a, b = _pick({"low": ({"y": -0.62, "lean": 10, "bend": 12, "nod": 14, **arm("fists", elbow=84)}, {"y": -0.78, "lean": -2, "bend": -14, "nod": -22, **arm("fists", out=40, elbow=70)}),
                  "chest": ({"y": -0.42, "lean": 6, "bend": 12, "nod": 18, "l_raise": 52, "l_out": 6, "l_roll": 62, "l_elbow": 62, "r_raise": 52, "r_out": 6, "r_roll": 62, "r_elbow": 62}, {"y": -0.6, "lean": 9, "bend": 20, "nod": 22, "l_raise": 52, "l_out": -2, "l_roll": 66, "l_elbow": 78, "r_raise": 52, "r_out": -2, "r_roll": 66, "r_elbow": 78}),
                  "sky": ({"y": -0.1, "bend": -12, "nod": -22, "l_raise": 146, "r_raise": 146, "l_out": 30, "r_out": 30, "l_elbow": 18, "r_elbow": 18}, {"y": 0.05, "bend": -20, "nod": -32, "l_raise": 138, "r_raise": 138, "l_out": 42, "r_out": 42, "l_elbow": 8, "r_elbow": 8})}, way, "way to gather")
    n = max(2, round(T / 0.09))
    rows = []
    for i in range(1, n + 1):  # it trembles, more and more
        u = i / n
        k = 1.5 * power * u * (1 if i % 2 else -1)
        rows.append((t + T * u, "flow" if i < n else "stop", {c: a[c] + (b[c] - a[c]) * u**1.6 + (k if c in ("twist", "l_out", "r_out") else -k if c in ("nod", "l_elbow", "r_elbow") else 0) for c in a}))
    m.act("charge", rows, back=0.4, moment=t + 0.1, start=max(0.0, t - 0.3))
    m.mark("charge", t)


@block("magic", "throw something held in the hand: at is when it leaves; way = over, under")
def throw(m: Move, at, hand="right", way="over"):
    t = m.time(at)
    rows = _pick({"over": ({"turn": -58, "twist": -40, "lean": -12, "bend": -12, "fwd": -0.4, "y": -0.3, "r_raise": 108, "r_out": 66, "r_roll": 0, "r_elbow": 96, "aim_l": (-0.6, 4.8, 3.0), "l_elbow": 8},
                           {"turn": 18, "twist": 26, "lean": 16, "bend": 14, "fwd": 0.6, "y": -0.44, "r_raise": 164, "r_out": 6, "r_roll": 0, "r_elbow": 12, **arm("hip", "left")},
                           {"turn": 34, "twist": 44, "lean": 28, "bend": 26, "fwd": 0.7, "y": -0.55, "r_raise": 40, "r_out": -34, "r_roll": 20, "r_elbow": 16, **arm("back", "left")}),
                  "under": ({"turn": -34, "twist": -20, "lean": 14, "bend": 10, "fwd": -0.2, "y": -0.6, "r_raise": -52, "r_out": 10, "r_roll": 0, "r_elbow": 6, **arm("ahead", "left", elbow=20)},
                            {"turn": 8, "twist": 10, "lean": 12, "bend": 8, "fwd": 0.5, "y": -0.5, "r_raise": 62, "r_out": 2, "r_elbow": 6, **arm("open", "left")},
                            {"turn": 16, "twist": 18, "lean": 4, "bend": 0, "fwd": 0.55, "y": -0.3, "r_raise": 128, "r_out": 4, "r_elbow": 16, **arm("open", "left")})}, way, "throw")
    a, b, c = (_for(hand, p) for p in rows)
    r = m.rush(0.13)
    m.act("throw", [(t - r, "stop", a), (t, "hit", b), (t + 0.12, "stop", c), (t + 0.24, "stop", c)], back=m.rest(0.4), moment=t, start=t - r - m.wind(0.32))
    if hand == "right":
        s = STANCES[m._stance_at(t)][1]
        m.foot("left", t - r - 0.08, 0.17, Spot(s.x, s.fwd + 0.7, yaw=0), 0.34, "in")
        m.foot("left", t + 0.34, 0.28, None, 0.14)
    m.mark("release", t)


# --- getting around ---------------------------------------------------------------------------------------------------------------
def _fly(t0: float, t1: float, height: float) -> tuple[dict, dict, dict]:
    """The numbers of a real jump: up and down on a parabola that peaks `height` studs up."""
    T = t1 - t0
    v = 4 * height / T
    return {"y": (v, v)}, {"y": (0.0, 0.0)}, {"y": (-v, -v)}


@block("moving", "a jump that leaves the floor at `at`: height and forward in studs, way = tuck, star, flip, back-flip")
def jump(m: Move, at, height=3.0, forward=0.0, way="tuck", air=None):
    t = m.time(at)
    A = air or max(0.36, 0.36 * math.sqrt(max(0.3, height)))
    land = t + A
    up, top, dn = _fly(t, land, height)
    flip = {"flip": 1, "back-flip": -1}.get(way, 0)
    _pick({"tuck": 1, "star": 1, "flip": 1, "back-flip": 1}, way, "jump")
    crouch = {"y": -0.95, "lean": 26, "bend": 20, "nod": -4, **arm("back")}
    off = {"y": 0.12, "lean": 6 if not flip else 14 * flip, "bend": -12, "nod": -14, "_slope": up, **arm("up", elbow=20, out=20)}
    peak = {"tuck": {"lean": 8, "bend": 14, "l_raise": 60, "r_raise": 60, "l_out": 56, "r_out": 56, "l_elbow": 30, "r_elbow": 30}, "star": {"lean": -8, "bend": -18, "nod": -10, "l_raise": 120, "r_raise": 120, "l_out": 70, "r_out": 70, "l_elbow": 4, "r_elbow": 4}}.get(way, {"lean": 180 * flip, "bend": 34, **arm("fold", elbow=90)})
    peak = peak | {"y": 0.12 + height, "_slope": top}
    hit = {"y": 0.0, "lean": (360 * flip + 12) if flip else 12, "bend": 8, "_slope": dn, "nod": 8, "l_raise": 40, "r_raise": 40, "l_out": 48, "r_out": 48, "l_elbow": 24, "r_elbow": 24}
    sink = {"y": -1.05 - 0.06 * height, "lean": (360 * flip if flip else 0) + 30, "bend": 24, "nod": 6, "l_raise": 30, "r_raise": 30, "l_out": 30, "r_out": 30, "l_elbow": 40, "r_elbow": 40}
    rows = [(t - m.rush(0.13), "stop", crouch), (t, "flow", off), (t + A / 2, "flow", peak), (land, "flow", hit), (land + 0.11, "stop", sink)] + ([(land + 0.12, "wrap", {**sink, "lean": 30})] if flip else []) + [(land + 0.2, "stop", {**sink, "lean": 26, "y": sink["y"] * 0.9})]
    m.act("jump", rows, back=m.rest(0.32), moment=t, start=t - m.rush(0.13) - m.wind(0.2))
    if forward:
        m.go(t - 0.03, A + 0.06, forward, ease="even")
    tucked = {"tuck": ((-0.5, 0.45, 0.95, -6), (0.5, -0.35, 0.5, 40)), "star": ((-1.25, 0.0, 0.25, 30), (1.25, 0.0, 0.25, 30))}.get(way, ((-0.45, 0.7, 1.05, 10), (0.45, 0.7, 1.05, 10)))
    for side, q in zip(("left", "right"), tucked):
        m.foot(side, t + (0.015 if side == "left" else 0), 0.12, Spot(q[0] * 0.8, -0.25, 0.0, 0, 44, True), 0.0, "out")
        m.foot(side, t + 0.14, A * 0.5 - 0.08, Spot(q[0], q[1], q[2], 0, q[3], True), 0.0)
        m.foot(side, land - A * 0.38, A * 0.38, None, 0.0, "smooth")
    m.shake(land, 0.12 * height)
    m.mark("takeoff", t)
    m.mark("land", land)


@block("moving", "a leap that crashes down at `at`: fist = one hand to the floor, both = both fists, feet = landing on the feet, weapon = blade first")
def slam(m: Move, at, height=5.0, forward=4.0, way="fist", power=1.0, hang=0.12):
    t = m.time(at)
    _pick({"fist": 1, "both": 1, "feet": 1, "weapon": 1}, way, "slam")
    if way == "weapon":
        two, _ = _armed(m, "slam with a weapon")
    up, fall = 0.30 + 0.02 * height, 0.17 + 0.012 * height
    t0 = t - fall - hang - up
    if t0 < 0.3:
        raise FlameError(f"The leap before this slam needs {up + hang + fall:.2f} s and a wind-up, so it cannot land at {t:.2f} s.", "too-early", fix=f"Put `at` at {up + hang + fall + 0.45:.2f} s or later.")
    crouch = {"y": -1.05, "lean": 28, "bend": 22, **arm("back")}
    high = {"both": {"lean": -10, "bend": -26, "nod": 14, **arm("up", elbow=60, out=4, roll=30)}, "fist": {"lean": -4, "bend": -18, "turn": -34, "twist": -34, "nod": 16, "r_raise": 176, "r_out": 24, "r_elbow": 72, **arm("ahead", "left", elbow=10)}, "feet": {"lean": -6, "bend": 10, "nod": 20, **arm("wide", out=60)},
            "weapon": {"lean": -12, "bend": -26, "nod": 14, "w_hold": 1, "w_plane": 89, "w_angle": 150, "w_lag": 56, "w_reach": 1.1, "w_high": 0.3}}[way]
    hit = {"both": {"lean": 40, "bend": 42, "nod": 8, "y": -1.5, "fwd": 0.1, "l_raise": 66, "r_raise": 66, "l_out": 4, "r_out": 4, "l_elbow": 12, "r_elbow": 12}, "fist": {"lean": 34, "bend": 36, "turn": 12, "twist": 14, "nod": 2, "y": -1.62, "r_raise": 60, "r_out": 4, "r_elbow": 16, "l_raise": -40, "l_out": 56, "l_elbow": 20}, "feet": {"lean": 26, "bend": 20, "nod": 0, "y": -1.3, **arm("open", out=62, elbow=20)},
           "weapon": {"lean": 34, "bend": 34, "nod": 6, "y": -1.3, "fwd": 0.1, "w_hold": 1, "w_plane": 89, "w_angle": 4, "w_lag": -8, "w_reach": 1.35, "w_high": -0.1, **({} if m.weapon and WEAPONS[m.weapon][1] == 2 else arm("back", "left"))}}[way]
    v = 3.2 * height / up
    rows = [(t0 - m.rush(0.1), "stop", crouch), (t0, "flow", {"y": 0.1, "lean": 8, "bend": -10, "nod": -16, "_slope": {"y": (v * 0.7, v)}, **arm("up", out=20)}),
            (t0 + up, "stop", {**high, "y": height}), (t - fall, "stop", {**_more(high, {}, 1.06), "y": height + 0.18}),
            (t, "hit", hit), (t + 0.07, "stop", _more(hit, {}, 1.05)), (t + 0.07 + m.rest(0.42), "stop", _more(hit, {}, 0.97))]
    m.act(f"slam {way}", rows, back=m.rest(0.55), moment=t, start=t0 - m.rush(0.1) - m.wind(0.24))
    if forward:
        m.go(t0 - 0.02, up + hang + fall * 0.8, forward, ease="smooth")
    for side, x, s in (("left", -0.6, 1), ("right", 0.6, -1)):
        m.foot(side, t0 - 0.03, 0.14, Spot(x, -0.3, 0.0, 0, 46, True), 0.0, "out")
        m.foot(side, t0 + 0.14, up, Spot(x, 0.4 if s > 0 else -0.55, 0.9 if s > 0 else 0.55, 0, 6 if s > 0 else 55, True), 0.0)
        m.foot(side, t - fall * 0.8, fall * 0.8, Spot(x * 1.35, 0.55 if s > 0 else -0.6, yaw=s * 14), 0.0, "in")
        m.foot(side, t + 0.06 + m.rest(0.42) + (0.12 if s < 0 else 0), 0.28, None, 0.14)
    if way in ("fist", "both"):
        for side, x in (("right", 0.3),) if way == "fist" else (("right", 0.35), ("left", -0.35)):
            m.hand(side, t, (x, 0.32, 1.35), hold=m.rest(0.42), ease_in=0.06)
    m.pause(t, 0.07 * power)
    m.shake(t, 1.1 * power, 0.5)
    m.mark("takeoff", t0)
    m.mark("hit", t)


@block("moving", "a burst of speed: studs far, over some seconds; at is when it starts")
def dash(m: Move, at, forward=9.0, seconds=0.32, low=1.0):
    t, T = m.time(at), seconds
    go = {"y": -0.62 * low, "lean": 36, "bend": 14, "nod": -8, "fwd": 0.2, **arm("back", elbow=22)}
    m.act("dash", [(t - 0.02, "stop", {"y": -0.75, "lean": 26, "bend": 18, "fwd": -0.15, **arm("fists")}), (t + 0.09, "snap", go), (t + T, "flow", go), (t + T + 0.12, "stop", {"y": -0.6, "lean": -14, "bend": 4, "fwd": -0.25, "nod": 4, **arm("open", out=44)})], back=0.34, moment=t, start=t - 0.02 - m.wind(0.16))
    m.go(t, T, forward, ease="out")
    n = max(2, round(T / 0.13))
    for i in range(n):  # long low strides, then both feet find their place again
        side = "right" if i % 2 == 0 else "left"
        q = STANCES[m._stance_at(t)][1 if side == "left" else 2]
        t0, t1 = t + T * max(0.0, i - 0.9) / n, t + T * (i + 1.2) / n  # both feet leave almost at once: the floor cannot hold back a dash
        m.foot(side, t0, t1 - t0, Spot(q.x * 0.8, 0.95 if i < n - 1 else 0.7, yaw=0), 0.36)
    m.foot("left" if n % 2 else "right", t + T * 0.98, 0.16, None, 0.2)
    m.foot("right" if n % 2 else "left", t + T + 0.16, 0.2, None, 0.16)
    m.mark("dash", t)


@block("moving", "a roll over the shoulder along the floor: studs far; at is when it starts")
def roll(m: Move, at, forward=7.0, seconds=0.55):
    t, T = m.time(at), seconds
    ball = {"bend": 52, "nod": 40, "y": -1.62, **arm("fold", elbow=126)}
    rows = [(t, "stop", {"y": -1.1, "lean": 40, "bend": 30, "nod": 26, "fwd": 0.2, **arm("ahead", elbow=20)}), (t + T * 0.3, "flow", {**ball, "lean": 140}), (t + T * 0.7, "flow", {**ball, "lean": 290}), (t + T, "flow", {"lean": 384, "bend": 30, "y": -1.15, **arm("open")}), (t + T + 0.01, "wrap", {"lean": 24, "bend": 30, "y": -1.15, **arm("open")})]
    m.act("roll", rows, back=0.34, moment=t + T * 0.5, start=t - m.wind(0.18))
    m.go(t + 0.02, T + 0.04, forward, ease="smooth")
    m.flow(t, t + T)
    for side, x in (("left", -0.45), ("right", 0.45)):
        late = 0.03 if x > 0 else 0
        m.foot(side, t + late, T * 0.3, Spot(x, 0.72, 1.02, 0, 20, True), 0.0)
        m.foot(side, t + T * 0.72 + late, T * 0.28, None, 0.0)
    m.mark("roll", t)


@block("moving", "one step or several, any way: forward and right in studs, turn in degrees to the left; run it before or after other blocks")
def step(m: Move, at, forward=2.0, right=0.0, turn=0.0, seconds=None, steps=None):
    t, d = m.time(at), math.hypot(forward, right)
    n = steps or max(2, 1 + math.ceil(max(d / 1.55, abs(turn) / 95) - 0.05))
    T = seconds or 0.19 * n + 0.1
    m.go(t, T, forward, right, turn)
    first = "left" if (right < -abs(forward) * 0.5 or (turn > 30 and right <= 0)) else "right"
    S = STANCES[m._stance_at(t)]
    arms, rows = {}, []
    for i in range(n):
        side = first if i % 2 == 0 else other(first)
        q = STANCES[m._stance_at(t + T)][1 if side == "left" else 2]
        share = min(1.0, (i + 1) / (n - 1))  # feet run ahead of the body, and the last one closes the stance
        u = 0.5 - math.sin(math.asin(1 - 2 * share) / 3)  # when the body gets there
        m.foot(side, t + T * i / n, T / n * 1.04, q, 0.3 if forward >= 0 else 0.22, when=t + T * u)
        k = (1 if side == "right" else -1) * min(24, 14 * d / n)
        if not m.weapon:
            arms = {"l_raise": S[0].get("l_raise", 0) + k, "r_raise": S[0].get("r_raise", 0) - k, "twist": S[0].get("twist", 0) + k * 0.35}
        rows.append((t + T * (i + 0.9) / n, "flow", {"lean": S[0].get("lean", 0) + max(-10, min(12, 2.2 * forward / T)) * (1 if i < n - 1 else 0), "tilt": max(-9, min(9, -2.4 * right / T)) * (1 if i < n - 1 else 0), "y": S[0].get("y", 0) - 0.12, **arms}))
        m.mark("step", t + T * (i + 1) / n)
    if turn:
        m.act("turn", [(t + T * 0.35, "stop", {"look": S[0].get("look", 0) + max(-50, min(50, turn * 0.4))}), (t + T, "stop", {})], groups=("head",), back=None, start=t)
    m.act("step", rows, groups=("at", "hips", "chest", "left", "right"), back=0.24, moment=t, start=t)


@block("moving", "turn on the spot, degrees to the left (minus for the right)")
def turn(m: Move, at, degrees=90.0, seconds=0.45):
    step(m, at, 0.0, 0.0, degrees, seconds)


@block("moving", "take another stance: relaxed, proud, fight, sword, greatsword, mage, power, crouch, hover, tired")
def stance(m: Move, at, name="fight", seconds=0.4):
    t = m.time(at)
    _pick(STANCES, name, "stance")
    m.events.append({"kind": "stance", "t": t, "t1": t + seconds, "name": name})
    m.foot("left", t + 0.02, seconds * 0.55, None, 0.16)
    m.foot("right", t + 0.02 + seconds * 0.45, seconds * 0.55, None, 0.16)
    m.end = max(m.end, t + seconds)


# --- everyday life -----------------------------------------------------------------------------------------------------------
@block("life", "wave a raised hand; big swings the whole arm")
def wave(m: Move, at, hand="right", seconds=1.3, big=False):
    t = m.time(at)
    n = max(4, 2 * round(seconds / 0.32))
    up = {"side": 7, "tilt": 3, "x": 0.08, "cock": 8, "nod": -6, "bend": -5, "r_raise": 28, "r_out": 146 if big else 118, "r_roll": 0, "r_elbow": 24 if big else 62, "l_out": 12}
    d = 17 if big else 26
    rows = []
    for i in range(n + 1):
        s = 1 if i % 2 else -1
        rows.append((t + seconds * i / n, "stop" if i in (0, n) else "flow", _for(hand, {**up, "r_out": up["r_out"] + s * d * 0.5, "r_flick": 18 * s, "side": up["side"] + 2.5 * s, "cock": up["cock"] + 2 * s})))
    m.act("wave", rows, groups=("at", "hips", "chest", "head", "right", "left"), back=0.45, moment=t, start=max(0, t - 0.45))
    m.mark("wave", t)


@block("life", "say yes (nod), say no (shake), or tilt the head in wonder: way = yes, no, wonder")
def head(m: Move, at, way="yes", times=2):
    t, rows = m.time(at), []
    if way == "wonder":
        rows = [(t + 0.22, "soft", {"cock": 22, "nod": 6, "look": 10, "side": 5}), (t + 0.9, "stop", {"cock": 20, "nod": 6, "look": 10, "side": 5})]
    else:
        c, a = _pick({"yes": ("nod", 24), "no": ("look", 34)}, way, "head move")
        for i in range(times * 2):
            rows.append((t + 0.17 * (i + 1), "flow" if i else "stop", {c: a * (1 if i % 2 == 0 else (-0.35 if c == "nod" else -1)) * (1 - 0.12 * i), "bend": 4 if c == "nod" and i % 2 == 0 else 0}))
    m.act(f"head {way}", rows, groups=("head", "chest"), back=0.3, moment=t + 0.2, start=max(0, t - 0.06))
    m.mark("nod" if way == "yes" else "head", t)


@block("life", "a bow: deep 1 is a stage bow, 0.4 a polite one; at is the lowest moment")
def bow(m: Move, at, deep=1.0, hold=0.5, arms="chest"):
    t = m.time(at)
    _pick({"chest": 1, "sides": 1}, arms, "arms")
    p = {"lean": 44 * deep, "bend": 30 * deep, "nod": 58 * deep, "fwd": -0.34 * deep, "y": -0.12, **(arm("hang") if arms == "sides" else {**arm("fold", "right", elbow=118), "l_raise": -24, "l_out": 34, "l_elbow": 22, "l_roll": 0})}
    m.act("bow", [(t, "stop", p), (t + hold, "stop", _more(p, {}, 1.03))], back=0.62, moment=t, start=max(0, t - 0.62))
    m.mark("bow", t)


@block("life", "point at a place: (right, up, forward) in studs from the feet")
def point(m: Move, at, to=(0, 5, 10), hand="right", hold=0.7):
    t = m.time(at)
    a = math.degrees(math.atan2(-to[0], to[2]))
    p = {"turn": max(-24, min(24, a * 0.3)) + (14 if hand == "right" else -14), "twist": max(-24, min(24, a * 0.3)) + (12 if hand == "right" else -12), "look": max(-60, min(60, a)), "nod": -math.degrees(math.atan2(to[1] - 4.5, math.hypot(to[0], to[2]))), "lean": 5, "fwd": 0.2, "aim_" + hand[0]: tuple(to), hand[0] + "_elbow": 2, hand[0] + "_roll": 0, **arm("akimbo", other(hand))}
    wind = {hand[0] + "_raise": 62, hand[0] + "_elbow": 118, hand[0] + "_roll": 24, "twist": -10 if hand == "right" else 10, **arm("akimbo", other(hand))}
    m.act("point", [(t - 0.12, "stop", wind), (t, "snap", p), (t + 0.08, "stop", _more(p, {}, 1.04)), (t + hold, "stop", p)], back=0.45, moment=t, start=max(0, t - 0.42))
    m.mark("point", t)


@block("life", "arms up and jump for joy; jumps = how many hops")
def cheer(m: Move, at, jumps=2, height=1.1):
    t, rows = m.time(at), []
    H, A = height, 0.34 + 0.07 * height
    v = 4 * H / A
    gap = A + 0.22
    down = {"y": -0.66, "lean": 14, "bend": 14, "nod": 6, **arm("fists", elbow=112)}
    for i in range(jumps):
        q = t + gap * i
        s = 1 if i % 2 else -1
        rows += [(q - 0.1, "stop" if i == 0 else "flow", down), (q, "flow", {"y": 0.06, "bend": -8, "nod": -12, "_slope": {"y": (v, v)}, **arm("up", elbow=34)}), (q + A / 2, "flow", {"y": 0.06 + H, "bend": -18, "nod": -24, "side": 7 * s, "_slope": {"y": (0, 0)}, **arm("up", out=30, elbow=8)}), (q + A, "flow", {"y": 0.0, "bend": -2, "_slope": {"y": (-v, -v)}, **arm("up", out=24, elbow=30)})]
        for side, x in (("left", -0.55), ("right", 0.55)):
            m.foot(side, q + 0.01, A * 0.45, Spot(x, -0.5 if (x > 0) == (s > 0) else -0.1, 0.62 if (x > 0) == (s > 0) else 0.2, 0, 52, True), 0.0)
            m.foot(side, q + A * 0.5, A * 0.5, None, 0.0)
        m.mark("takeoff", q)
        m.mark("land", q + A)
    rows += [(rows[-1][0] + 0.11, "stop", {**down, **arm("up", out=30, elbow=40), "y": -0.5}), (rows[-1][0] + 0.5, "stop", {"y": 0.02, "bend": -12, "nod": -16, **arm("up", out=28, elbow=14)})]
    m.act("cheer", rows, back=0.5, moment=t, start=max(0, t - 0.36))


@block("life", "clap the hands; claps = how many, at is the first")
def clap(m: Move, at, claps=5, every=0.24):
    t, rows = m.time(at), []
    base = {"bend": 4, "nod": 4, "l_roll": 34, "r_roll": 34, "l_elbow": 52, "r_elbow": 52}
    for i in range(claps):
        q = t + every * i
        rows += [(q - every * 0.5, "stop" if i == 0 else "flow", {**base, "aim_r": (1.0, 3.5, 1.7), "aim_l": (-1.0, 3.5, 1.7)}), (q, "hit", {**base, "bend": 8, "aim_r": (0.24, 3.45, 1.9), "aim_l": (-0.24, 3.45, 1.9)})]
        m.mark("clap", q)
    m.act("clap", rows, groups=("chest", "head", "right", "left"), back=0.4, moment=t, start=max(0, t - every * 0.5 - 0.3))


@block("life", "laugh with the whole body for some seconds")
def laugh(m: Move, at, seconds=1.5):
    t, n, rows = m.time(at), max(4, 2 * round(seconds / 0.3)), []
    for i in range(n + 1):
        s = 1 if i % 2 else 0
        rows.append((t + seconds * i / n, "stop" if i == 0 else "flow", {"bend": -16 + 12 * s, "lean": -6 + 5 * s, "nod": -26 + 12 * s, "y": -0.08 - 0.1 * s, **arm("akimbo", "left"), "r_raise": 40, "r_out": -14, "r_roll": 64, "r_elbow": 100 + 8 * s}))
    m.act("laugh", rows, back=0.45, moment=t, start=max(0, t - 0.36))
    m.mark("laugh", t)


@block("life", "shoulders up, hands out: no idea")
def shrug(m: Move, at, hold=0.5):
    t = m.time(at)
    p = {"y": 0.03, "bend": -4, "cock": 15, "nod": 4, "l_raise": 34, "r_raise": 34, "l_out": 30, "r_out": 30, "l_roll": -38, "r_roll": -38, "l_elbow": 88, "r_elbow": 88, "l_wrist": 30, "r_wrist": 30}
    m.act("shrug", [(t, "soft", p), (t + 0.1 + hold, "stop", p)], back=0.4, moment=t, start=max(0, t - 0.3))
    m.mark("shrug", t)


@block("life", "a salute: the hand snaps to the forehead")
def salute(m: Move, at, hold=0.7):
    t = m.time(at)
    p = {"bend": -6, "nod": -4, "r_roll": 60, "r_elbow": 128, "r_raise": 84, "r_out": 58, **arm("hang", "left", out=4, elbow=4)}
    m.act("salute", [(t, "snap", p), (t + hold, "stop", p)], back=0.32, moment=t, start=max(0, t - 0.34))
    m.hand("right", t, (0.62, 0.25, 0.75), hold=hold, ease_in=0.18, space="head")
    m.mark("salute", t)


@block("life", "think it over, a hand at the chin")
def think(m: Move, at, seconds=1.6):
    t = m.time(at)
    p = {"bend": 8, "nod": 12, "cock": -8, "look": -10, "x": 0.12, "tilt": 4, "l_raise": 44, "l_out": -16, "l_roll": 70, "l_elbow": 82, "r_raise": 46, "r_out": -4, "r_roll": 40, "r_elbow": 128}
    m.act("think", [(t, "soft", p), (t + seconds * 0.5, "stop", {**p, "cock": 8, "look": 14, "nod": -8}), (t + seconds, "stop", p)], back=0.45, moment=t, start=max(0, t - 0.4))
    m.hand("right", t, (0.12, -0.42, 0.75), hold=seconds, ease_in=0.25, space="head")
    m.mark("think", t)


@block("life", "sit down: height is the seat above the floor in studs, 0 is the floor; it stays sitting for some seconds")
def sit(m: Move, at, height=1.6, seconds=2.0, up=True):
    t = m.time(at)
    p = {"y": height - 1.8, "fwd": -0.7, "lean": -4 if height > 0.5 else -16, "bend": 6, "l_raise": 40, "r_raise": 40, "l_out": 6, "r_out": 6, "l_elbow": 30, "r_elbow": 30, "l_roll": 10, "r_roll": 10}
    m.act("sit", [(t - 0.24, "flow", {"lean": 34, "bend": 16, "fwd": -0.2, "y": -0.6, **arm("ahead", out=12)}), (t, "stop", p), (t + 0.12, "stop", {**p, "bend": 10}), (t + max(0.3, seconds), "stop", p)], back=0.7 if up else None, moment=t, start=max(0, t - 0.6))
    far = 0.85 if height > 0.5 else 1.2
    for side, x in (("left", -0.5), ("right", 0.5)):
        m.foot(side, max(0, t - 0.5) + (0.12 if x > 0 else 0), 0.24 if x < 0 else 0.3, Spot(x, far, yaw=-x * 16), 0.12)
        if up:
            m.foot(side, t + seconds + 0.14 + (0.16 if x > 0 else 0), 0.26, None, 0.12)
    m.call_fine("off-balance", "frozen")  # the seat carries it
    m.mark("sit", t)


# --- loops ----------------------------------------------------------------------------------------------------------------------
MOODS = {"normal": {}, "proud": {"bend": -8, "nod": -5, "arms": 1.2, "bounce": 1.2}, "tired": {"bend": 24, "lean": 8, "nod": 20, "arms": 0.5, "bounce": 0.7, "sink": 0.12}, "angry": {"bend": 12, "nod": 8, "arms": 1.25, "elbow": 40, "out": 8, "sink": 0.1, "bounce": 1.3}, "happy": {"bend": -5, "arms": 1.35, "bounce": 2.0, "nod": -6, "sway": 1.5},
         "sneaky": {"bend": 26, "lean": 14, "nod": -8, "arms": 0.4, "elbow": 66, "sink": 0.6, "bounce": 0.6}, "heavy": {"bend": 10, "arms": 0.8, "bounce": 1.6, "sway": 2.4, "out": 16, "sink": 0.12}}


def _gait(m: Move, speed: float, duty: float, front: float, back: float, mood: str, waves: dict, lift: float, peel: float, wide: float):
    q = _pick(MOODS, mood, "mood")
    speed = max(0.5, float(speed))
    T = max(0.24, (front + back) / (duty * speed))
    a, el, bn, sw = q.get("arms", 1), q.get("elbow", 0), q.get("bounce", 1), q.get("sway", 1)
    w = {k: list(v) for k, v in waves.items()}
    for s in ("l", "r"):
        w[s + "_raise"][1] *= a
        w[s + "_elbow"][0] += el
        w[s + "_out"][0] += q.get("out", 0)
    w["y"][1] *= bn
    w["x"][1] *= sw
    w["tilt"][1] *= sw
    w["y"][0] -= q.get("sink", 0)
    for c in ("lean", "bend", "nod"):
        w[c][0] += q.get(c, 0)
    m._loops(T, {k: tuple(v) for k, v in w.items()}, {"duty": duty, "front": front, "lift": lift, "peel": peel, "wide": wide * (1.5 if mood == "heavy" else 1)}, speed)
    m.mark("step", 0.0)
    m.mark("step", m.cycle["seconds"] / 2)


@block("loops", "a walk on the spot that loops: speed in studs per second (Roblox walks at 16; that is a run here), mood = normal, proud, tired, angry, happy, sneaky, heavy")
def walk(m: Move, speed=6.0, mood="normal"):
    k = min(1.3, max(0.55, speed / 6)) ** 0.5
    arms = {f"{s}_{c}": v for s, p in (("l", 0.5), ("r", 0.0)) for c, v in (("raise", (4, 30 * k, p)), ("out", (8, 2, p)), ("elbow", (24, 12, p + 0.04)), ("roll", (10,)), ("wrist", (0, 8, p + 0.12)))}
    _gait(m, speed, 0.62, 0.95 * k, 1.05 * k, mood, {"y": (-0.09, 0.05, 0.29, 2), "x": (0, 0.09, 0.81), "fwd": (0, 0.03, 0.1, 2), "lean": (3, 1.2, 0.1, 2), "turn": (0, 9 * k, 0.5), "tilt": (0, 3.2, 0.32), "bend": (2, 1.5, 0.15, 2), "twist": (0, 15 * k, 0.03), "side": (0, 3, 0.82), "nod": (1, 1.6, 0.2, 2), "look": (0, 0), "cock": (0, 1.2, 0.3), **arms}, 0.34, 40, 0.42)


@block("loops", "a run on the spot that loops: speed in studs per second (Roblox's own is 16); 24 and more is a sprint")
def run(m: Move, speed=16.0, mood="normal"):
    k = min(1.5, max(0.7, speed / 16)) ** 0.5
    arms = {f"{s}_{c}": v for s, p in (("l", 0.5), ("r", 0.0)) for c, v in (("raise", (8, 58 * k, p - 0.02)), ("out", (10, 4, p)), ("elbow", (88, 20, p)), ("roll", (22, 10, p)), ("wrist", (0, 10, p + 0.1)))}
    _gait(m, speed, max(0.26, 0.40 - 0.006 * speed), 0.75 * k, 1.35 * k, mood, {"y": (-0.12, 0.2 * k, 0.42, 2), "x": (0, 0.05, 0.85), "fwd": (0.1, 0.04, 0.2, 2), "lean": (13 * k, 2, 0.15, 2), "turn": (0, 16 * k, 0.5), "tilt": (0, 3, 0.35), "bend": (8, 3, 0.15, 2), "twist": (0, 27 * k, 0.02), "side": (0, 3, 0.85), "nod": (2, 3, 0.25, 2), "look": (0, 0), "cock": (0, 1, 0.3), **arms}, 0.75 * k, 78, 0.3)


@block("loops", "standing and breathing in a stance, with the weight going from foot to foot: it loops")
def idle(m: Move, seconds=3.2, lively=1.0):
    S = STANCES[m.first]
    a, s = lively, S[0]
    fight = s.get("y", 0) < -0.2
    n = 2 * round(seconds / 1.1) if fight else 1
    w = {"y": (s.get("y", 0), 0.055 * a, 0.0, n) if fight else (s.get("y", 0), 0.02 * a, 0.25, 2), "x": (0, 0.09 * a, 0.0), "tilt": (0, 2.0 * a, 0.02), "side": (0, 2.2 * a, 0.52), "bend": (s.get("bend", 0), 1.6 * a, 0.3, 2 if not fight else n), "twist": (s.get("twist", 0), 2.6 * a, 0.3), "look": (0, 7 * a, 0.6), "nod": (s.get("nod", 0), 2.0 * a, 0.4), "cock": (0, 2.4 * a, 0.2)}
    for q, p in (("l", 0.1), ("r", 0.35)):
        for c, d in (("raise", 3.0), ("out", 1.8), ("elbow", 4.0)):
            w[f"{q}_{c}"] = (s.get(f"{q}_{c}", 0), d * a, p, n if fight and c != "out" else 1)
    if s.get("w_hold"):
        w["w_angle"] = (s["w_angle"], 4 * a, 0.2)
        w["w_lag"] = (s["w_lag"], 4 * a, 0.3)
    if m.first == "hover":
        w["y"], w["lean"] = (s["y"], 0.28 * a, 0.0), (s["lean"], 4 * a, 0.25)
    m._loops(seconds, w)


@block("loops", "a dance that loops: way = bounce, arms, twist, robot; beats per minute, for example 120")
def dance(m: Move, way="bounce", bpm=120):
    beat = 60 / max(50, min(220, bpm))
    _pick({"bounce": 1, "arms": 1, "twist": 1, "robot": 1}, way, "dance")
    b = 8 if way == "robot" else 4
    T = beat * b
    up = lambda mean, amp, phase=0.0, n=b: (mean, amp, phase, n)
    w = {"y": up(-0.34, 0.16, 0.5 / b), "nod": up(4, 9, 0.55 / b), "bend": up(4, 5, 0.45 / b), "x": (0, 0.24, 0.0, b // 2), "tilt": (0, 7, 0.0, b // 2), "side": (0, 10, 0.5 / (b // 2), b // 2)}
    if way == "bounce":
        w |= {"twist": (0, 16, 0.25 / 2, 2), "l_raise": (54, 26, 0.0, 2), "r_raise": (54, 26, 0.25, 2), "l_elbow": up(96, 16), "r_elbow": up(96, 16), "l_out": (20, 8, 0.0, 2), "r_out": (20, 8, 0.25, 2), "l_roll": (20,), "r_roll": (20,)}
    elif way == "arms":
        w |= {"twist": (0, 12, 0.1, 2), "l_raise": (150, 22, 0.0, 2), "r_raise": (150, 22, 0.25, 2), "l_out": (30, 18, 0.05, 2), "r_out": (30, 18, 0.30, 2), "l_elbow": (34, 22, 0.1, 2), "r_elbow": (34, 22, 0.35, 2), "l_flick": (0, 16, 0.1, 4), "r_flick": (0, 16, 0.1, 4)}
    elif way == "twist":
        w |= {"turn": (0, 32, 0.0, 2), "twist": (0, 44, 0.25, 2), "y": up(-0.6, 0.18, 0.5 / b), "l_raise": (50, 30, 0.0, 2), "r_raise": (50, 30, 0.25, 2), "l_out": (28,), "r_out": (28,), "l_elbow": (92, 10, 0.0, 2), "r_elbow": (92, 10, 0.25, 2)}
    m._loops(T, w)
    if way != "robot":
        m.cycle["taps"] = (beat, b, 0.3 if way == "bounce" else 0.2)
    if way == "robot":  # stops dead on every beat
        poses = [{"look": 40, "l_raise": 90, "l_elbow": 90, "l_out": 0, "r_raise": 0, "r_elbow": 90}, {"look": 40, "twist": 30, "l_raise": 90, "l_elbow": 90, "r_raise": 0, "r_elbow": 90}, {"look": -40, "twist": -30, "l_raise": 0, "l_elbow": 90, "r_raise": 90, "r_elbow": 90}, {"look": 0, "l_out": 90, "r_out": 90, "l_raise": 90, "r_raise": 90, "l_elbow": 90, "r_elbow": 90, "l_roll": 0, "r_roll": 0},
                 {"look": 0, "bend": 24, "l_out": 90, "r_out": 90, "l_raise": 0, "r_raise": 0, "l_elbow": 90, "r_elbow": 90}, {"look": -30, "tilt": 8, "l_raise": 90, "l_elbow": 0, "r_raise": 0, "r_elbow": 90}, {"look": 30, "tilt": -8, "l_raise": 0, "l_elbow": 90, "r_raise": 90, "r_elbow": 0}, {"look": 0, "l_raise": 40, "r_raise": 40, "l_elbow": 90, "r_elbow": 90, "l_out": 0, "r_out": 0}]
        m.cycle["poses"] = (beat, poses)
    for i in range(b):
        m.mark("beat", beat * i)


# --- your own -----------------------------------------------------------------------------------------------------------------------
@block("own", "poses of your own: [(seconds, how, {channel: value})]; how = flow, stop, hit, snap, soft. `flame motion blocks channels` lists them")
def keys(m: Move, rows, back=0.4, upper=False, start=None):
    if not rows:
        raise FlameError("keys needs at least one pose.", "empty", fix='For example m.keys([(0.4, "stop", {"r_raise": 90})]).')
    for r in rows:
        _pick({"flow": 1, "stop": 1, "hit": 1, "snap": 1, "soft": 1}, r[1], "way to arrive")
    rows = [(m.time(a), h, dict(p)) for a, h, p in rows]
    m.act("own poses", rows, groups=("chest", "head", "right", "left", "swing") if upper else None, back=back, start=start)


@block("own", "put a hand on a place and keep it there: (right, up, forward); space = floor (from between the feet), chest or head")
def hand(m: Move, side, at, to, hold=0.3, ease_in=0.2, ease_out=0.3, space="floor"):
    _pick(HANDS, side, "hand")
    _pick({"floor": 1, "chest": 1, "head": 1}, space, "space")
    t = m.time(at)
    m.events.append({"kind": "hand", "side": side, "t": max(0.0, t - ease_in), "at": t, "hold": hold, "out": ease_out, "to": tuple(float(x) for x in to), "space": space})
    m.end = max(m.end, t + hold + ease_out)


@block("own", "look somewhere: degrees to the left and up, for some seconds")
def look(m: Move, at, left=0.0, up=0.0, seconds=0.8):
    t = m.time(at)
    p = {"look": float(left), "nod": -float(up), "twist": STANCES[m._stance_at(t)][0].get("twist", 0) + left * 0.12}
    m.act("look", [(t, "soft", p), (t + seconds, "stop", p)], groups=("head", "chest") if abs(left) > 35 else ("head",), back=0.35, moment=t, start=max(0, t - 0.22))


for _n, (_g, _a, _f) in BLOCKS.items():
    setattr(Move, _n, _f)
