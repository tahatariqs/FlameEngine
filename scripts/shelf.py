"""Builds Flame Audio's shelf of real recordings: python scripts/shelf.py <folder with FSD50K's clips and metadata>

The owner allows recordings only if they are free of any licence condition, really good, and close to Flame's own sound. So: only clips
their makers gave away under CC0 (Creative Commons Zero) on Freesound, taken from FSD50K, the collection that checked what is in them.
PICKS was chosen by hand from about 4,700 such clips after a machine threw out the noisy, clipped, dull and wrong ones. The second half
of it, the sounds that lead (LEADS), came later: whole events, picked from the 253,497 CC0 clips in the list of Freesound sounds that LAION
collected, as benjamin-paine/freesound-laion-640k on Hugging Face has them with maker and licence. Their clips lie beside the others, and
meta/more.json says for each what FSD50K's own list says: title, uploader, license. Left out on purpose: anything cut from a video, a film or somebody else's sound, finished designed effects, music and words.

What happens to a clip here: only the one event is kept, rumble below it goes, what is left of its hiss is faded away, its colour is
pulled part of the way to the middle of its family so takes can stand next to each other, and its level is set. Nothing is downloaded."""
from __future__ import annotations

import json
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter1d, uniform_filter1d
from scipy.signal import resample_poly, sosfiltfilt, butter

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from flame_audio import files  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "src/flame_audio/data/shelf"
RATE = 48000
# family: (longest take in seconds, rumble below this goes, kind, {freesound id: how many takes, or [[from, to], ...]})
PICKS = {
    "cloth": (1.1, 90, "hit", {"172627": 1, "172623": 1, "172625": 2, "172624": 2, "172629": 1, "172622": 1, "389170": 2, "378915": 1, "97167": 2, "396429": 1, "244976": 1, "244978": 1}),
    "tear": (1.6, 90, "hit", {"181770": 1, "178844": 2, "389805": 2, "93346": 1, "158526": 1, "389465": 1, "133440": 2}),
    "flesh": (0.6, 45, "hit", {"187136": 2, "346693": 1, "346695": 1, "346692": 1, "346694": 1, "389990": 1, "388274": 1, "326954": 3, "148995": 1, "148997": 1, "369115": 1, "369116": 1}),
    "gore": (0.8, 70, "hit", {"234237": 3, "178021": 2, "360942": 1, "361030": 1, "402402": 1, "269271": 1}),
    "bone": (0.7, 90, "hit", {"249811": 3, "160828": 3, "382258": 3, "360794": 2, "336619": 1}),
    "stone": (0.5, 40, "hit", {"369981": 9}),  # one stone dropped nine times. Fists on a wall and dragged blocks were here before: under falling rocks they were bubbles
    "rubble": (2.4, 60, "long", {"164747": [[0.0, 1.05], [2.2, 3.2], [4.35, 5.3], [10.4, 11.6]], "249922": 2}),
    "wood": (0.7, 45, "hit", {"349264": 1, "349266": 1, "386224": 1, "256857": 1, "378636": 2, "96471": 1, "349296": 1, "151088": 1}),
    "splinter": (1.4, 70, "hit", {"354104": 3, "354098": 2, "183450": 2, "378292": 4, "378287": 3, "219042": 2}),
    "glass": (2.2, 80, "hit", {"328611": 1, "422240": 3, "199906": 1, "163364": 3, "112213": 2, "376462": 1, "164329": 2}),
    "metal": (1.6, 70, "hit", {"219627": 2, "176227": 2, "321889": 2, "434339": 2, "182821": 1, "386300": 1, "386219": 1, "363181": 1}),
    "blade": (1.2, 150, "hit", {"118796": 1, "118799": 1, "336586": 1, "198056": 2, "382973": 2, "259559": 2}),
    "ice": (0.9, 80, "hit", {"119452": 2, "263931": 3, "342546": 3, "270492": 2, "135445": 1}),
    "flame": (7.0, 60, "bed", {"164471": 1, "378639": 1, "415201": 1, "288937": 1, "234550": 1}),
    "ignite": (2.0, 40, "long", {"415155": 1, "386751": 2, "339940": 1, "249809": 2}),
    "spark": (1.0, 120, "hit", {"396240": 5, "316682": 1, "376837": 2, "386381": 1}),
    "thunder": (6.5, 25, "long", {"194849": 2, "96080": 1, "349489": 1, "200990": 1, "191992": 1, "240228": 1, "238626": 1}),
    "blast": (4.5, 25, "long", {"251759": 1, "34708": 2, "393581": 2, "368586": 1}),
    "splash": (2.6, 40, "long", {"148317": 1, "320330": 1, "415668": 1, "417992": 1, "389620": 1, "243519": 1, "316595": 1, "406765": 1}),
    "whoosh": (0.9, 60, "hit", {"398608": 2, "263595": 2, "380488": 3, "427823": 1, "353048": 1, "394004": 1, "352719": 1}),
    "gravel": (0.6, 60, "hit", {"401346": 4, "249922": 3, "319224": 2}),
    "step": (0.5, 40, "hit", {"392483": 3, "234860": 2, "51145": 2, "405114": 2}),
    "breath": (1.4, 90, "long", {"414213": 1, "401333": 1, "344416": 1, "344415": 1, "386573": 1, "338197": 1, "399291": 1, "234335": 1}),
    "slam": (1.4, 35, "hit", {"324509": 1, "371050": 1, "378865": 1, "52154": 1, "361823": 1, "406628": 1, "369924": 1}),
    "chain": (1.6, 120, "hit", {"386213": 1, "386218": 1, "390139": 2, "340534": 1, "267902": 2}),
    "night": (9.0, 90, "bed", {"203597": 1, "263865": 1, "129678": 1}),
    "train": (9.0, 35, "bed", {"341275": 1, "363737": 1, "340466": 1}),
    # these lead: whole events, as they happened
    "smash": (1.5, 30, "hit", {"522098": [[0.0, 1.03]], "522099": [[0.0, 1.27]], "569501": [[0.0, 1.0]], "569502": [[0.0, 1.0]], "569507": [[0.0, 1.0]], "569508": [[0.0, 1.0]]}),
    "scree": (5.0, 60, "long", {"569743": [[0.13, 4.3]], "569735": [[0.06, 5.06]], "569734": [[0.06, 2.08]], "569745": [[0.105, 3.4]], "569739": [[0.13, 2.15]], "569746": [[0.025, 4.54]], "569744": [[0.115, 2.79]], "385358": [[0.12, 3.64]]}),  # boulders rolling down a slope were here too and are out: they are heard as hooves and footsteps
    "boom": (6.0, 25, "hit", {"97896": [[0.185, 6.0]], "530162": [[0.0, 5.5]], "530163": [[0.0, 6.0]], "516914": [[0.285, 5.04]], "251759": 1}),  # out: a mine and distant dynamite, heard as wind, rain and thunder
    "fist": (0.6, 30, "hit", {"369326": [[0.435, 0.81], [6.13, 6.5], [5.09, 5.48]], "369325": [[3.67, 4.18], [6.12, 6.58], [8.305, 8.8]], "269022": [[0.185, 0.66]], "269027": [[0.25, 0.75]], "269230": [[0.14, 0.75]], "439747": [[0.12, 0.5]], "162370": [[0.575, 0.93]], "339620": [[2.24, 2.52], [0.02, 0.3]], "464498": [[0.23, 0.63]]}),
    "swing": (0.6, 40, "hit", {"395265": [[0.0, 0.26]], "395264": [[0.0, 0.28]], "395263": [[0.0, 0.23]], "395266": [[0.0, 0.34]], "394875": [[0.09, 0.41]], "390776": [[0.175, 0.51]], "390775": 1, "390777": 1, "614177": [[6.135, 6.67]]}),
    "steel": (1.2, 150, "hit", {"581594": [[0.28, 1.36]], "431222": [[18.665, 19.68], [27.12, 27.89]], "577620": [[0.0, 0.84]], "468695": [[0.14, 1.17]], "276872": [[1.125, 1.53], [2.15, 2.55]]}),
    "arc": (2.0, 60, "long", {"449719": [[8.99, 10.72]], "136542": [[0.0, 0.75]], "512471": [[0.0, 0.22]]}),
    "doorpull": (1.0, 45, "hit", {"630549": [[0.0, 0.34], [2.75, 3.09], [5.5, 6.09]], "630562": [[0.05, 0.69], [4.45, 5.38], [8.8, 9.54]], "125959": [[0.05, 0.6]]}),  # a car door opened: handle, latch, seal, and cut before it swings against its stop
    "doorshut": (1.0, 35, "hit", {"113189": 1, "630549": [[1.2, 1.95], [4.35, 5.1], [7.35, 8.15]], "630562": [[2.55, 3.3], [6.95, 7.7], [10.45, 11.2]], "125959": [[1.65, 2.35]], "631839": [[4.85, 5.4]]}),
    "starter": (1.0, 50, "long", {"113200": [[0.0, 0.72]], "113192": [[0.0, 0.6]], "113193": [[0.0, 0.6]]}),  # the starter motor turning a big engine over
    "shift": (0.4, 40, "long", {"457560": [[3.56, 3.84], [5.66, 5.9]]}),  # a fast gearbox under full power, from outside
    "pop": (0.14, 160, "hit", {"478756": [[6.37, 6.45], [6.51, 6.6], [7.16, 7.27], [11.29, 11.4]], "505321": [[0.995, 1.09], [2.035, 2.125], [2.13, 2.23]]}),  # what is left of the fuel goes off in the exhaust when the driver lets go
    "bang": (0.6, 60, "hit", {"478756": [[6.635, 6.9]], "505321": [[2.27, 2.62], [3.45, 4.0]], "385935": 1}),  # the same, all at once
    "squeal": (1.5, 500, "long", {"71741": [[5.12, 5.62], [6.05, 7.4]], "71739": [[8.0, 9.4]]}),  # tyres that let go
}


# Whole engines, for flame_audio/revs.py (somebody talks at 2.8 s and after 19 s in the V8's clip, and perhaps at 4.6 s; that is left out): a clip, and stretches of it as [[second, turns of the whole engine cycle a second], ...], read off
# its picture by hand and made exact below. A cycle is two turns of the crank: 60 of them a second are 7,200 turns a minute.
ENGINES = {
    "v8": ("241083", [("pull", [[1.55, 7.0], [1.7, 11.5], [1.9, 14.2], [2.08, 14.9]]), ("coast", [[2.1, 14.9], [2.5, 13.4], [2.78, 12.3]]), ("coast", [[3.38, 10.0], [3.5, 9.8], [4.35, 9.4]]),
                      ("coast", [[5.2, 61], [5.5, 47.5], [6.0, 34], [6.35, 25]]), ("pull", [[6.5, 23.5], [6.8, 25.5], [7.0, 31], [7.2, 40], [7.5, 45.5], [8.25, 47.5], [8.4, 52.5], [8.5, 65], [8.6, 73]]),
                      ("coast", [[8.65, 73], [9.0, 52], [9.5, 36], [9.9, 24]]), ("pull", [[10.6, 14.6], [11, 17], [11.5, 22.5], [12, 24.5], [12.7, 27], [14, 27.2], [14.5, 33], [15, 39.5], [15.6, 41], [15.82, 42], [15.9, 52], [16.0, 66], [16.08, 70]]),
                      ("coast", [[16.2, 68], [16.5, 51], [17, 34], [17.3, 27]])]),
    "v10": ("457560", [("pull", [[0.85, 15], [1.0, 18.2], [1.5, 26.7], [2.5, 42.1], [3.5, 62.8], [3.55, 63.7]]), ("pull", [[3.88, 45.6], [3.95, 46.3], [5.5, 63.3], [5.64, 64.6]]), ("pull", [[6.0, 51.4], [6.2, 52.2], [7.8, 61.6], [7.86, 61.8]])]),
    # a twelve from right behind its exhaust, never above 3,200 turns a minute: the chest of the other two. Six strokes a turn, so 26 here is as many strokes a second as 39 in the V8
    "pipe": ("113181", [("pull", [[3.12, 9.5], [3.3, 12.8], [3.5, 19.3], [3.7, 25], [3.92, 26.4]]), ("coast", [[3.95, 26.4], [4.2, 25], [4.5, 21], [4.8, 18.5]]), ("pull", [[4.9, 18.8], [5.1, 22.5], [5.3, 29], [5.45, 32.7]]),
                        ("coast", [[5.5, 33], [5.8, 31], [6.2, 26.5], [6.6, 20], [7.1, 12.5]]), ("pull", [[7.65, 10.5], [7.85, 14], [8.1, 23.5], [8.25, 26.5]]), ("coast", [[8.4, 26.8], [8.8, 23.5], [9.2, 18], [9.6, 12.5]]),
                        ("pull", [[10.2, 11], [10.4, 15.5], [10.6, 24], [10.78, 27.8]]), ("coast", [[10.95, 28], [11.3, 24.5], [11.7, 18.5], [12.1, 13]]), ("pull", [[13.12, 11], [13.3, 17], [13.5, 26], [13.7, 29.3]]), ("coast", [[13.8, 29.3], [14.2, 25], [14.6, 19], [15.1, 12.5]])]),
}


def follow(x: np.ndarray, path: list, hop: float = 0.02, reach: float = 0.07) -> np.ndarray:
    """The speed of the engine every `hop` seconds: near the path drawn by hand, the row of tones that stands out most, without jumps."""
    a = np.array(path, float)
    at = np.arange(a[0, 0], a[-1, 0], hop)
    base, ratio = np.exp(np.interp(at, a[:, 0], np.log(a[:, 1]))), np.exp(np.arange(-reach, reach + 1e-9, 0.002))
    n, size = int(0.16 * RATE), 1 << 16
    b, rows = RATE / size, []
    for t, c in zip(at, base):
        i = int(t * RATE)
        s = x[max(0, i - n // 2):i + n // 2]
        s = np.log(np.abs(np.fft.rfft(s * np.hanning(len(s)), size))[:int(1600 / b)] + 1e-7)
        s = s - uniform_filter1d(s, int(3 * c / b))
        k = np.arange(1, min(24, int(1450 / c)) + 1)
        rows.append([np.interp(c * q * k / b, np.arange(len(s)), s).mean() for q in ratio])
    best, back, j = np.array(rows[0]), [], 6
    slow = 0.03 * np.abs(np.arange(-j, j + 1))
    for r in rows[1:]:
        p = np.pad(best, j, constant_values=-1e9)
        w = np.stack([p[q:q + len(best)] for q in range(2 * j + 1)]) - slow[:, None]
        back.append(w.argmax(0) - j)
        best = w.max(0) + r
    k = [int(best.argmax())]
    for q in back[::-1]:
        k.append(int(np.clip(k[-1] + q[k[-1]], 0, len(ratio) - 1)))
    return gaussian_filter1d(base * ratio[np.array(k[::-1])], 2)


def load(folder: Path, i: str) -> np.ndarray:
    with wave.open(str(folder / "clips" / f"{i}.wav")) as w:
        r, ch = w.getframerate(), w.getnchannels()
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, ch).mean(1) / 32768
    return resample_poly(x, 160, 147) if r == 44100 else x if r == RATE else resample_poly(x, RATE, r)


def level(x: np.ndarray, ms: float = 3) -> tuple[np.ndarray, int]:
    k = int(RATE * ms / 1000)
    n = len(x) // k
    return 20 * np.log10(np.sqrt((x[:n * k].reshape(n, k) ** 2).mean(1)) + 1e-7), k


def events(x: np.ndarray, longest: float, want: int) -> list[tuple[int, int]]:
    """The loudest clean beginnings, each with its tail up to the next one."""
    db, k = level(x)
    floor, top = max(np.quantile(db, 0.05), db.max() - 62), db.max()
    at, i = [], 2
    while i < len(db):
        if db[i] > max(floor + 16, top - 24) and db[i] - db[max(0, i - 16):max(1, i - 2)].min() > 12:
            j = i + int(np.argmax(db[i:i + 40]))
            at.append((i, j))
            i = j + 30
        else:
            i += 1
    if not at:
        at = [(int(np.argmax(db)), int(np.argmax(db)))]
    out = []
    for q, (i, j) in enumerate(at):
        end = at[q + 1][0] - 2 if q + 1 < len(at) and longest < 1.5 and at[q + 1][0] - j > 40 else len(db)
        quiet = np.flatnonzero(np.convolve(db[j:end], np.ones(12) / 12, "same") < max(floor + 5, db[j] - 50))
        z = min(j + (int(quiet[0]) if len(quiet) else end - j), i + int(longest * RATE / k), end)
        out.append((db[j], max(0, i - 3) * k, z * k))
    out.sort(reverse=True)
    return sorted((a, b) for _, a, b in out[:want])


def bed(x: np.ndarray, longest: float) -> tuple[int, int]:
    db, k = level(x, 50)
    m = min(int(longest / 0.05), len(db))
    a = min(range(0, len(db) - m + 1, 4), key=lambda q: np.std(db[q:q + m]) + 0.08 * np.ptp(db[q:q + m]))
    return a * k, (a + m) * k


def bands(x: np.ndarray) -> np.ndarray:
    p, f = np.abs(np.fft.rfft(x, 1 << 17)) ** 2, np.fft.rfftfreq(1 << 17, 1 / RATE)
    e = 62.5 * 2 ** np.arange(0, 8.5, 0.5)
    return 10 * np.log10(np.array([p[(f >= a / 1.19) & (f < a * 1.19)].mean() for a in e]) / p.sum() + 1e-12), e


def write(path: Path, x: np.ndarray) -> None:
    x = np.round(x * 32767 + np.random.default_rng(0).triangular(-1, 0, 1, len(x))).astype("<i2")
    subprocess.run([files.ffmpeg(), "-y", "-v", "error", "-f", "s16le", "-ar", str(RATE), "-ac", "1", "-i", "-", "-c:a", "flac", "-compression_level", "12", "-fflags", "+bitexact", "-flags:a", "+bitexact", str(path)], input=x.tobytes(), check=True)


def main(folder: Path) -> None:
    info, licence = {}, "http://creativecommons.org/publicdomain/zero/1.0/"
    for s in ("dev", "eval"):
        info |= json.loads((folder / "meta" / f"{s}_clips_info_FSD50K.json").read_text(encoding="utf-8"))
    info |= json.loads((folder / "meta" / "more.json").read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    shelf, credits = {}, {}
    for kind, (longest, low, how, picks) in PICKS.items():
        takes = []
        for i, want in picks.items():
            if info[i]["license"] != licence:
                raise SystemExit(f"{i} is not CC0")
            x = sosfiltfilt(butter(2, low, "high", fs=RATE, output="sos"), load(folder, i))
            spans = [bed(x, longest)] if how == "bed" else [(int(a * RATE), int(b * RATE)) for a, b in want] if isinstance(want, list) else events(x, longest, want)
            for a, b in spans:
                y = x[a:b].copy()
                if len(y) < 0.03 * RATE:
                    continue
                if how == "bed":  # end over start, so it can go round
                    f = int(0.6 * RATE)
                    u = np.sqrt(np.linspace(0, 1, f))
                    y[:f] = y[:f] * u + y[-f:] * u[::-1]
                    y = y[:-f]
                else:
                    db, k = level(y)
                    fall = np.clip((db - (db.max() - 58)) / 10, 0, 1)  # its own hiss goes with it
                    j = int(np.argmax(db))
                    fall[:j] = 1
                    fall = np.minimum.accumulate(np.convolve(np.pad(fall, 8, "edge"), np.ones(17) / 17, "valid"))
                    y *= np.interp(np.arange(len(y)), np.arange(len(fall)) * k, fall)
                    m = min(int(0.03 * RATE), len(y) // 3)
                    y[-m:] *= np.linspace(1, 0, m) ** 2
                    y[:48] *= np.linspace(0, 1, 48)
                takes.append((i, a / RATE, y))
        middle = np.median([bands(y)[0] for _, _, y in takes], 0)
        rows, parts, at = [], [], 0
        for i, t, y in takes:
            b, e = bands(y)
            pull = np.clip(0.5 * (middle - b), -5, 5)  # half of the way to its family, never far
            z = np.fft.rfft(y, 2 * len(y))
            y = np.fft.irfft(z * 10 ** (np.interp(np.log2(np.maximum(np.fft.rfftfreq(2 * len(y), 1 / RATE), 1)), np.log2(e), pull) / 20))[:len(y)]
            y *= (0.09 / max(np.sqrt((y ** 2).mean()), 1e-9)) if how == "bed" else 0.8 / max(np.abs(y).max(), 1e-9)
            y = np.clip(y, -0.97, 0.97)
            rows.append({"id": int(i), "at": at, "n": len(y)})
            parts += [y, np.zeros(480)]
            at += len(y) + 480
            v = info[i]
            credits[i] = {"id": int(i), "title": v["title"], "author": v["uploader"], "page": f"https://freesound.org/s/{i}/", "licence": "CC0 1.0", "used in": sorted({kind, *credits.get(i, {}).get("used in", [])})}
        write(OUT / f"{kind}.flac", np.concatenate(parts))
        shelf[kind] = {"kind": how, "takes": rows}
        print(f"{kind:9} {len(rows):3} takes {at / RATE:6.1f} s {(OUT / f'{kind}.flac').stat().st_size / 1e6:5.2f} MB")
    for name, (i, stretches) in ENGINES.items():
        if info[i]["license"] != licence:
            raise SystemExit(f"{i} is not CC0")
        x, rows, parts, at = sosfiltfilt(butter(2, 35, "high", fs=RATE, output="sos"), load(folder, i)), [], [], 0
        for kind, path in stretches:
            y = x[int(path[0][0] * RATE):int(path[-1][0] * RATE)]
            loud = np.sqrt(gaussian_filter1d(y ** 2, 4800))  # every moment as loud as the next: how loud an engine is, is up to the driver
            y = np.clip(y * 0.13 / np.maximum(loud, 0.05 * loud.max()), -0.97, 0.97)
            rows.append({"at": at, "n": len(y), "pull": kind == "pull", "speed": [round(float(c), 2) for c in follow(x, path)]})
            parts += [y, np.zeros(480)]
            at += len(y) + 480
        write(OUT / f"engine-{name}.flac", np.concatenate(parts))
        shelf[f"engine-{name}"] = {"kind": "engine", "id": int(i), "takes": rows}
        v = info[i]
        credits[i] = {"id": int(i), "title": v["title"], "author": v["uploader"], "page": f"https://freesound.org/s/{i}/", "licence": "CC0 1.0", "used in": sorted({f"engine-{name}", *credits.get(i, {}).get("used in", [])})}
        print(f"engine-{name} {at / RATE:6.1f} s {(OUT / f'engine-{name}.flac').stat().st_size / 1e6:5.2f} MB")
    (OUT / "shelf.json").write_text(json.dumps(shelf, separators=(",", ":")) + "\n", encoding="utf-8")
    rows = sorted(credits.values(), key=lambda c: (c["used in"][0], c["id"]))

    def clean(s: str) -> str:
        return re.sub(r"[|\r\n]+", " ", s).strip()
    (OUT / "SOURCES.md").write_text(f"""# Real recordings on Flame Audio's shelf

{len(rows)} clips by {len({c['author'] for c in rows})} people. Every one was given to everyone by its maker on Freesound under Creative Commons Zero (CC0 1.0,
https://creativecommons.org/publicdomain/zero/1.0/): use it for anything, no credit needed. They are named here because they earned it.

The families smash, scree, boom, fist, swing, steel, arc, doorpull, doorshut, starter, shift, pop, bang and squeal and the three engines were found with the list of Freesound sounds that LAION collected
(benjamin-paine/freesound-laion-640k on Hugging Face), which names the licence of each. The others were taken from FSD50K (Fonseca, Favory, Pons, Font, Serra: "FSD50K: an open dataset of human-labeled sound events", 2022). As a
collection FSD50K is CC BY 4.0; only its CC0 clips are used. Flame cut single events out of them, removed rumble and hiss, and set their colour and level.

| Family | Clip | Made by | Page |
|---|---|---|---|
""" + "\n".join(f"| {', '.join(c['used in'])} | {clean(c['title'])} | {clean(c['author'])} | {c['page']} |" for c in rows) + "\n", encoding="utf-8")
    print(len(rows), "clips,", sum(p.stat().st_size for p in OUT.iterdir()) / 1e6, "MB")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
