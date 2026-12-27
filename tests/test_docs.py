"""The commands and links in the documents are real."""
import json
import os
import re
import shlex
from contextlib import chdir

import pytest
from conftest import ROOT

from flame import cli, modules

modules.load()  # the commands arrive with their modules; without this a page checked on its own knows only the base

DOCS = [ROOT / "README.md", ROOT / "CLAUDE.md", *sorted((ROOT / "docs").glob("*.md")), ROOT / ".claude/skills/flame/SKILL.md", ROOT / ".agents/skills/flame/SKILL.md", *sorted((ROOT / ".claude/skills/flame-motion").rglob("*.md")), ROOT / ".agents/skills/flame-motion/SKILL.md"]


def test_readme_quick_start_runs(tmp_path, capsys):
    game = tmp_path / "my-game"
    game.mkdir()
    (game / "default.project.json").write_text(json.dumps({"name": "g", "tree": {"$className": "DataModel"}}))
    part = (ROOT / "README.md").read_text().split("## Quick start")[1].split("## Examples")[0]
    ran = 0
    with chdir(tmp_path):
        for block in re.findall(r"```bash\n(.*?)```", part, re.S):
            for cmd in block.strip().replace("&&", "\n").splitlines():
                a = shlex.split(cmd)
                if a[0] == "mkdir":
                    os.mkdir(a[1])
                elif a[0] == "cd":
                    os.chdir(a[1])
                elif a[0] == "flame" and a[1] != "doctor":
                    assert cli.main(a[1:]) == 0, (cmd, capsys.readouterr())
                    ran += 1
    assert ran >= 8 and (game / "flame/Flame/init.luau").exists() and (tmp_path / "my-effects/build/previews/hit/high-player.png").exists()


@pytest.mark.parametrize("doc", DOCS, ids=lambda p: p.name if p.name != "SKILL.md" else p.parts[-4])
def test_links_and_commands_exist(doc):
    text = doc.read_text()
    if doc.name != "BRIEF.md":
        for link in re.findall(r"\]\(([^)#\s]+)\)", text):
            assert link.startswith("http") or (doc.parent / link).exists(), link
        for verb in re.findall(r"`flame ([a-z]+)", text):
            assert verb in {k.split()[0] for k in cli.COMMANDS}, verb
        for path in re.findall(r"`((?:docs|examples|runtime|studio|workers|src|tests)/[\w./-]+)`", text):
            assert (ROOT / path).exists() or "/build/" in path, path
