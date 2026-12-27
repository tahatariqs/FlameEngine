# What Flame Motion learned about animation

Read before the two fights were rebuilt; what was measured in the fights themselves is in [motion-study.md](motion-study.md). Every line names where it comes from and what the engine does with it. Pages that would not open are named at the end.

## Timing and spacing

| Learned | Where | In the engine |
|---|---|---|
| Drawings can be shown for one, two, three or four pictures. Few drawings far apart feel sudden, many close together feel real | [Full Frontal on timing and spacing](https://fullfrontal.moe/) | `on=12` for a whole fight, `on=24` for one shot, `on=0` for every picture the screen shows |
| Demon Slayer moves bodies on twos and turns and slow motion on ones; a long wind-up, a strike of a single picture, a long rest; the camera shakes at 24 on top of bodies at 12, pushed the way the blow goes | [Visual grammar of Demon Slayer](https://jbsiraudin.github.io/blog/demon-slayer-visual-grammar) | contacts land exactly on a drawing; the camera is separate from the drawings |
| One or two drawings of anticipation, one smear, and the next drawing is already after the blow. The blow itself is held one picture longer | [Lesson on anticipation and impacts](https://sites.google.com/view/art379/lessons/anticipation-impacts) | the rush of a blow is one drawing long |
| Spider-Verse has no motion blur: it goes back and forth between ones and twos by what a shot needs, and stretches, repeats or breaks up a limb instead | [AWN on Spider-Verse](https://www.awn.com/animationworld/creating-stylized-universe-sonys-spider-man-spider-verse) | shots choose their own `on`; limbs are drawn longer than they are at the contact |
| Guilty Gear has no pictures between its poses, no simulation, and scales bones for a strong view | [Motomura's talk](https://www.ggxrd.com/Motomura_Junya_GuiltyGearXrd.pdf) | poses are made for the camera of the shot; what moves after the body can be stepped with it |
| Changing the number of drawings inside one move is what gives it rhythm: ones for speed, bursts and flow, threes for weight and for a pose that must be felt; an even rate all the way feels flat, however good the drawings are | [Animétudes on framerate modulation](https://animetudes.com/), [Wave Motion Cannon, an introduction to it](https://wavemotioncannon.com/) | `s.rate(from, until, 24)` for the run-up and the turn, 12 for the rest, hit stops on the blow |
| A blow in few drawings: wind-up, one smear, the hit held longer than anything else, a follow-through past the target, recovery that overshoots. In a kick the arms go down as the leg goes up, and the foot one stands on turns out | [SLYNYRD, punches and kicks](https://www.slynyrd.com/) | `trade` and the kicks: the hit is the longest hold, what misses goes on past |
| Spacing that grows or shrinks step by step reads as force; even spacing reads as a machine | [Animated Spirit on spacing](https://animatedspirit.com/spacing) | how a pose is reached: flow, stop, hit, snap, soft |

## The body

| Learned | Where | In the engine |
|---|---|---|
| In a punch the hips are fastest first, then the shoulder, then the elbow, then the fist. A hook is faster than a straight, an uppercut lies between | [Kinematics of punches](https://pubmed.ncbi.nlm.nih.gov/29192550/), [weight in the cross](https://www.frontiersin.org/articles/10.3389/fspor.2020.598861/full) | power travels: `LEAD` in `body.py` |
| Movement that starts in the middle and goes outwards is "succession"; the hands arrive after the arm | [Lessons from the arts](https://www.cs.ucdavis.edu/~neff/papers/LessonsFromTheArts.pdf) | `LATE` for elbow and wrist |
| A pause keeps its intent; a stop has lost it. Strain and release take turns | the same | a held pose drifts on; `tremble` for strength against strength |
| A body that reaches moves the pelvis over the feet, turns the chest, then bends the arm; the feet stay | [Stance and reach synthesis](https://www.cs.ucdavis.edu/~neff/papers/stancePrePrint.pdf) | `reach` in `fight.py`: limb, then chest and hips with the feet left standing, then a limb drawn longer |
| Chains solved one joint at a time fail when several targets pull at once | [Comparison of inverse kinematics](https://arxiv.org/abs/2507.00792) | everybody's contacts are solved in turns, three times round |
| Moving a character so that a prepared move ends at the right place ends the correction at the contact, and keeps moving and turning apart | Unreal's motion warping guide | `close`: be this far from somebody at this moment |
| Hair, cloth and tails: springs with a half-life, damping under one where the swing should show | [Spring roll-call](https://theorangeduck.com/page/spring-roll-call) | `strand` |

## The fight

| Learned | Where | In the engine |
|---|---|---|
| Hong Kong fights go rest, burst, rest. Who hits whom is never in doubt; the hit is seen, then what it does | [David Bordwell](https://www.davidbordwell.net/) | `trade` is blow and answer together; holds after big ones |
| A hit stop freezes both alike, longer for stronger blows but with a limit; the one who is hit shakes more, sideways on the ground, and goes into the hurt pose during it | [Sakurai's column, translated](https://sourcegaming.info/) | one `stop` for everybody in a shot; the hurt pose begins on the contact |
| 8, 12 and 16 pictures at 60 for light, medium and heavy | [Capcom on hit stop](https://game.capcom.com/cfn/sfv/column/131545) | power sets the length of the stop |
| Low cameras make kicks longer; broken pieces show the force; the camera carries the action and is never quite still | writing on Nakamura Yutaka's scenes | the cameras of the examples |

## The game

| Learned | Where | In the engine |
|---|---|---|
| Two avatars drift apart when each plays its own animation on its own clock. Weld them, or drive copies | [Developer forum](https://devforum.roblox.com/t/how-do-you-properly-lock-two-players-in-a-finisher-animation/4004984) | one clock moves everybody in the scene, and every machine plays the same plan |
| `Transform` of a joint is written before physics and starts fresh every frame | [AnimationConstraint](https://create.roblox.com/docs/reference/engine/classes/AnimationConstraint) | how the runtime already works |

**Would not open or had no text:** David Bordwell on Bond and Jackie Chan, David Rosen's talk on procedural animation, Epic's page on full-body IK. Nothing here is taken from them.
