"""What goes into the installer besides the code: finished art that is slow to make. Paintings take a moment and simulated water is
only used by one scene, so both are made on the spot instead of being shipped."""
import json
from pathlib import Path

from hatchling.builders.hooks.plugin.interface import BuildHookInterface

LEAVE_OUT = {"shader-paint", "liquid-sim"}


class Bakes(BuildHookInterface):
    def initialize(self, version, build_data):
        home = Path(self.root) / "examples" / "showcase" / "baked"
        for d in sorted(home.iterdir()):
            if d.is_file() or json.loads((d / "entry.json").read_text(encoding="utf-8"))["stage"] not in LEAVE_OUT:
                build_data["force_include"][str(d)] = f"flame/_bundled/examples/showcase/baked/{d.name}"
