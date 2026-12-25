"""Sounds of a mouth without a voice: breathing, and whispered words. A whisper is noise, shaped by the same mouth that shapes speech, so any
words can be tried; how well they are understood is for a person to judge."""
from __future__ import annotations

import re

import numpy as np

from .sources import source
from .synth import RATE, TAU, curve, cut, noise, samples, scatter, swell, times, wander

SIZE = {"man": 1.0, "woman": 1.17, "kid": 1.34, "giant": 0.68, "elder": 0.97, "monster": 0.6}  # how far up the mouth's resonances sit

# vowels: three resonances in Hz. A pair is a glide from one to the other
VOICED = {"IY": (300, 2300, 3000), "IH": (420, 2000, 2550), "EH": (570, 1820, 2500), "AE": (720, 1700, 2420), "AA": (760, 1180, 2450), "AO": (580, 880, 2450), "UH": (460, 1080, 2250), "UW": (330, 950, 2250),
          "AH": (650, 1230, 2420), "ER": (490, 1350, 1700), "L": (370, 1080, 2700), "R": (360, 1180, 1600), "W": (330, 700, 2200), "Y": (300, 2250, 3000), "M": (260, 1050, 2200), "N": (270, 1600, 2600), "NG": (270, 2100, 2700)}
GLIDE = {"AY": ("AA", "IY"), "EY": ("EH", "IY"), "OW": ("AO", "UW"), "AW": ("AA", "UW"), "OY": ("AO", "IY")}
LONG = {"IY": 0.15, "UW": 0.15, "AA": 0.15, "AO": 0.15, "AE": 0.14, "ER": 0.14, "L": 0.07, "R": 0.07, "W": 0.07, "Y": 0.06, "M": 0.08, "N": 0.07, "NG": 0.09}
SOFT = {"L": -5, "R": -5, "W": -6, "Y": -5, "M": -12, "N": -11, "NG": -11}
HISS = {"S": (6600, 1.6, 0.13, 0), "Z": (6200, 1.6, 0.10, -4), "SH": (3600, 1.5, 0.13, 0), "ZH": (3300, 1.5, 0.10, -4), "F": (5200, 0.5, 0.10, -11), "V": (4200, 0.5, 0.07, -14), "TH": (6000, 0.5, 0.10, -12), "DH": (4800, 0.5, 0.05, -15)}
STOP = {"T": (4800, 1.2, 0.05, -3), "D": (4000, 1.2, 0.03, -7), "K": (2300, 1.8, 0.055, -3), "G": (2000, 1.8, 0.035, -7), "P": (1100, 0.7, 0.05, -7), "B": (900, 0.7, 0.03, -10), "CH": (3700, 1.4, 0.10, -1), "JH": (3400, 1.4, 0.07, -5)}
WORDS = {k: v.split() for k, v in {
    "i": "AY", "a": "AH", "the": "DH AH", "see": "S IY", "you": "Y UW", "your": "Y AO R", "youre": "Y AO R", "are": "AA R", "me": "M IY", "my": "M AY", "we": "W IY", "he": "HH IY", "she": "SH IY", "be": "B IY",
    "help": "HH EH L P", "behind": "B IH HH AY N D", "run": "R AH N", "come": "K AH M", "here": "HH IY R", "there": "DH EH R", "where": "W EH R", "dont": "D OW N T", "cant": "K AE N T", "wont": "W OW N T", "look": "L UH K",
    "leave": "L IY V", "get": "G EH T", "out": "AW T", "now": "N AW", "die": "D AY", "dead": "D EH D", "death": "D EH TH", "hello": "HH AH L OW", "who": "HH UW", "why": "W AY", "what": "W AH T", "is": "IH Z", "it": "IH T",
    "to": "T UW", "too": "T UW", "two": "T UW", "do": "D UW", "no": "N OW", "not": "N AA T", "yes": "Y EH S", "please": "P L IY Z", "follow": "F AA L OW", "stay": "S T EY", "wake": "W EY K", "up": "AH P", "hide": "HH AY D",
    "found": "F AW N D", "mine": "M AY N", "blood": "B L AH D", "night": "N AY T", "dark": "D AA R K", "with": "W IH TH", "us": "AH S", "one": "W AH N", "soul": "S OW L", "souls": "S OW L Z", "in": "IH N", "of": "AH V",
    "know": "N OW", "play": "P L EY", "was": "W AH Z", "have": "HH AE V", "wants": "W AA N T S", "want": "W AA N T", "alone": "AH L OW N", "never": "N EH V ER", "forever": "F AO R EH V ER", "closer": "K L OW S ER", "over": "OW V ER",
    "watching": "W AA CH IH NG", "waiting": "W EY T IH NG", "coming": "K AH M IH NG", "remember": "R IH M EH M B ER", "eyes": "AY Z", "turn": "T ER N", "around": "AH R AW N D", "back": "B AE K", "go": "G OW", "away": "AH W EY",
    "listen": "L IH S AH N", "quiet": "K W AY AH T", "shadow": "SH AE D OW", "secret": "S IY K R AH T", "hungry": "HH AH NG G R IY", "find": "F AY N D", "kill": "K IH L", "home": "HH OW M", "open": "OW P AH N", "door": "D AO R",
    "name": "N EY M", "time": "T AY M", "last": "L AE S T", "master": "M AE S T ER", "power": "P AW ER", "magic": "M AE JH IH K", "fire": "F AY ER", "water": "W AA T ER", "dragon": "D R AE G AH N", "sword": "S AO R D", "king": "K IH NG",
    "queen": "K W IY N", "ghost": "G OW S T", "awake": "AH W EY K", "sleep": "S L IY P", "dream": "D R IY M", "shh": "SH SH SH", "this": "DH IH S", "that": "DH AE T", "they": "DH EY", "and": "AH N D", "for": "F AO R", "on": "AA N"}.items()}
LETTERS = [  # the rest is spelled out the way English mostly is
    ("tion", "SH AH N"), ("ight", "AY T"), ("ough", "AO"), ("augh", "AO"), ("eigh", "EY"), ("tch", "CH"), ("ing", "IH NG"), ("ch", "CH"), ("sh", "SH"), ("th", "TH"), ("ph", "F"), ("wh", "W"), ("ck", "K"), ("ng", "NG"), ("qu", "K W"),
    ("kn", "N"), ("wr", "R"), ("ee", "IY"), ("ea", "IY"), ("oo", "UW"), ("ou", "AW"), ("ow", "OW"), ("ai", "EY"), ("ay", "EY"), ("oa", "OW"), ("oi", "OY"), ("oy", "OY"), ("au", "AO"), ("aw", "AO"), ("ar", "AA R"), ("or", "AO R"),
    ("er", "ER"), ("ir", "ER"), ("ur", "ER"), ("ie", "IY"), ("ey", "IY"), ("a", "AE"), ("b", "B"), ("c", "K"), ("d", "D"), ("e", "EH"), ("f", "F"), ("g", "G"), ("h", "HH"), ("i", "IH"), ("j", "JH"), ("k", "K"), ("l", "L"), ("m", "M"),
    ("n", "N"), ("o", "AA"), ("p", "P"), ("q", "K"), ("r", "R"), ("s", "S"), ("t", "T"), ("u", "AH"), ("v", "V"), ("w", "W"), ("x", "K S"), ("y", "Y"), ("z", "Z")]
MAGIC_E = {"a": "EY", "i": "AY", "o": "OW", "u": "UW", "e": "IY"}


def sounds(word: str) -> list[str]:
    """The sounds of one English word: known, or spelled out by rule."""
    w = re.sub(r"[^a-z]", "", word.lower())
    if w in WORDS:
        return WORDS[w]
    out, i = [], 0
    late = re.fullmatch(r"(.*)([aiou])([bcdfgklmnprstvz])e", w)  # make, like, hope
    if late:
        w, end = late[1], [MAGIC_E[late[2]], *(["S"] if late[3] == "c" else ["JH"] if late[3] == "g" else dict(LETTERS)[late[3]].split())]
    else:
        end = ["IY"] if len(w) > 2 and w.endswith("y") and w[-2] not in "aeo" else []
        w = w[:-1] if end else w
    while i < len(w):
        for k, v in LETTERS:
            if w.startswith(k, i):
                if not (i and len(k) == 1 and w[i - 1] == k and k not in "aeiou"):  # a double letter is one sound
                    out += v.split()
                i += len(k)
                break
        else:
            i += 1
    return out + end


def script(text: str) -> list[tuple[str, float]]:
    """(sound, seconds) for a line of text, at the pace of somebody whispering slowly."""
    out: list = []
    for part in re.findall(r"[A-Za-z']+|[.,!?;:]+|-+", text):
        if not part[0].isalpha():
            out.append(("_", 0.22))
            continue
        ps = sounds(part)
        for p in ps:
            k = (HISS.get(p) or STOP.get(p) or (0, 0, LONG.get(p, 0.11 if p in VOICED else 0.2)))[2]
            out.append((p, 0.06 if p == "HH" else k + (0.03 if p in STOP else 0)))
        out.append(("_", 0.035))
    while out and out[-1][0] == "_":
        out.pop()
    last = max((i for i, (p, _) in enumerate(out) if p in VOICED or p in GLIDE), default=None)
    if last is not None:  # the last vowel is drawn out
        out[last] = (out[last][0], out[last][1] * 1.9)
    return out


def length(text: str) -> float:
    return round(sum(s for _, s in script(text)) + 0.12, 3)


@source("people", "whispered words: any short line. Close, dry and quiet is what makes it creep", ("Whispering", "Breathing", "Speech"), 1.6, text=None, who=list(SIZE), rough=(0, 1), breath=(0, 2))
def whisper(n, rng, text="I see you", who="woman", rough=0.2, breath=1.0):
    ps = script(text) or [("AH", 0.2)]
    scale, total = SIZE[who], sum(s for _, s in ps) + 0.12
    fit = n / RATE / total
    f, air = [[], [], []], [[0, -60]]
    out, t = np.zeros(n), 0.04 * fit
    base = noise(n, rng, -1.2)

    def bit(at, secs, hz, q, db, shape):
        i, k = int(at * RATE), max(64, int(secs * RATE))
        k = min(k, n - i)
        if k > 32:
            hz = min(hz * scale ** 0.6, 15000)
            x = cut(cut(noise(k, rng), "band", hz, q), "high", hz * 0.45)
            out[i:i + k] += x / max(np.abs(x).max(), 1e-9) * 10 ** (db / 20) * shape(k) * 0.6
    for j, (p, s) in enumerate(ps):
        s *= fit
        after = next((q for q, _ in ps[j:] if q in VOICED or q in GLIDE), "AH") if p == "HH" else p
        if p in GLIDE or p in VOICED or p == "HH":
            a, b = (VOICED[x] for x in (GLIDE[after] if after in GLIDE else (after, after)))
            for i in range(3):
                f[i] += [[t + 0.25 * s, a[i]], [t + 0.8 * s, b[i]]]
            g = -4 if p == "HH" else SOFT.get(p, 0)
            air += [[t + min(0.025, 0.3 * s), g], [t + 0.75 * s, g - 2]]
        elif p in HISS:
            hz, q, _, db = HISS[p]
            bit(t - 0.01, s + 0.025, hz, q, db - 3, lambda k: swell(k, 0.55, 0.5))
            air += [[t + 0.01, -34], [t + s - 0.01, -34]]
        elif p in STOP:
            hz, q, _, db = STOP[p]
            air += [[t, -50], [t + 0.03 * fit, -50]]
            bit(t + 0.03 * fit, s - 0.03 * fit + 0.01, hz, q, db, lambda k: np.exp(-np.arange(k) / k * 3.5) * np.minimum(1, np.arange(k) / 40))
            air += [[t + s, -14]]
        else:
            air += [[t + 0.01, -60], [t + s - 0.005, -60]]
        t += s
    air += [[min(t + 0.05, n / RATE), -60]]
    if f[0]:
        level = 10 ** (curve(sorted(air, key=lambda q: q[0]), n) / 20)
        flutter = np.clip(1 + (0.18 + 0.5 * rough) * wander(n, rng, 28), 0.1, 2.5)
        for i, (q, g) in enumerate(((3.2, 0.55), (7, 1.0), (7, 0.7))):  # breathed, the lowest resonance is weak and wide, and all of them sit a little higher than in speech
            centre = curve(f[i], n) * scale * (1.18, 1.05, 1.02)[i]
            x = cut(base, "band", np.clip(centre, 120, 15000), q)
            out += g * x / max(np.abs(x).max(), 1e-9) * level * flutter
        out += 0.1 * breath * cut(base, "high", 5200) / 3 * level
    return cut(out, "high", 220 * scale)


@source("people", "one breath, in or out: a sleeper, a scared runner, something large in the dark", ("Breathing", "Gasp", "Pant", "Sigh", "Snoring", "Wheeze"), 1.4, how=["in", "out"], who=list(SIZE), rough=(0, 1), wet=(0, 1), power=(0, 1))
def breath(n, rng, how="out", who="man", rough=0.2, wet=0.0, power=0.5):
    scale, t, u = SIZE[who], times(n), np.linspace(0, 1, n)
    e = swell(n, 0.52 if how == "in" else 0.2, 1.4) * np.clip(1 + (0.07 + 0.15 * rough) * wander(n, rng, 29), 0.2, 2)
    bend = (1.3 + 0.15 * u) if how == "in" else (1 - 0.14 * u)  # the throat narrows as it draws in, and falls open as it lets go
    base = noise(n, rng, -3.1)
    x = np.zeros(n)
    for hz, g in ((620, 0.5), (1210, 1.0), (3000, 0.55), (4550, 0.7)):  # narrow, or it is the sea
        y = cut(base, "band", hz * scale * bend * (1 + 0.03 * wander(n, rng, 3)), 5.8)
        x += g * y / max(np.abs(y).max(), 1e-9)
    x = cut(x, "high", 280 * scale)
    r = max(rough, 0.35 if who == "monster" else 0)
    if r > 0.3:  # something loose in the throat flaps
        flap = np.abs(np.sin(np.pi * np.cumsum((26 + 22 * power) * scale ** 0.5 * 2 ** (0.5 * wander(n, rng, 6))) / RATE)) ** 2
        x *= 1 - 0.6 * r + 0.8 * r * flap
    x = x / max(np.abs(x).max(), 1e-9) * e
    if wet:
        for at in scatter(rng, n / RATE, 16 * wet):
            i, k = int(at * RATE), samples(0.02)
            if i + k < n:
                f = rng.uniform(500, 1800) * scale
                x[i:i + k] += 0.35 * wet * e[i] * np.sin(TAU * f * times(k) * (1 + 6 * times(k))) * np.exp(-times(k) / 0.005)
    return x * (0.6 + 0.4 * power) * np.minimum(1, t / 0.02)
