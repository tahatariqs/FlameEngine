"""Times Flame Audio on this machine and prints a table for docs/audio.md. Nothing is estimated: a line that was not run is not printed.

    python scripts/audio_bench.py [--rounds 3]"""
import argparse
import json
import os
import platform
import resource
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = {
    "One impact, 1.5 s": ('s.impact(0.1, size=4, material="stone")', 1.5, "impact(0.1, size=4", "impact(0.1, size=5"),
    "A roar over a sea, 5 s": ('s.sea(0, size=2); s.breach(0.8, size=6); s.roar(1.4, 2.2, who="dragon", size=8); s.say(2.0, "woahhh", who="people")', 5, "size=8)", "size=9)"),
    "A blast with everything, 8 s": ('s.wind(0, 8); s.charge(0.4, 2.6, mood="void", size=8); s.explosion(2.6, size=9, mood="void"); s.shatter(2.9, "glass", size=5); s.crumble(3.1, 3, size=8); s.debris(3.6, 3); s.aura(4, 3.5)', 8, "aura(4, 3.5", "aura(4, 3.4"),
}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rounds", type=int, default=3)
    a = ap.parse_args()
    print(f"{platform.machine()}, {os.cpu_count()} cores, Python {platform.python_version()}, middle of {a.rounds} runs\n")
    print("| Sound | Layers | From nothing | Nothing changed | One block changed |\n|---|---|---|---|---|")
    for title, (body, secs, old, new) in CASES.items():
        got = {"cold": [], "same": [], "one": []}
        for _ in range(a.rounds):
            home = Path(tempfile.mkdtemp())
            try:
                (home / "flame.json").write_text(json.dumps({"schema": 1, "name": "bench", "namespace": "bench", "seed": 1}))
                sound = home / "sounds/x/sound.py"
                sound.parent.mkdir(parents=True)
                script = f'from flame_audio import Sound\ns = Sound("x", {secs}, space="outdoor")\n{body}\ns.save()\n'
                sound.write_text(script)
                for k in got:
                    if k == "one":
                        assert old in script
                        sound.write_text(script.replace(old, new))
                    t = time.perf_counter()
                    r = subprocess.run([sys.executable, "-m", "flame", "audio", "make", "x", "--json"], cwd=home, capture_output=True, text=True)
                    got[k].append(time.perf_counter() - t)
                    if r.returncode:
                        sys.exit(r.stdout + r.stderr)
                n = len(json.loads((home / "sounds/x/sound.json").read_text())["layers"])
            finally:
                shutil.rmtree(home)
        print(f"| {title} | {n} | " + " | ".join(f"{statistics.median(v):.1f} s" for v in got.values()) + " |", flush=True)
    print(f"\nMost memory any one process used: {resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024:.0f} MB")


if __name__ == "__main__":
    main()
