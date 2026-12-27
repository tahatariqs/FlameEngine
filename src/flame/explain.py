"""Frame by frame: a PDF that shows an effect moment by moment and says what happens, how it is made and why it looks the way it does."""
from __future__ import annotations

import math
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H, M = 1240, 1754, 46  # an A4 page at 150 dots per inch, and its margin
PAPER, INK, QUIET, HOT, RULE = "#101218", "#F2F3F7", "#A3A9B8", "#FF9A3C", "#2A2E3A"
MADE = {  # what a layer is, in words a person understands: (one, several)
    "river": ("a stream of living art", "streams of living art"), "wreck": ("a thing that burns out and breaks apart", "things that burn out and break apart"), "strand": ("a living thread", "living threads"), "swarm": ("a swarm of flecks", "swarms of flecks"), "burst": ("a burst of particles", "bursts of particles"),
    "stream": ("a particle stream", "particle streams"), "card": ("a painted picture in the world", "painted pictures in the world"), "shape": ("a mesh with a painted skin", "meshes with painted skins"), "spine": ("a sculpted beast", "sculpted beasts"),
    "light": ("a real light", "real lights"), "debris": ("a throw of real stones", "throws of real stones"), "fracture": ("a body that breaks", "bodies that break"), "bolt": ("a lightning bolt", "lightning bolts"), "ring": ("a ring", "rings"),
    "trail": ("a trail", "trails"), "ribbon": ("a ribbon", "ribbons"), "surface": ("a sheet of moving cloth or water", "sheets of moving cloth or water"), "liquid": ("simulated 3D liquid", "simulated 3D liquids"), "volume": ("volumetric smoke or fog", "clouds of volumetric smoke and fog"), "beam": ("a beam", "beams"),
    "post": ("a change of the whole picture", "changes of the whole picture"), "sprite": ("a picture that faces you", "pictures that face you")}


def _font(size):
    return ImageFont.load_default(size)


def _wrap(d, text, font, width):
    out = []
    for part in str(text).split("\n"):
        line = ""
        for word in part.split():
            if d.textlength(f"{line} {word}".strip(), font=font) <= width:
                line = f"{line} {word}".strip()
            else:
                out.append(line)
                line = word
        out.append(line)
    return out


def _write(d, x, y, text, size, color, width, gap=1.32):
    f = _font(size)
    for line in _wrap(d, text, f, width):
        d.text((x, y), line, font=f, fill=color)
        y += round(size * gap)
    return round(y)


def _tall(d, text, size, width, gap=1.32):
    return len(_wrap(d, text, _font(size), width)) * round(size * gap)


def at_work(data: dict, plan: dict, moving: set, t: float) -> str:
    """What is on screen at a moment, counted and in plain words: "2 simulated moving pictures (fire-body), 3 real lights"."""
    groups: dict = {}
    for l in plan["layers"]:
        if l["kind"] in ("camera", "pose", "path", "sound") or not l["start"] - 1e-6 <= t <= l["finish"]:
            continue
        live = l.get("asset") in moving or l.get("skin") in moving
        what = ("a simulated or painted moving picture", "simulated or painted moving pictures") if live and l["kind"] in ("card", "shape", "sprite") else MADE.get(l["kind"], (l["kind"], l["kind"] + " layers"))
        groups.setdefault(what, []).append(re.sub(r"(-\d+)+$", "", l["id"]))
    rows = sorted(groups.items(), key=lambda q: (q[0][0] in ("a real light", "a change of the whole picture"), -len(q[1])))
    say = lambda k, v: (k[0] if len(v) == 1 else f"{len(v)} {k[1]}") + " (" + ", ".join(list(dict.fromkeys(v))[:4]) + ")"
    return ", ".join(say(k, v) for k, v in rows)


class Book:
    """Pages that fill up from the top."""

    def __init__(self, title: str, foot: str):
        self.title, self.foot, self.pages = title, foot, []

    def page(self):
        im = Image.new("RGB", (W, H), PAPER)
        d = ImageDraw.Draw(im)
        self.pages.append(im)
        d.text((M, H - 40), self.foot, font=_font(18), fill=QUIET)
        d.text((W - M, H - 40), f"{self.title}  {len(self.pages)}", font=_font(18), fill=QUIET, anchor="ra")
        return im, d

    def save(self, to: Path):
        to.parent.mkdir(parents=True, exist_ok=True)
        self.pages[0].save(to, "PDF", save_all=True, append_images=self.pages[1:], resolution=150, quality=80)


def book(about: dict, frames: list[dict], hit: list[tuple], strip: list[tuple], to: Path) -> Path:
    """`about`: title, idea, how [..], why [..]. `frames`: [{t, image, what, how, why, work}]. `hit`: [(t, image)] drawing after drawing through the hit. `strip`: [(t, image)] the whole thing small."""
    b = Book(about["title"], "Flame FX  |  offline render, not Roblox")
    im, d = b.page()
    best = next((f for f in frames if f.get("best")), frames[len(frames) // 2])
    cover = best["image"].resize((W, round(W * best["image"].height / best["image"].width)), Image.LANCZOS)
    im.paste(cover, (0, 0))
    y = cover.height + 26
    y = _write(d, M, y, about["title"], 58, INK, W - 2 * M) + 4
    if about.get("ask"):
        y = _write(d, M, y, f'Asked for: "{about["ask"]}"', 24, HOT, W - 2 * M) + 8
    if about.get("idea"):
        y = _write(d, M, y, about["idea"], 27, INK, W - 2 * M) + 16
    for head, rows in (("How it works", about.get("how", [])), ("Why it looks good", about.get("why", []))):
        if not rows:
            continue
        tall = 46 + sum(_tall(d, r, 23, W - 2 * M - 26) + 6 for r in rows)
        if y + min(tall, 220) > H - 70:
            im, d = b.page()
            y = M
        y = _write(d, M, y, head, 32, HOT, W - 2 * M) + 2
        for r in rows:
            if y + _tall(d, r, 23, W - 2 * M - 26) > H - 60:
                im, d = b.page()
                y = M
            d.ellipse([M + 2, y + 10, M + 10, y + 18], fill=HOT)
            y = _write(d, M + 26, y, r, 23, INK, W - 2 * M - 26) + 6
        y += 12
    if strip:
        cols, w = 4, (W - 2 * M - 3 * 10) // 4
        h = round(w * strip[0][1].height / strip[0][1].width)
        rows = math.ceil(len(strip) / cols)
        if y + 50 + rows * (h + 30) > H - 60:
            im, d = b.page()
            y = M
        y = _write(d, M, y, "The whole thing", 32, HOT, W - 2 * M) + 6
        for i, (t, q) in enumerate(strip):
            x, yy = M + (i % cols) * (w + 10), y + (i // cols) * (h + 30)
            im.paste(q.resize((w, h), Image.LANCZOS), (x, yy))
            d.text((x, yy + h + 4), f"{t:.2f} s", font=_font(18), fill=QUIET)
    y = H
    for n, f in enumerate(frames):
        w = W - 2 * M
        h = round(w * f["image"].height / f["image"].width)
        words = [(k, f[a]) for k, a in (("What happens", "what"), ("How it is made", "how"), ("Why it looks good", "why"), ("On screen now", "work")) if f.get(a)]
        tall = h + 54 + sum(_tall(d, v, 22, w - 210) + 8 for _, v in words)
        if y + tall > H - 56 and y > M + 1:
            im, d = b.page()
            y = M
        im.paste(f["image"].resize((w, h), Image.LANCZOS), (M, y))
        y += h + 10
        d.text((M, y), f"{f['t']:.2f} s", font=_font(30), fill=HOT)
        if f.get("name"):
            d.text((M + 130, y), f["name"], font=_font(30), fill=INK)
        y += 42
        for k, v in words:
            d.text((M, y), k, font=_font(20), fill=QUIET)
            y = _write(d, M + 210, y, v, 22, INK if k != "On screen now" else QUIET, w - 210) + 8
        y += 20
    if hit:
        im, d = b.page()
        y = _write(d, M, M, "Drawing after drawing through the hit", 36, HOT, W - 2 * M) + 2
        y = _write(d, M, y, "Read it from left to right. This is where the force comes from: how long the still pictures last, how suddenly the shape is there, and how slowly it leaves.", 22, INK, W - 2 * M) + 12
        cols, w = 3, (W - 2 * M - 2 * 12) // 3
        h = round(w * hit[0][1].height / hit[0][1].width)
        for i, (t, q) in enumerate(hit):
            if i and i % cols == 0:
                y += h + 32
                if y + h + 30 > H - 50:
                    im, d = b.page()
                    y = M
            x = M + (i % cols) * (w + 12)
            im.paste(q.resize((w, h), Image.LANCZOS), (x, y))
            d.text((x, y + h + 4), f"{t:.3f} s", font=_font(18), fill=QUIET)
    b.save(to)
    return to


def grab(movie: Path, times: list[float], size=(960, 540)) -> list[Image.Image]:
    """Single pictures out of a film."""
    import io
    import subprocess

    from . import tools
    out = []
    for t in times:
        raw = subprocess.run([str(tools.need("ffmpeg")), "-v", "error", "-ss", f"{max(0.0, t):.4f}", "-i", str(movie), "-frames:v", "1", "-s", f"{size[0]}x{size[1]}", "-f", "image2pipe", "-c:v", "bmp", "-"], capture_output=True, check=True).stdout
        if not raw:
            break
        out.append(Image.open(io.BytesIO(raw)).convert("RGB"))
    return out


__all__ = ["book", "at_work", "grab"]
