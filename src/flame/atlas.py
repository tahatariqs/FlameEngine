"""Flipbook packing: row-major, top-left first, fixed cell bounds, inner padding, honest metadata."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

from .core import FlameError

LAYOUTS = {2: "Grid2x2", 4: "Grid4x4", 8: "Grid8x8"}  # what a ParticleEmitter knows
CARD = 3  # 3 x 3 only for a card, which moves the picture itself


def calibration_frames(count: int, size: int) -> list[Image.Image]:
    """Numbered, coloured frames with an up arrow and a corner mark. Any flip, swap or shift is obvious."""
    out = []
    for i in range(count):
        hue = np.array([math.sin(6.283 * (i / count + k / 3)) for k in range(3)]) * 0.4 + 0.55
        im = Image.new("RGBA", (size, size), tuple(int(c * 255) for c in hue) + (0,))
        d = ImageDraw.Draw(im)
        c = tuple(int(x * 255) for x in hue) + (255,)
        d.rectangle([2, 2, size - 3, size - 3], outline=c, width=2)
        d.rectangle([4, 4, 4 + size // 8, 4 + size // 8], fill=(255, 60, 60, 255))
        d.polygon([(size // 2, size // 10), (size // 2 - size // 12, size // 4), (size // 2 + size // 12, size // 4)], fill=c)
        d.text((size // 2, size * 0.62), str(i + 1), fill=(255, 255, 255, 255), anchor="mm", font_size=size * 0.45)
        out.append(im)
    return out


def synthetic_puff(count: int, size: int, seed: int) -> list[Image.Image]:
    """A drawn stand-in for a solver bake. Exercises the same packer and is always labelled synthetic."""
    from .rng import stream
    from .textures import fbm, grid, reduce, smoothstep
    n = size * 2
    x, y = grid(n)
    out = []
    for i in range(count):
        q = i / max(1, count - 1)
        rng = stream(seed, "synthetic-puff")
        rise, rad = -0.55 + 0.75 * q, 0.22 + 0.33 * q
        u, v = ((x + 1) / 2) % 1, ((y + 1) / 2 - 0.35 * q) % 1
        noise = fbm(u, v, (4, 4), rng, 5) * (0.35 + 0.75 * q)
        body = np.exp(-(((x) ** 2 + ((y - rise) * 0.9) ** 2) / rad**2))
        stem = np.exp(-((x / (0.16 + 0.1 * q)) ** 2)) * smoothstep(-0.85, -0.6, y) * smoothstep(rise + 0.1, rise - 0.3, y) * (1 - q)
        a = smoothstep(0.12, 0.8, np.maximum(body, stem) + noise * 0.55) * (1 - q**2.2) * smoothstep(1, 0.8, np.maximum(abs(x), abs(y)))
        a = a * min(1, 0.45 + q * 6)
        rgb, a = reduce(np.repeat(np.clip(0.75 + 0.25 * y + 0.2 * noise, 0, 1)[..., None], 3, -1), a, 2)
        out.append(Image.fromarray((np.dstack([rgb, a]).clip(0, 1) * 255 + 0.5).astype(np.uint8), "RGBA"))
    return out


def _resize_premultiplied(im: Image.Image, size: int) -> Image.Image:
    a = np.asarray(im.convert("RGBA")).astype(np.float32) / 255
    lin = a[..., :3] ** 2.2 * a[..., 3:]
    ch = [Image.fromarray(c).resize((size, size), Image.LANCZOS if size < im.width else Image.BICUBIC)
          for c in (lin[..., 0], lin[..., 1], lin[..., 2], a[..., 3])]
    pm, al = np.dstack([np.asarray(c) for c in ch[:3]]), np.clip(np.asarray(ch[3]), 0, 1)
    rgb = np.where(al[..., None] > 1e-3, pm / np.maximum(al, 1e-3)[..., None], 1.0)
    return Image.fromarray((np.dstack([np.clip(rgb, 0, 1) ** (1 / 2.2), al]) * 255 + 0.5).astype(np.uint8), "RGBA")


def check_frames(frames: list[Image.Image], one_shot: bool = True) -> dict:
    """Find missing, frozen, clipped or jumping frames before they are packed."""
    if len({f.size for f in frames}) != 1:
        raise FlameError("Frames have different sizes, so the animation would wobble.", "frame-size")
    al = [np.asarray(f.convert("RGBA"))[..., 3].astype(float) / 255 for f in frames]
    cov = [float(a.mean()) for a in al]
    if max(cov) < 1e-4:
        raise FlameError("Every frame is transparent.", "empty-frames", fix="Check the renderer's film alpha and camera framing.")
    warnings = []
    empty = [i + 1 for i, c in enumerate(cov) if c < 1e-5]
    inner_empty = [i for i in empty if i < len(frames)]
    if inner_empty:
        warnings.append(f"Frames {inner_empty} are empty.")
    diffs = [float(np.abs(a - b).mean()) for a, b in zip(al, al[1:])]
    frozen = [i + 2 for i, d in enumerate(diffs) if d < 1e-6]
    if frozen:
        warnings.append(f"Frames {frozen} repeat the frame before them.")
    edge = [i + 1 for i, a in enumerate(al) if max(a[0].max(), a[-1].max(), a[:, 0].max(), a[:, -1].max()) > 0.06]
    if edge:
        warnings.append(f"Frames {edge} touch the render border; the motion may be clipped.")
    jumps = [i + 2 for i, (a, b) in enumerate(zip(cov, cov[1:])) if abs(a - b) > 0.5 * max(cov) and i > 0]
    if jumps:
        warnings.append(f"Coverage jumps sharply at frames {jumps}.")
    return {"coverage": [round(c, 4) for c in cov], "adjacentChange": [round(d, 5) for d in diffs], "warnings": warnings}


def bleed(im: Image.Image) -> Image.Image:
    """Let the colours at the edge of a picture run on under its transparent part. Nothing changes to look at, but a game that shrinks
    or softens the picture then mixes in the right colour instead of a white or black fringe."""
    x = np.asarray(im.convert("RGBA"), np.float32)

    def fill(c, a):  # colour times cover, and cover; holes take the colour of the next coarser picture
        if min(a.shape[:2]) < 2 or a.shape[0] % 2 or a.shape[1] % 2:
            return c / np.maximum(a, 1e-6) if a.max() > 0 else np.full_like(c, 255.0)
        half = lambda q: q.reshape(q.shape[0] // 2, 2, q.shape[1] // 2, 2, -1).mean((1, 3))
        under = fill(half(c), half(a)).repeat(2, 0).repeat(2, 1)
        w = np.clip(a / 0.015, 0, 1)
        return c / np.maximum(a, 1e-6) * w + under * (1 - w)
    a = x[..., 3:] / 255
    rgb = fill(x[..., :3] * a, a)
    return Image.fromarray(np.concatenate([np.clip(rgb + 0.5, 0, 255), x[..., 3:]], -1).astype(np.uint8), "RGBA")


def pack(frames: list[Image.Image], atlas_px: int, grid_n: int, inset: int) -> Image.Image:
    if grid_n not in LAYOUTS and grid_n != CARD:
        raise FlameError(f"A {grid_n}x{grid_n} grid has no standard Roblox layout.", "atlas-grid", fix="Use 2, 4 or 8.")
    if len(frames) != grid_n * grid_n:
        raise FlameError(f"{len(frames)} frames cannot fill {grid_n * grid_n} cells.", "atlas-count")
    if atlas_px % grid_n and grid_n != CARD:
        raise FlameError("The atlas size must divide evenly by the grid.", "atlas-size")
    cell = atlas_px // grid_n
    use = cell - 2 * inset
    if inset < 1 or use < 8:
        raise FlameError("Cells need at least 1 px of padding and 8 px of picture.", "atlas-inset")
    sheet = Image.new("RGBA", (atlas_px, atlas_px), (255, 255, 255, 0))
    for i, f in enumerate(frames):
        r, c = divmod(i, grid_n)
        sheet.paste(_resize_premultiplied(f, use), (c * cell + inset, r * cell + inset))
    return bleed(sheet)


def unpack(sheet: Image.Image, grid_n: int) -> list[Image.Image]:
    c = sheet.width // grid_n
    return [sheet.crop((x * c, y * c, x * c + c, y * c + c)) for y in range(grid_n) for x in range(grid_n)]


def manifest(atlas_px: int, grid_n: int, inset: int, lifetime: float, source_times: list[float], evidence: str) -> dict:
    cell, count = atlas_px // grid_n, grid_n * grid_n
    return {"atlas": [atlas_px, atlas_px], "rows": grid_n, "columns": grid_n, "cell": [cell, cell], "insetPx": inset,
            "contentRect": [inset, inset, cell - 2 * inset, cell - 2 * inset], "order": "row-major, top-left first",
            "pivot": [0.5, 0.5], "layout": LAYOUTS.get(grid_n, "Card3x3"), "mode": "OneShot", "startRandom": False, "frames": count,
            "lifetimeSeconds": lifetime, "effectiveFps": round(count / lifetime, 4),
            "sourceTimes": [round(t, 5) for t in source_times], "decodedBytesEstimate": atlas_px * atlas_px * 4, "evidence": evidence}


def frame_at(age: float, lifetime: float, count: int) -> int:
    """One-shot playback: frames spread evenly over the particle's life."""
    return min(count - 1, max(0, int(age / lifetime * count + 1e-9)))


GRADES = {
    "fire": [(0, (0.08, 0.005, 0.03)), (0.26, (0.50, 0.03, 0.03)), (0.5, (0.98, 0.26, 0.04)), (0.74, (1.0, 0.70, 0.22)), (1, (1.0, 0.98, 0.86))],
    "violet": [(0, (0.03, 0.01, 0.16)), (0.34, (0.13, 0.08, 0.62)), (0.62, (0.36, 0.20, 0.98)), (0.84, (0.68, 0.48, 1.0)), (1, (0.98, 0.90, 1.0))],
    "gold": [(0, (0.16, 0.06, 0.01)), (0.32, (0.62, 0.26, 0.03)), (0.6, (1.0, 0.66, 0.12)), (0.82, (1.0, 0.88, 0.46)), (1, (1.0, 1.0, 0.92))],
    "dust": [(0, (0.10, 0.10, 0.13)), (0.5, (0.36, 0.35, 0.38)), (1, (0.78, 0.76, 0.74))],
}


def grade(frames: list, style: str) -> list:
    """Turn simulated smoke into a burning mass: thick, freshly lit parts are hottest, thin and old parts cool first.
    The shapes and their motion stay exactly as simulated."""
    from .textures import ramp
    out = []
    for i, f in enumerate(frames):
        px = np.asarray(f.convert("RGBA")).astype(float) / 255
        a, age = px[..., 3], i / max(1, len(frames) - 1)
        lum = px[..., :3] @ (0.3, 0.55, 0.15)
        body = a > 0.05
        lo, hi = (np.percentile(lum[body], 4), np.percentile(lum[body], 97)) if body.any() else (0, 1)
        k = np.clip((lum - lo) / max(1e-3, hi - lo), 0, 1)
        heat = k if style == "dust" else np.clip(a**1.3 * (0.20 + 0.95 * k) * (1.20 - 0.62 * age), 0, 1)
        rgb = ramp(heat, GRADES[style])
        out.append(Image.fromarray((np.dstack([rgb, a]).clip(0, 1) * 255 + 0.5).astype(np.uint8), "RGBA"))
    return out
