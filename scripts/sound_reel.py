"""Films to hear Flame Audio with: the library one sound after another, and how a sound is put together, changed and varied.

    python scripts/sound_reel.py [library] [built] [--out videos/flame-audio]

Every sound is made by the engine when this runs. The line that moves is where you are in the sound."""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from flame_audio import Sound, files, picture, render
from flame_audio.synth import RATE

W, H, FPS, LEAD, TAIL = 1280, 720, 30, 0.35, 0.45
CACHE = ROOT / "build" / "audio" / ".cache"


def made(d, parts=False):
    """The finished mix. With `parts`, also every layer, without echo, at the level the mix gives it on average."""
    r = render.render(d, ROOT, CACHE, keep=parts)
    if not parts:
        return r["mix"]
    whole = sum(np.asarray(y) for y in r["stems"].values())
    up = np.sqrt((r["mix"] ** 2).mean() / (whole ** 2).mean())
    return r["mix"], {n: np.asarray(y) * up for n, y in r["stems"].items()}


def card(chapter, title, note, x):
    img = Image.new("RGB", (W, H), picture.PAPER)
    d = ImageDraw.Draw(img)
    d.text((46, 22), chapter.upper(), picture.HOT, picture.font(17))
    d.text((44, 40), title, picture.INK, picture.font(38))
    d.text((46, 92), note, (170, 174, 190), picture.font(18))
    img.paste(picture.draw(x, "", 1240, wave=110, spec=330), (0, 118))
    return np.asarray(img)


def film(items, out):
    """items: (chapter, title, note, sound)."""
    out.parent.mkdir(parents=True, exist_ok=True)
    chapters, sound = [], []
    with tempfile.TemporaryDirectory() as t:
        silent = Path(t) / "silent.mp4"
        p = subprocess.Popen([files.ffmpeg(), "-nostdin", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(silent)], stdin=subprocess.PIPE)
        done = 0
        for chapter, title, note, x in items:
            n = round((LEAD + len(x) / RATE + TAIL) * FPS)
            still = card(chapter, title, note, x)
            chapters.append((done / FPS, title))
            for i in range(n):
                pic = still.copy()
                u = (i / FPS - LEAD) / (len(x) / RATE)
                if 0 <= u <= 1:
                    at = 46 + int(u * (1240 - 56))
                    pic[148:148 + 110 + 6 + 64 + 6 + 330, at:at + 2] = 255
                p.stdin.write(pic.tobytes())
            y = np.zeros((round(n / FPS * RATE), 2))
            a = round(LEAD * RATE)
            y[a:a + len(x)] = x[:len(y) - a]
            sound.append(y * min(1, 0.89 / max(np.abs(y).max(), 1e-6)))
            done += n
            print(f"{chapters[-1][0]:7.2f}  {title}", flush=True)
        p.stdin.close()
        p.wait()
        files.film(silent, np.concatenate(sound), out)
    return chapters


def short(x, seconds):
    n = min(len(x), int(seconds * RATE))
    x = x[:n].copy()
    f = min(n, int(0.35 * RATE))
    if n < seconds * RATE + 1:
        x[-f:] *= np.linspace(1, 0, f)[:, None] ** 2
    return x


def of_library():
    home = ROOT / "src" / "flame_audio" / "data" / "library"
    refs = sorted((json.loads(f.read_text()) | {"at": f.parent} for f in home.glob("*/reference.json")), key=lambda r: (r["category"], r["at"].name))
    for r in refs:
        d = json.loads((r["at"] / "sound.json").read_text())
        yield r["category"], r["title"], r["about"], short(made(d), 6.5)


def slam(seconds=4.4, seed=7, space="arena", **k):
    s = Sound("slam", seconds, space=space, seed=seed)
    hit = s.event("hit", 0.9)
    s.layer("breath/in", "suck", hit - 0.5, 0.46, -8, size=6, why="the air goes first", bus="abilities")
    s.hush(hit - 0.07, 0.07, -36)
    s.explosion(hit, size=8, mood="electric", debris=None, fire=False)
    s.impact(hit, size=7, material=k.get("material", "steel"), debris=False, gain=-1)
    s.shatter(hit + 0.14, "crystal", size=5, gain=-3)
    s.crumble(hit + 0.35, 1.5, size=6, gain=-1)
    s.boulders(hit + 0.9, 1.7, count=6, size=6, gain=3)
    s.sparkle(hit + 1.0, 1.9, turn=-0.5, gain=-11)
    return s


def of_built():
    """One strike, part by part; then the same strike asked to be different; then four takes; then four places."""
    d = slam().d
    mix, parts = made(d, parts=True)
    steps = [("breath", "The air goes first", "0.5 s of air pulled in, then a gap of silence"), ("impact", "Steel lands", "a snap, a body, a floor"), ("explosion", "The blast", "front, body, a second darker blast, sub, echo"),
             ("shatter", "Crystal breaks", "above 3 kHz, where the blast leaves room"), ("crumble", "The floor gives", "rubble, quieter as it goes"), ("boulders", "Slabs come down", "each one lands by itself"), ("sparkle", "Glitter falls", "the last thing you hear")]
    names, so_far = list(parts), np.zeros_like(mix)
    for i, (block, title, note) in enumerate(steps):
        own = [n for n in names if n.split("/")[0] == block]
        one = sum((np.asarray(parts[n]) for n in own), np.zeros_like(mix))
        so_far = so_far + one
        a = 0 if i < 3 else int(0.75 * RATE)
        yield "One strike, part by part", f"{i + 1}. {title}, alone", f"{note}  ({len(own)} layers)", short(one[a:], 2.6)
        if i:
            yield "One strike, part by part", f"{i + 1}. {title}, with everything before it", f"{note}", short(so_far, 1.9 + 0.35 * i)
    yield "One strike, part by part", "All of it", f"{len(names)} layers, every one made for this hit", mix
    yield "Asked to be different", "As it was", "the words below change what it is made of, not only its volume", short(mix, 3.2)
    for word, note in (("heavier", "lower, longer, more floor"), ("sharper", "more edge, less tail"), ("darker", "the top is taken away"), ("angrier", "faster, rougher"), ("farther", "over the hill"), ("metallic", "everything turns to metal")):
        s = slam()
        for b in ("impact", "explosion", "crumble"):
            s.feel(b, **{word: 0.9})
        yield "Asked to be different", word.capitalize(), note, short(made(s.d), 3.2)
    for i, seed in enumerate((7, 21, 58, 93)):
        yield "Never twice the same", f"Take {i + 1}", "the same strike, thrown again: use a few in turn in a game", short(made(slam(seed=seed).d), 2.8)
    for place, note in (("none", "no place at all"), ("cave", "stone all around"), ("cathedral", "a hall of stone"), ("underwater", "under the sea")):
        yield "In another place", place.capitalize() if place != "none" else "Dry", note, short(made(slam(space=place).d), 3.8)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("what", nargs="*", default=["library", "built"])
    ap.add_argument("--out", default=str(ROOT / "videos" / "flame-audio"))
    a = ap.parse_args()
    for w in a.what:
        items, name = {"library": (of_library, "09_Sound_Library_Tour.mp4"), "built": (of_built, "10_How_A_Sound_Is_Built.mp4")}[w]
        film(items(), Path(a.out) / name)


if __name__ == "__main__":
    main()
