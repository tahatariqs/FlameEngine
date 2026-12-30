# Effects in a fight

Flame Motion writes down everything that happens in a fight (blows, cuts, blades that meet, steps, falls, walls), and Flame FX answers it when you film with `flame motion make <id> --fx`. The plain answer is steel, dust and air. Three things turn it into an anime fight.

## 1. Give every fighter an element

```python
red = f.fighter("hiro", stance="sword", weapon="katana", element="fire")
web = f.fighter("mira", stance="loose", element="blood")
```

From then on every swing of that blade is a stream of fire, every hit of hers a burst of blood ropes, every blast the element's own. Elements: fire, water, blood, lightning, ice, shadow, wind, light, poison, blossom (`flame kit elements`). Two fighters, two elements that look different in shape **and** colour, so that anyone can tell in one frame who struck.

## 2. Mark the big moves

One line in a shot, at a time in seconds. It takes the element of `who`. It happens where that person is, or at `where=(right, up, forward)`.

| Mark | What it becomes |
|---|---|
| `s.mark("charge", 0.1, who="hiro", seconds=1.4)` | the element winds up round the body and lights it |
| `s.mark("slash", 0.6, who="hiro", where=(0, 3.4, 2), angle=20)` | one great inked cut |
| `s.mark("storm", 0.6, who="hiro", where=(0, 3.4, 2), seconds=0.8, count=8)` | cut after cut, faster and faster |
| `s.mark("tear", 0.9, who="hiro", where=(0, 4, 2), angle=78)` | the whole picture is cut in two |
| `s.mark("ink", 0.9, where=(0, 3, 2))` | a drawn black and white impact frame |
| `s.mark("finish", 1.3, who="hiro", where=(0, 3.4, 3), power=1.2)` | everything: impact frame, crossed cuts, the element's great burst, a crater, what goes on burning |
| `s.mark("burnt", 0, who="hiro", where=(0, 0, 3), size=20, age=2)` | the ground where it struck: broken, scorched, still glowing (frost for ice, a pool for blood). After a `finish` or a `blast` the next shots get it by themselves; mark it yourself after a big cut of your own |
| `s.mark("rift", 0.2, who="mira", where=(0, 26, 60), size=44, seconds=2)` | the sky tears open and an eye looks out |
| `s.mark("roots", 0.4, who="mira", where=(0, 0, 5), seconds=2)` | roots burst out of the ground round somebody |
| `s.mark("cloud", 0.5, who="mira", where=(0, 4, 5))` | blood, ink or poison that blooms |
| `s.mark("ring", 0.5, who="hiro")`, `s.mark("blast", 0.5, where=...)` | a shock ring, an explosion |

`power=` 0.5 to 2 and `size=` in studs make it bigger. Threads and webs between places: `s.line` of Flame Motion.

## 3. Something nobody else has

`f.styles` puts blocks of Flame FX on a kind of moment, or on a mark with a name of your own:

```python
def spider(scene, m, colors):           # scene = flame.kit.Scene; m has t, at, way, power, floor
    x, y, z = m["at"]
    posts = [(x - 14, 0, z), (x - 8, 17, z - 5), (x + 9, 18, z - 4), (x + 15, 0, z)]
    scene.web(m["t"], 1.6, [(p, (x, y, z)) for p in posts], width=1.1)
    scene.light(m["t"], 1.6, (x, y, z), 6, 40, "#FF2038")
f.styles = {"spider": spider, "clash": None}      # None leaves a kind out
s.mark("spider", 0.4, where=(0, 4, 5))
```

Inside that function the scene is Flame FX's own: X right, Y up, **−Z forward**, and `m["at"]` is already in it. Any block works: `flame kit`.

What is worth it most, because nothing flat comes near it: real liquid (`scene.element("water").pour(m["t"], (x, 0, z), "burst", 20)`, or `scene.liquid(...)`), volumetric smoke (`scene.smoke(m["t"], 1.6, (x, 0, z), "ring", 24)` for a landing or a slam) and light one can see in the air (`scene.god_rays`, `scene.fog(lamps=...)`).

A shadow fighter's big move is `scene.dark_matter(m["t"], 2, (x, 0, z), "hand", 16)`, a gate in the floor `scene.void(...)`: bodies, not pictures on the ground. The style of `flame game` counts here too.

## How to dose it

- **A fight is a curve.** Plain steel and dust in the first third. Elements on the blades in the second. `charge`, `storm`, `tear`, `finish` only in the last. If the first blow explodes, the last one means nothing.
- One `finish` in a fight, at most two `ink` frames, one `rift`.
- **Never cover the faces and the contact.** Put big shapes behind the people (more forward than they are, seen from the camera) or above them. After a `finish` cut to a wide shot: it is 20 studs across, and a camera inside it sees only orange.
- Night, dusk or moon stages make elements shine. Light them: the blows bring light with them, but the place needs a rim light, so that people can be seen between the blows.
- Look at every contact, large. `flame motion look <id> --shot 3` draws the bodies; the film shows the effects.
- Then let fresh critics watch the film, as `flame critic` does for a single move: give them only the film and the person's sentence, and ask what looks cheap, second by second. Fix everything at once, film again, ask another one: 3 or 4 rounds, until one gives 90 out of 100 or the score stands still (`flame motion critic <id>` does this for a fight).
