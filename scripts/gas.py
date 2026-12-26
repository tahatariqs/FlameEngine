"""Makes the simulated smoke that comes with Flame: src/flame/data/gas. Run it again whenever flame.gas3d.VERSION goes up; ten minutes on four cores.

    python scripts/gas.py            everything
    python scripts/gas.py burst haze only these kinds and sheets
"""
from __future__ import annotations

import json
import sys

from PIL import PngImagePlugin

from flame import gas3d


def main(only: list[str]) -> None:
    gas3d.MADE.mkdir(parents=True, exist_ok=True)
    for kind in gas3d.FLOWS:
        for variant in range(3) if not only or kind in only else ():
            f = gas3d.MADE / f"{kind}-{variant}.json"
            f.write_text(json.dumps({"version": gas3d.VERSION, **gas3d.flow(kind, variant, gas3d.PIECES)}, separators=(",", ":")) + "\n", "utf-8")
            print(f.name, f.stat().st_size, flush=True)
    for name, (thick, torn, size) in gas3d.SHEETS.items():
        if only and name not in only:
            continue
        im, info = gas3d.haze(3, size) if name == "haze" else gas3d.puffs(3, size, thick, torn), PngImagePlugin.PngInfo()
        info.add_text("gas", str(gas3d.VERSION))
        im.save(gas3d.MADE / f"{name}.png", pnginfo=info)
        print(name, (gas3d.MADE / f"{name}.png").stat().st_size, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
