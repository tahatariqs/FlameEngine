# Flame Engine

VFX, animation and sound for Roblox games, made by coding agents. Owner: a solo developer (Motive Studios / Magnitude Games) who usually reads on a phone. Sold as downloads: **Flame Engine** is the base and comes with every module bought; **Flame FX**, **Flame Motion** and **Flame Audio** are modules sold separately; 2D comes later. Each module must work without the others.

**Before any larger piece of work, read [docs/handover.md](docs/handover.md).** It holds the state, the owner's taste, what is unproven, the traps and what comes next.

## The one goal

A fresh Claude with only the installed product and one sloppy sentence ("make some cool sounds") must get a great result in one go. So every technique goes into the engine and its guide, never only into one scene or one chat.

## Set up and test

```bash
pip install -e ".[dev]" ruff && flame setup && flame doctor
```

```bash
pytest tests -n 4 --dist loadfile
```

The full run takes 10 to 20 minutes on 4 cores, `tests/test_audio.py` alone a few. Run it in the background and look at the parts you touched first. A missing tool skips its tests and says so: report skips, don't count them as passed. Also `ruff check --select F,E9 src tests scripts` and `stylua --check runtime studio tests/luau`.

| Where | What |
|---|---|
| `src/flame` | The base and Flame FX (`cli.py`, `cli_timeline.py` base, `cli_fx.py` FX, `kit.py` the blocks). Which file ships with which is in `scripts/wheels.py` |
| `src/flame_motion` | Flame Motion; map in [docs/motion.md](docs/motion.md#how-it-is-built) |
| `src/flame_audio` | Flame Audio; map in [docs/audio.md](docs/audio.md#how-it-is-built) |
| `runtime/roblox` | The Luau that ships |
| `.claude/skills/flame`, `flame-motion`, `flame-audio` | The guides buyers' agents get. Part of the product: a feature is not done until it is in there |
| `examples/showcase` | The finished moves, their sounds, and the body moves of Flame Motion (`moves`) |
| `videos` | Every film; new ones go here |

## Rules

- **Never claim more than was checked.** Keep offline, simulated Roblox, Studio and device apart ([docs/evidence.md](docs/evidence.md)). Nothing has run in Roblox Studio yet. An agent cannot hear: never say you listened. Never invent scores, critics, tests or timings.
- **Ask the owner first** before uploads, publishing, Robux or any cost, changing a live game, security settings, machine-wide installs, or throwing away somebody's changes.
- **Everything Flame ships is made by Flame.** No outside art, no game's assets, no other product's code or branding, no other people's characters. The owner's reference clips are for studying: never in the repository, a film or a product. **One exception, the owner's word of 26 Dec 2026:** Flame Audio may mix in free-licence recordings (CC0), found online, but only ones that are good and match its own sound; every one is listed with its maker in `src/flame_audio/data/shelf/SOURCES.md`.
- No paid services, hidden model calls, telemetry or accounts in the product. No invented asset IDs.
- Leave `docs/BRIEF.md` and `docs/briefs/` as they are; they are the owner's words. Where the owner's own words and a brief differ, the owner's words win.
- Don't edit `src/flame/forms.py`, existing `examples/showcase/art/*.glsl` or `workers/blender/*` without need: their contents are part of the key of finished bakes, and re-baking is slow and can change approved looks.
- **Spare the owner's usage.** 3 or 4 rounds of building, 6 if the score still climbs, never more than 10; many cheap looks inside a round; a separate critic after each; done at 90. Two rounds, or two blind tests, that do not move the score: stop and explain. Never everything again for one small flaw.
- If a new version is worse, bring the better one back.
- Films are big: the repository is past 1 GB. Commit a film only when it is final, not every attempt.
- Private things (e-mail, tokens, account names) stay out of files, logs and requests.

## Writing to the owner

Short, plain, first what is done, then what is not. Send films and pictures as files they can open on a phone.
