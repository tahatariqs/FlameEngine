"""Makes the real fire that comes with Flame: src/flame/data/fire. Run it again whenever flame.blaze.VERSION goes up; about ten minutes on four cores.

    python scripts/fire.py             everything
    python scripts/fire.py flame dirt  only these kinds (the large ones: fuel, tnt, or one of them: fuel-4)
"""
from __future__ import annotations

import json
import sys

import numpy as np
from PIL import Image, PngImagePlugin

from flame import blaze


def main(only: list[str]) -> None:
    blaze.MADE.mkdir(parents=True, exist_ok=True)
    for kind, seeds in blaze.COMES.items():
        for seed in seeds if not only or kind in only else ():
            f, info = blaze.MADE / f"{kind}-{seed}.png", PngImagePlugin.PngInfo()
            info.add_text("blaze", str(blaze.VERSION))
            blaze.sheet(kind, seed).save(f, pnginfo=info)
            print(f.name, f.stat().st_size, flush=True)
    for kind, seeds in blaze.BIG.items():
        for seed in seeds:
            if only and kind not in only and f"{kind}-{seed}" not in only:
                continue
            pics, info = blaze.big(kind, seed)
            px = pics[0].shape[0]
            for part in range(4):
                out = np.zeros((3 * px, 3 * px, 4), np.uint8)
                for i, q in enumerate(pics[9 * part:9 * part + 9]):
                    out[i // 3 * px:i // 3 * px + px, i % 3 * px:i % 3 * px + px] = (np.clip(q, 0, 1) * 255 + 0.5).astype(np.uint8)
                Image.fromarray(out, "RGBA").save(blaze.MADE / f"{kind}-{seed}-{part}.png")
            (blaze.MADE / f"{kind}-{seed}.json").write_text(json.dumps(info) + "\n")
            print(kind, seed, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
