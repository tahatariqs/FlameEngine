# Building a sound from layers

Blocks are made of these; use them when no block fits. `flame audio blocks sources` lists the sources with limits, `processors` the treatments.

## A strong sound has parts with jobs

| Part | When | Where in pitch | Source |
|---|---|---|---|
| snap | first 5 ms | 2 to 8 kHz | `crack`, `strike` hard |
| body | 0 to 0.3 s | 150 to 900 Hz | `boom`, `punch`, `strike` |
| weight | 0 to 0.8 s | 35 to 90 Hz | `sub` |
| character | what makes it *this* thing | anywhere free | `strike` with the material, `release` with the mood, `roar`, `splash` |
| pieces | from 0.1 s | above 1 kHz | `rubble`, `shatter`, `sparkle` |
| tail | up to several seconds | falling | `rumble`, `warp`, the space |

Leave out the parts the thing does not have: a magic burst has no debris, a menu tick has no weight. Two parts in the same place cancel out; give each its own octave or its own moment.

```python
s.layer("hit/ring", "strike", "hit", 1.5, gain=-8, material="metal", size=3, hard=0.9, why="the plate rings")
s.layer("hit/swell", "suck", "hit-0.6", 0.6, gain=-10, size=5, why="air pulled in before it")
s.layer("fall/tone", "osc", 1.0, 1.4, gain=[[0, -24], [1.3, -8]], pitch=[[0, 900], [1.4, 180, "exp"]], shape="saw",
        chain=[{"fx": "lowpass", "hz": [[0, 5000], [1.4, 500]]}, {"fx": "chorus"}])
```

Any number may be a curve, `[[seconds, value], ...]`, counted from the start of the layer. On a whole block, `gain` and `pan` count from its `at`, the hit, so what comes before it has negative seconds: `pan=[[-0.2, -0.5], [0.4, 0.5]]`. In a curve a third item (`"exp"`, `"smooth"`, `"hold"`) shapes the way there.

**One key.** Everything Flame tunes by itself (glows, chimes, bells, menu sounds) is in D major without its fourth and seventh. Take your own `pitch` and `notes` from D E F# A B (587, 659, 740, 880, 988 Hz; halve or double at will) and nothing will clash. Clash on purpose for horror.

**One layer, many takes.** A layer's dice depend on its name and the sound's `seed`; `s.take(name, n)` throws them again.

**Faster is not shorter.** `{"fx": "speed"}` raises pitch and pace; the layer still lasts its `seconds`.

## Things that go wrong

| You get | Because | Do |
|---|---|---|
| rain or frying instead of rubble | many tiny even clicks | fewer and bigger: `rubble` with `lumps=1` and a low `rate` that thins out |
| bubbles or drops instead of falling rocks | each stone has one clean short tone, or a soft low blip (`sub`) under it | `crumble`, `boulders`, `drop`: rough knocks. No tuned `strike` and no `sub` under small stones |
| turning many parts up changes nothing | the whole sound is brought to one loudness, so only the balance moved | turn the rest *down*; or `loudness=-11` and `phones=1` in `Sound(...)` for one that must hit through a phone |
| a punch that is a bang with a rumble | long lows and extra booms laid on top | leave `punch` nearly alone: thick for a tenth of a second, then gone. More `power`, not more layers |
| an energy blast that is only hiss | noise on noise, or a crowd of voices (fog) | the falling voice and the beam of `energy_blast` (its `cry`) lead; no extra `whoosh` or `boom` over them |
| a sword that is a stick or a gust | air only, or parts that peak at different moments | `slash` nearly alone: its `swing` carries low, middle and edge on one curve, its `ring` is the steel. `s.level("slash/ring", 3)` for more steel; never one or two clean notes |
| a music box instead of magic | tuned bells ringing on | `ring` under 0.3, `crystal` under 0.5, noise mixed in |
| a car instead of a monster or a force | a low tone held steady | let pitch, mouth and strength heave together every half second, or shorten it |
| machine gun | a regular rate | let `rate` be a curve, or place each by hand |
| a car horn, a telephone, an organ | clean tones that hold still | `ring` down, more `rough` or `hard`, or a material that clacks: stone, wood |
| water in a collapse | `shatter` and falling pieces both long, on top of each other | `end=hit + 0.6` on the shatter, the fall starts after 0.4 s |
| gunfire | a loud sharp snap in front of a boom | the block's `snap` 6 dB down: `s.level("impact/snap", -6)` |
| gunfire | bare knocks in the open, all alike | `thud` and `boulders`, which drag and settle; fewer, uneven |
| hiss | noise as the body of everything | give it a pitch: a band that moves |
| nothing on a phone | all of it under 200 Hz | body and character at 300 Hz to 2 kHz; `phones=1` in `Sound(...)` (0 to 1.5, normally 0.5) adds overtones a phone can play |
| cheap, dry | no place | `space=`, and `send=` for one layer |
| same every time | one take | `flame audio render <id> --takes 4` |

## The mix does by itself

Groups (`bus`) set who leads: impacts, creatures and voices first, then abilities, weapons and vehicles, then water and destruction, footsteps, ambience and music last. When a leader sounds, the others step back, and make room exactly where its voice sits. `duck=0` in `Sound(...)` switches that off, `duck=18` makes it stronger. `s.level(name, db)` moves a whole block. `s.keep_up("sea", "glints")` lets a block stay where it is while a giant roars; for more, give it a moment of its own before or after. Other master settings: `loudness`, `width`, `tilt` (-1 dark to 1 bright), `glue`, `phones`.
