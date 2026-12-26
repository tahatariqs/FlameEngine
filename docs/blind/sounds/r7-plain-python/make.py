"""Renders the five fight sounds. usage: make.py [name ...]   (writes to ../done)"""
import sys
from pathlib import Path
import numpy as np
import soundfile as sf
from kit import *

OUT = Path(__file__).resolve().parent.parent / "done"


def punch():
    """Crack first, then a chest thud a few ms behind it, bone crunch, and a shockwave of air."""
    r = np.random.default_rng(7)
    L = 1.25
    n = n_(L)
    t = tt(L)
    # crack: three contacts a few ms apart, like knuckles then skin then bone
    crack = np.zeros((n, 2))
    for at, g, tau in [(0, 1.0, .0035), (.0031, .7, .006), (.0085, .85, .011), (.017, .4, .016)]:
        b = noise(r, n_(.09)) * .35 + noise(r, n_(.09), 1) * .8
        add(crack, b * ad(len(b), .0002, tau)[:, None], at, g)
    crack = filt(crack, "highpass", 700)
    crack = crack + 1.6 * svf(crack, 1500, 2.2, "bp") + 1.4 * svf(crack, 3100, 2.5, "bp")
    crack = sat(norm(crack), 3.5)
    crack = filt(crack, "lowpass", 11000, 1)
    # knock: the hard "tok" in the middle that small speakers can play
    knock = sweep(175 + 700 * np.exp(-t / .009)) * ad(n, .0004, .045, hold=.008)
    # thud: chest weight, driven into distortion together with flesh noise so the two fuse
    thud = sweep(62 + 170 * np.exp(-t / .030)) * ad(n, .004, .050, hold=.030)
    flesh = noise(r, n, 2, -3)
    flesh = svf(flesh, 180 + 4200 * np.exp(-t / .035), .9, "lp") * ad(n, .001, .05, hold=.02)[:, None]
    body = sat(st(thud * 1.15 + knock * .7) + flesh * .42, 3.6, .12)
    # meat: short dull resonances of a body being hit, uneven so it never sounds like a drum
    meat = np.zeros((n, 2))
    for at, g in [(0, 1), (.007, .8), (.019, .55)]:
        add(meat, struck(r, r.uniform(165, 215), 16, 6, .030, .55, .0022), at, g, r.uniform(-.3, .3))
    slap = noise(r, n, 2, -1) * .5 + noise(r, n, 1, -1) * .8
    slap = svf(slap, 260 + 700 * np.exp(-t / .03), 1.6, "bp") * ad(n, .001, .042, hold=.012)[:, None]
    meat = sat(norm(meat) + norm(slap) * .9, 2.8, .1)
    # sub drop
    sub = sweep(40 + 55 * np.exp(-t / .05)) * ad(n, .012, .115, hold=.04)
    # bone crunch
    crunch = np.zeros((n, 2))
    for _ in range(26):
        at = .006 + r.exponential(.032)
        add(crunch, struck(r, r.uniform(420, 1700), 10, 6, r.uniform(.004, .013), .8, .0006), at,
            r.uniform(.3, 1) * np.exp(-at / .07), r.uniform(-.6, .6))
    crunch = sat(crunch, 2.5)
    # shockwave: air pushed out just after the hit
    air = noise(r, n, 2, -2)
    c = curve(n, [(0, 300), (.05, 2600), (.16, 900), (.6, 160), (L, 100)], True)
    air = svf(air, c, 1.1, "bp") * (ad(n, .035, .11, start=.018) * (1 + .3 * np.clip(wander(r, n, 28)[:, 0], -2, 2)))[:, None]
    dry = crack * .95 + body * .62 + meat * .78 + st(sub) * .32 + crunch * .55 + air * 1.0
    ir = room(r, 1.2, [(150, .9), (500, 1.2), (1800, 1.0), (6000, .55)],
              [(.011, .5, -.7, 6000), (.019, .45, .75, 5000), (.033, .35, -.3, 4000), (.052, .3, .5, 3000)], .008)
    wet = conv(filt(dry, "highpass", 180), ir)
    gate = ad(n, .001, .10, hold=.20)[:, None] * .65 + .35 * ad(n, .001, .45)[:, None]  # big room, cut short
    x = dry + wet * gate * .46
    return master(eq(x, 2600, 2, .9), 1.0, 6.0, fade=.3)


def sword():
    """Blade tearing the air: speed drives pitch and level, steel ring on the edge, a snap where it is fastest."""
    r = np.random.default_rng(21)
    L = 1.2
    n = n_(L)
    t = tt(L)
    pk = .15
    bell = lambda up, dn, p=1.5: np.where(t < pk, np.exp(-(np.abs(pk - t) / up) ** 2), np.exp(-(np.abs(t - pk) / dn) ** p))
    v = bell(.085, .150)  # blade speed
    x = np.zeros((n, 2))
    pan = curve(n, [(0, -.6), (pk, 0), (.38, .6), (L, .65)])
    rip = 1 + .20 * np.clip(wander(r, n, 70)[:, 0], -2, 2) * np.clip((t - pk) / .03, 0, 1)  # torn air, only behind the blade
    # each band climbs with the speed and falls again: that arc is what makes it a swing
    for lo, hi, q, pw, g, lag in [(70, 330, 1.3, 1.6, 1.1, .016), (170, 1250, 2.4, 2.0, 1.2, .006),
                                  (420, 3300, 3.0, 2.4, 1.0, 0), (1100, 8200, 2.0, 3.0, .75, -.004)]:
        vv = np.interp(t - lag, t, v)
        nz = noise(r, n, 2, -1) * .5 + noise(r, n, 1, -1) * .8
        c = lo * (hi / lo) ** vv
        y = svf(svf(nz, c, q, "bp"), c, q * .7, "bp")
        x += norm(y * (vv ** pw * (rip if lo > 100 else 1))[:, None]) * g * st(np.ones(n), pan * (.4 if lo < 100 else 1))
    # edge whistle that bends with the speed
    for f, g in [(2100, .40), (3170, .26), (4900, .16)]:
        c = f * (.22 + .78 * v)
        y = svf(svf(noise(r, n, 1)[:, 0], c, 16, "bp"), c, 10, "bp")
        x += st(norm(y * v ** 2) * g, pan)
    x = sat(norm(x), 2.0)
    # steel: a thick cloud of slightly bending modes brushed by noise, lit from low to high, so it goes "shhhiing"
    ring = np.zeros((n, 2))
    ex = noise(r, n, 1, 0)[:, 0] * (ad(n, .05, .05) * .35 + ad(n, .010, .035, start=pk - .02))
    fs = np.sort(np.exp(r.uniform(np.log(2300), np.log(10500), 46)))
    bend = 1 + .022 * np.exp(-np.maximum(t - pk, 0) / .10)  # the blade flexes, the pitch settles
    for f in fs:
        tau = .34 * (2300 / f) ** .55 * r.uniform(.6, 1.25)
        q = np.pi * f * tau
        light = np.exp(-((np.log2(f / 2300) / 2.55 - np.clip(t / (pk + .10), 0, 1)) / .55) ** 2)
        y = svf(ex, f * bend, q, "bp") * np.sqrt(q) * (.35 + .65 * light)
        ring += st(y * r.uniform(.5, 1) * min(1, (5500 / f) ** .8), r.uniform(-.8, .8))
    ring = filt(ring, "highpass", 1800, 2)
    ring = norm(ring) * (.30 + .70 * ad(n, .02, .5, start=pk - .02))[:, None]
    # snap and push of air at the fastest point
    u = np.maximum(t - pk, 0)
    snap = filt(noise(r, n, 2) * .5 + noise(r, n, 1) * .7, "highpass", 1800) * (ad(n, .0005, .007, start=pk) + .5 * ad(n, .0005, .010, start=pk + .013))[:, None] \
        + .8 * svf(noise(r, n, 2), 5200 * np.exp(-u / .035) + 500, 1.4, "bp") * ad(n, .001, .035, start=pk)[:, None]
    push = sweep(78 + 170 * np.exp(-u / .028)) * ad(n, .012, .038, start=pk - .008)
    x = x + ring * .50 + sat(norm(snap), 2.5) * .60 + st(sat(push, 2)) * .42
    ir = room(r, .9, [(300, .4), (1200, .8), (4000, .9), (9000, .55)],
              [(.013, .4, .6, 9000), (.024, .35, -.6, 7000), (.041, .25, .3, 6000)], .01, 12000)
    x = x + conv(filt(x, "highpass", 400), ir) * .2
    return master(shelf(x, 6000, 1.0), -3.0, 5.0, fade=.35)


def explosion():
    """Blast crack, a fireball that swells behind it, rolling low end, then debris and embers."""
    r = np.random.default_rng(99)
    L = 4.6
    n = n_(L)
    t = tt(L)
    # pressure wave + crack
    fr = (1 - t / .011) * np.exp(-t / .009) * ad(n, .0002, 9)
    crack = noise(r, n, 2) * .5 + noise(r, n, 1) * .7
    crack = svf(crack, 1200 + 14000 * np.exp(-t / .03), .7, "lp") * (ad(n, .0003, .018) + .35 * ad(n, .001, .02, start=.021) + .75 * ad(n, .002, .07, start=.082))[:, None]
    crack = sat(norm(crack) + st(fr) * .8, 4)
    # fireball: noise whose brightness collapses, stirred by turbulence that slows down as it grows
    turb = .5 * wander(r, n, 34, 2) * np.exp(-t / .5)[:, None] + .55 * wander(r, n, 11, 2) + .4 * wander(r, n, 4.5, 2)
    turb = np.exp(.55 * np.clip(turb * np.clip(t / .15, 0, 1)[:, None], -2.5, 1.8))
    fc = 110 + 5000 * np.exp(-t / .16) + 3200 * np.exp(-t / .45) + 420 * np.exp(-t / 1.4)
    nz = noise(r, n, 2, -3) * .8 + noise(r, n, 1, -3) * .6
    env = ad(n, .002, .045) * .8 + ad(n, .022, .40, hold=.10, start=.066) * 1.0 + ad(n, .25, 1.0, start=.15) * .30
    fire = svf(svf(nz, fc, .9, "lp"), fc * 1.6, .7, "lp") * env[:, None] * turb
    fire = sat(filt(norm(fire), 'highpass', 70, 1) * 1.7, 4.2, .1) * (.22 + .78 * ad(n, 0, .42, hold=.24))[:, None]  # land, then fall away
    # low end: first punch, then a deeper second one that drops
    b1 = sweep(34 + 120 * np.exp(-t / .035)) * ad(n, .001, .16, hold=.03)
    t2 = np.maximum(t - .075, 0)
    b2 = sweep(36 + 48 * np.exp(-t2 / .22), 1.0) * ad(n, .02, .34, hold=.10, start=.075)
    low = sat(b1 * 1.0 + b2 * 1.15, 2.6, .15)
    rum = filt(noise(r, n, 1, -6)[:, 0], "bandpass", [38, 150]) * np.exp(.5 * np.clip(wander(r, n, 6)[:, 0], -2, 2)) * ad(n, .1, .95, start=.08)
    # debris thrown out and landing
    deb = np.zeros((n, 2))
    for _ in range(150):
        at = .22 + r.gamma(2.0, .42)
        big = r.random() ** 3
        y = struck(r, 2200 * (1 - big) + 240 + r.uniform(0, 500), 9, 6, .004 + .022 * big, .8, .0008)
        add(deb, y, at, (.16 + .75 * big) * np.exp(-max(at - .5, 0) / 1.3), r.uniform(-.9, .9))
    # embers: sparse crackle
    imp = (r.random((n, 2)) < (90 * np.exp(-t / 1.1) * np.clip(t / .3, 0, 1) / SR)[:, None]) * r.pareto(2.2, (n, 2)).clip(0, 6)
    emb = svf(imp, 3200, 1.0, "bp") + .7 * svf(imp, 6500, 1.6, "bp")
    hiss = filt(noise(r, n, 2, -2), "bandpass", [900, 7000]) * (ad(n, .12, .55, start=.05))[:, None] * turb
    dry = crack * .85 + fire * 1.05 + st(low) * .52 + st(norm(rum)) * .34 + sat(norm(deb), 2.5) * .62 + sat(norm(emb), 3) * .34 + norm(hiss) * .30
    ir = room(r, 3.6, [(80, 2.6), (300, 2.4), (1000, 1.7), (3500, 1.0), (9000, .5)],
              [(.09, .22, -.8, 2500), (.17, .3, .8, 1800), (.29, .24, -.6, 1200), (.46, .2, .5, 900), (.71, .14, -.3, 700)], .03, 9000, 60)
    x = dry + conv(filt(dry, "highpass", 60), ir) * .30
    x = comp(x / np.abs(x).max(), -9, 2.2, .012, .18)
    return master(shelf(eq(x, 110, 2, .8), 2500, 3), 1.0, 3.5, fade=1.1, hp=26)


def rock():
    """The wall cracks and bursts, a handful of slabs come down one after another, rubble rattles out."""
    r = np.random.default_rng(1234)
    L = 3.3
    n = n_(L)
    t = tt(L)
    big = np.zeros((n, 2))
    crk = np.zeros((n, 2))
    small = np.zeros((n, 2))
    # fracture: cracks racing through the stone, dense then thinning
    for k in range(60):
        at = 0 if k == 0 else min(r.exponential(.050), .30)
        g = 1.0 if k == 0 else r.uniform(.25, .95) * np.exp(-at / .11)
        add(crk, struck(r, r.uniform(380, 1500), 16, 9, r.uniform(.006, .022), .75, r.uniform(.0003, .001), bright=.25), at, g, r.uniform(-.7, .7) * (k > 0))

    def slab(at, size, pan, g):
        f = 420 - 270 * size
        k = n_(.35)
        tk = np.arange(k) / SR
        # stone-on-stone clack, body knock, weight, then chips flying off it
        add(big, struck(r, f * 1.9, 20, 9, .016 + .022 * size, .7, .0009, bright=.15), at, g, pan)
        add(big, struck(r, f, 14, 5, .030 + .04 * size, .6, .002), at, g * .8, pan)
        add(big, sweep(r.uniform(52, 68) + 45 * (1 - size) + r.uniform(20, 90) * np.exp(-tk / r.uniform(.006, .02))) * ad(k, .002, .02 + .03 * size, hold=.01), at, g * .42, pan * .3)
        th = svf(noise(r, k, 1)[:, 0], r.uniform(85, 130) + 130 * (1 - size) + 500 * np.exp(-tk / .008), 1.1, "bp")
        add(big, norm(th * ad(k, .001, .025 + .04 * size, hold=.008)), at, g * .85, pan * .4)
        for _ in range(int(5 + 12 * size)):
            add(small, struck(r, r.uniform(800, 3600), 9, 5, r.uniform(.003, .010), .7, .0004), at + r.exponential(.030), g * r.uniform(.15, .5), pan + r.uniform(-.3, .3))

    for at, s, p, g in [(0, 1, 0, 1.0), (.052, .8, -.4, .7), (.118, 1, .35, .85)]:  # the break itself
        slab(at, s, p, g)
    # slabs coming down: placed by hand so there is air between them, last one is a heavy one
    for at, s, p, g in [(.30, .45, .6, .42), (.41, .75, -.55, .55), (.545, .3, .2, .30), (.64, .95, .25, .72), (.80, .5, -.7, .38),
                        (.90, .35, .75, .28), (1.03, 1.0, -.15, .66), (1.22, .4, .55, .25), (1.36, .6, -.5, .30), (1.61, .3, .3, .16)]:
        slab(at, s, p, g)
        gap = .07 + .09 * s
        for b in range(2):  # bounce
            at += gap * .6 ** b
            slab(at, s * .55, p, g * .34 * .5 ** b)
    # rubble: hundreds of stones, each skipping a little faster every time, trailing off late
    for _ in range(210):
        at = .10 + r.gamma(1.9, .40)
        f = np.exp(r.uniform(np.log(700), np.log(4800)))
        g = r.uniform(.05, .30) * (1500 / f) ** .3 * np.exp(-max(at - .7, 0) / .75)
        gap = r.uniform(.03, .11)
        p = r.uniform(-1, 1)
        for b in range(r.integers(1, 6)):
            add(small, struck(r, f * r.uniform(.94, 1.06), 8, 5, r.uniform(.003, .010) * (1500 / f) ** .4, .7, .0003), at, g, p)
            at += gap
            gap *= r.uniform(.6, .85)
            g *= .62
    for _ in range(55):  # the last stones, rolling out one by one
        at = 1.35 + 1.45 * r.random() ** 1.5
        f = np.exp(r.uniform(np.log(600), np.log(3200)))
        g = r.uniform(.08, .26) * np.exp(-(at - 1.35) / .75)
        p, gap = r.uniform(-.9, .9), r.uniform(.05, .13)
        for b in range(r.integers(2, 5)):
            add(small, struck(r, f * r.uniform(.94, 1.06), 9, 5, r.uniform(.004, .011), .7, .0004), at, g, p)
            at += gap
            gap *= .72
            g *= .6
    # grit: noise chopped into grains so it grinds instead of hissing
    gr = (r.random((n, 2)) < (np.interp(t, [0, .04, .5, 1.2, 2.4, L], [2500, 5200, 2400, 900, 160, 0]) / SR)[:, None]) * r.standard_normal((n, 2)) * r.pareto(2.5, (n, 2)).clip(0, 5)
    grit = svf(gr, 1300, .8, "bp") + .8 * svf(gr, 3400, .9, "bp") + .8 * svf(gr, 520, 1, "bp")
    grit *= np.interp(t, [0, .02, .16, .4, 1.1, 2.0, L], [.7, 1, .8, .34, .26, .10, .0])[:, None]
    dust = filt(noise(r, n, 2, -3), "bandpass", [200, 5000]) * (ad(n, .03, .16) + .16 * ad(n, .3, .6, start=.2))[:, None]
    rum = filt(noise(r, n, 1, -6)[:, 0], "bandpass", [45, 170]) * (ad(n, .01, .16) + .40 * ad(n, .25, .45, start=.22)) * np.exp(.5 * np.clip(wander(r, n, 13)[:, 0], -2, 2))
    # burst: the moment the wall lets go
    burst = svf(noise(r, n, 2, -2) * .6 + noise(r, n, 1, -2) * .7, 500 + 9000 * np.exp(-t / .04), .8, "lp") * (ad(n, .0003, .020) + .5 * ad(n, .002, .04, start=.05) + .7 * ad(n, .002, .06, start=.117))[:, None]
    sub = sweep(42 + 70 * np.exp(-t / .05)) * ad(n, .008, .13, hold=.05)
    dry = sat(norm(big) * 1.3, 2.6, .1) * .95 + sat(norm(crk), 3.0) * .75 + sat(norm(small), 2.0) * .70 + norm(grit) * .48 + norm(dust) * .16 \
        + st(norm(rum)) * .34 + sat(norm(burst), 4) * .72 + st(sat(sub, 2)) * .34
    ir = room(r, 1.6, [(120, .8), (500, 1.1), (2000, .9), (6000, .5)],
              [(.015, .35, -.7, 5000), (.027, .3, .7, 4000), (.049, .25, -.3, 3000), (.083, .2, .4, 2500)], .01)
    x = dry + conv(filt(dry, "highpass", 130), ir) * .20
    x = comp(x / np.abs(x).max(), -8, 1.7, .010, .12)
    return master(shelf(eq(x, 700, 1.5, .8), 4500, 1.0), 2.0, 5.0, fade=.7)


def energy():
    """A split second of suck-in, silence, then a plasma discharge that screams downwards over a snarling beam."""
    r = np.random.default_rng(5)
    L = 2.9
    H = .15  # the hit
    n = n_(L)
    t = tt(L)
    u = np.maximum(t - H, 0)
    on = (t >= H) * 1.0
    # suck-in: rises and speeds up, stops dead just before the hit
    k = n_(H - .012)
    tk = np.arange(k) / k
    pre = svf(noise(r, k, 2), 300 * 24 ** tk, 2.5, "bp") * .9 + st(sat(sweep(140 * 16 ** (tk ** 1.4)) * .5 + .4 * sweep(211 * 16 ** (tk ** 1.4)), 2))
    pre = norm(pre * (tk ** 2.2)[:, None]) * np.minimum(1, (1 - tk) * k / 96)[:, None]
    # scream: a voice falling two octaves and more, slow enough to follow, with a shiver in it
    viv = 1 + .03 * np.sin(2 * np.pi * 17 * u) * np.clip(u / .1, 0, 1)
    f0 = (150 + 900 * np.exp(-u / .22) + 2600 * np.exp(-u / .035)) * viv
    scream = np.zeros((n, 2))
    for d, p, g in [(1, 0, 1), (1.008, -.9, .7), (.992, .9, .7), (.5, 0, .8)]:
        mod = sweep(f0 * d * 2.0) * (.7 + 1.6 * np.exp(-u / .2)) + sweep(f0 * d * 3.01) * .5 * np.exp(-u / .12)
        scream += st(np.sin(2 * np.pi * np.cumsum(f0 * d) / SR + mod), p) * g
    scream = sat(norm(scream) * (ad(n, .0008, .34, hold=.06, start=H))[:, None], 2.0)
    # beam: detuned saws, pitch sagging, a vowel-like filter closing, chopped by a snarl that slows down
    beam = np.zeros((n, 2))
    pf = 1 + .8 * np.exp(-u / .06) + .010 * wander(r, n, 9)[:, 0] - .30 * np.clip(u / 1.7, 0, 1)
    for m, g in [(.5, .7), (1, 1), (1.5, .55), (2, .7), (3, .35)]:
        for s in (-1, -.35, .4, 1):
            beam += st(saw(98 * m * pf * (1 + s * .006), r.random()), s * .8) * g
    rate = 19 + 21 * np.exp(-u / .5)
    snarl = 1 - .72 * (.5 + .5 * sweep(rate * (1 + .10 * wander(r, n, 12)[:, 0]))) ** 1.5
    bf = 380 + 5500 * np.exp(-u / .16) + 2400 * np.exp(-u / .55)
    benv = ad(n, .004, .36, hold=.26, start=H)
    beam = svf(beam, bf, 3.0, "lp") + .7 * svf(beam, bf * .42, 4, "bp")
    beam = sat(norm(beam * benv[:, None]) * 1.2, 2.6, .1) * snarl[:, None]
    # plasma: noise torn by the same snarl through narrow moving resonances and a flanger
    pl = noise(r, n, 2, -1.5) * .8 + noise(r, n, 1, -1.5) * .5
    c1 = 650 + 5200 * np.exp(-u / .25)
    pl = svf(pl, c1, 3.5, "bp") + .8 * svf(pl, c1 * 2.1, 4.5, "bp") + .5 * svf(pl, 300 + 600 * np.exp(-u / .3), 2, "bp")
    ix = np.arange(n) - (.0006 + .0034 * (1 - np.exp(-u / .5))) * SR
    pl = pl + .85 * np.stack([np.interp(ix, np.arange(n), pl[:, 0]), np.interp(ix - 9, np.arange(n), pl[:, 1])], 1)
    pl = sat(norm(pl * (ad(n, .0015, .28, hold=.08, start=H) * (.2 + .8 * snarl))[:, None]), 2.4)
    # impact under it
    hit = svf(noise(r, n, 2) * .6 + noise(r, n, 1) * .7, 900 + 13000 * np.exp(-u / .02), .7, "lp") * (ad(n, .0003, .014, start=H) + .35 * ad(n, .001, .04, start=H + .012))[:, None]
    hit = sat(norm(hit), 4)
    boom = sat(sweep(49 + 210 * np.exp(-u / .03) + 45 * np.exp(-u / .22)) * ad(n, .004, .24, hold=.08, start=H), 2.8, .12)
    # arcs: electric chirps, each buzzing at its own rate
    arcs = np.zeros((n, 2))
    for i in range(30):
        at = H + .05 + .95 * r.beta(1, 1.8)
        k2 = n_(r.uniform(.018, .075))
        s = np.arange(k2) / k2
        buzz = (sweep(np.full(k2, r.uniform(90, 240))) > .1) * .9 + .1
        y = sweep(r.uniform(3200, 8500) * r.uniform(.12, .35) ** s) + .35 * r.standard_normal(k2)
        y = y * filt(buzz, "lowpass", 3000, 1) * np.sin(np.pi * s ** .35) ** 1.2
        add(arcs, y, at, r.uniform(.25, 1) * np.exp(-(at - H) / .7), r.uniform(-1, 1))
    arcs = filt(filt(sat(arcs, 2.0), "highpass", 1200), "lowpass", 11000, 2)
    dry = (hit * .80 + scream * .62 + beam * .80 + pl * .55 + st(boom) * .52 + arcs * .36) * on[:, None]
    add(dry, pre, 0, .36)
    ir = room(r, 2.4, [(120, 1.2), (500, 1.7), (2000, 1.6), (6000, 1.0)],
              [(.021, .3, -.8, 6000), (.037, .28, .8, 5000), (.11, .22, -.5, 3000), (.19, .18, .6, 2500)], .015, 10000, 30)
    x = dry + conv(filt(dry, "highpass", 200), ir) * .17
    x *= (1 - .97 * ((t > H - .012) & (t < H)))[:, None]  # the gap before the hit stays empty
    x = comp(x / np.abs(x).max(), -8, 1.8, .012, .15)
    return master(shelf(eq(x, 1800, 1.5, .8), 5000, 3), .5, 5.0, fade=.8)


ALL = dict(punch=punch, sword=sword, explosion=explosion, rock=rock, energy=energy)
if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for name in sys.argv[1:] or ALL:
        x = ALL[name]()
        d = np.random.default_rng(0).random((2, *x.shape))
        sf.write(OUT / f"{name}.wav", x + (d[0] - d[1]) / 32768, SR, subtype="PCM_16")  # 16 bit, dithered
        print("wrote", name)
