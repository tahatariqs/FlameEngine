"""This checkout is for working on Flame: pip install -e ".[dev]". What a buyer installs is built by scripts/wheels.py."""
from hatchling.builders.hooks.plugin.interface import BuildHookInterface


class OnlyEditable(BuildHookInterface):
    def initialize(self, version, build_data):
        if version != "editable":
            raise SystemExit("Install this checkout with: pip install -e .   To build the packages for a buyer: python scripts/wheels.py")
