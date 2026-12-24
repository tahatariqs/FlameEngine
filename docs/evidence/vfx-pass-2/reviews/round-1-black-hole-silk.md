I judged both movies from extracted frame sequences, including consecutive frames at the main events. Pixel positions are in 1280x720.

# d3: BLACK HOLE

**1. First visibly wrong: 0.00-1.30 s, clearest at 1.30**
- **Mismatch:** The notes ask for dust reversing, a stone tipping and the caster bracing before 0.80. The floor is almost motionless until 1.2 s, and the only event is a thin white thread that emerges from behind the caster's head, not visibly from a hand. At 1.30 s about ten dark stones pop onto the empty tiles, for example near (490,600), (590,500) and (900,500).
- **Cause to investigate:** the loose debris is spawned or made visible when its pull phase starts, instead of being part of the stage from frame 0.
- **Next render should prove:** the same stones sit in place at 0.00, one tips by about 0.5 s with dust sliding towards the point, and nothing new appears between 1.28 and 1.32.

**2. Further faults, worst first**
1. **6.50-7.20, release:** It breaks into weak, unrelated layers.
   - The reference has two bold rings that dominate the frame. Here the tilted ring is a hairline and the floor ring a faint violet smudge.
   - Four smooth pink/cyan petals (6.60-6.85) make an umbrella shape.
   - Grey cauliflower smoke then rises as an upright cloud over the centre instead of a sheet racing outward.
   - The floor cracks appear almost whole by 6.55, not as a front reaches them.
2. **7.88 to 7.90, caster:** He snaps in one frame from a wide stance to a straight idle, shifting on screen, with no recovery. Stones shrink away at 7.85-7.95 instead of settling.
3. **2.5-5.5, disk:** It is weaker than the reference. The bright cyan spans only about a quarter of the frame and lies nearly level, without the strong down-right tilt. The outer violet lines are kinked and polygonal, and hard-edged pale patches show near (510,310) and (520,395) at 4.80.
4. **6.20-6.50, hang:** The stillness is right, but the subject is a dull 50 px black ball with a grey rim beside an arch pillar. The reference hangs on a tiny bright point. At 6.52 the black ball still sits inside the burst.

**3. Keep**
- Side-framed full caster in red, dusk arches and readable floor.
- Dark core with the near band crossing in front and the back edge hidden.
- The large slab's pass at 5.2-5.7, and the contraction at 5.6-6.15.
- The motion drain before 6.50, the exact release time, and the caster's recoil at 6.55.

**4. Scores**

| Line | Score |
|---|---|
| Reference poses, camera, composition | 18/25 |
| Rhythm, cause and effect | 14/20 |
| Signature event | 13/20 |
| Material, light, color | 10/15 |
| Contact, occlusion, actor | 6/10 |
| Readability, stability | 7/10 |
| **Total** | **68/100** |

# w5: LIVING SILK

**1. First visibly wrong: 0.45-0.75 s**
- **Mismatch:** The growing sheet slices through the target. At 0.45-0.50 its edge cuts across his chest and severs his right-side forearm, then slides down his body as a thin line. The cloth should pass behind and in front of him.
- **Same fault later:** at 5.15-5.45 the centre patch cuts through his head and torso.
- **Cause to investigate:** the sheet's depth path has no clearance around the target's position.
- **Next render should prove:** in consecutive frames at 0.40-0.80 and 5.10-5.50, his outline is always wholly in front of or wholly behind each layer.

**2. Further faults, worst first**
1. **5.15-5.75, ending:** Every shred shrinks and is sucked into the target's chest, with a star glint at 5.3-5.5. This is the fastest motion in the shot, so the payoff is thrown away in about half a second. No painted threads draw taut and release. From 5.7 the frame is nearly empty.
2. **4.28-5.10, tear:** It is not two-stage. Cracks open almost together at left, top and right, giving about seven similar pieces, like a broken plate. No large patch peels towards camera, and no filaments unwind from the edges. Two round holes at upper right (4.15 on) read as a small face.
3. **1.80-3.30, study pose:** It is a frontal wall behind the target, not cloth enclosing him.
   - The near lip is the darker, flatter layer and covers only his lower legs. The notes want a bright near lip and an indigo crest behind.
   - The reference's glowing white fold ridges, deep black openings and sharp crumples are missing.
   - The pose never settles: the left peak grows, then flattens by 3.1.
4. **0.00-4.15, caster and threads:** The caster is flat white and yellow, the brightest solid shape at lower left; the reference shows a dark figure with warm rim light. The gold threads are hairlines lost against the cloth at 1.0-3.3, where the reference has thick glowing beams. The target also lacks the reference's warm backlight until the tear.

**3. Keep**
- Rich blue, cyan and gold marbled paint, and the fixed gold fork staying on its own patch through the tear.
- Real 3D folds, sheet scale (about 85-90% of width at 2.6), and dark surroundings.
- The lip rising to his waist at 3.6-4.1, and the tightening pull at 3.4-3.9.
- Irregular warm-edged tears with no blinding flare, and the floor reflection.

**4. Scores**

| Line | Score |
|---|---|
| Reference poses, camera, composition | 17/25 |
| Rhythm, cause and effect | 13/20 |
| Signature event | 14/20 |
| Material, light, color | 12/15 |
| Contact, occlusion, actor | 5/10 |
| Readability, stability | 8/10 |
| **Total** | **69/100** |

**Limits:** I saw only the recorded angle and length of each movie. I could not check d3's cleanup after 8.00 s, its gameplay trigger or its other camera angles, or w5's side view.
