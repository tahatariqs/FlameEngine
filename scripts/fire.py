"""Makes the real fire that comes with Flame: src/flame/data/fire. Run it again whenever flame.blaze.VERSION goes up; about ten minutes on four cores.

    python scripts/fire.py             everything
    python scripts/fire.py flame dirt  only these kinds
"""
from __future__ import annotations

import sys

from PIL import PngImagePlugin

from flame import blaze


def main(only: list[str]) -> None:
    blaze.MADE.mkdir(parents=True, exist_ok=True)
    for kind, seeds in blaze.COMES.items():
        for seed in seeds if not only or kind in only else ():
            f, info = blaze.MADE / f"{kind}-{seed}.png", PngImagePlugin.PngInfo()
            info.add_text("blaze", str(blaze.VERSION))
            blaze.sheet(kind, seed).save(f, pnginfo=info)
            print(f.name, f.stat().st_size, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
