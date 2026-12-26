"""Heavy punch: an anime finisher. Arm comes in, a blink of nothing, bone, weight, the air bursts away."""
from flame_audio import Sound

ASK = "make me some cool fight sounds. like a heavy punch ... make them hit HARD i want ppl to go omg"
s = Sound("heavy-punch", 1.4, space="outdoor", phones=0.8, tilt=0.15, loudness=-13.5, about="One very heavy anime punch for a fighting game, played when the fist lands. " + ASK)
hit = s.event("hit", 0.2)
# power stays under 1.5: above it the block adds a 1.4 s blast and the punch turns into an explosion
s.punch(hit, power=1.45, size=1.3)
s.level("punch/arm", 4)
s.level("punch/snap", 3)
s.level("punch/real", 6)       # the real slap: this is what a phone plays
s.level("punch/ribs", 4)
s.level("punch/meat", 3)
s.level("punch/sub", -3)
s.level("punch/real-bone", -8)  # its late crackle sat alone after the hit, like a creaking door
s.layer("smack", "strike", hit + 0.004, 0.25, -5, material="flesh", size=0.7, hard=1.0, why="skin, right in the middle of the ear", bus="impacts")
s.layer("knock", "drop", hit, 0.5, -7, material="flesh", floor="stone", size=2.6, hard=0.8, why="the whole body takes it", bus="impacts")
s.layer("floor", "sub", hit + 0.006, 0.7, -11, size=3.5, pitch=68, turn=1.4, why="felt in the chest", bus="impacts")
s.layer("boom", "boom", hit + 0.01, 0.7, [[0, -9], [0.12, -12], [0.7, -26]], size=2.4, hard=0.5, bright=0.5, chain=[{"fx": "lowpass", "hz": [[0, 5000], [0.5, 500]]}], why="more than a person could do", bus="impacts")
s.layer("second", "boom", hit + 0.075, 0.6, [[0, -10], [0.15, -15], [0.6, -30]], size=4, hard=0.3, bright=0.2, chain=[{"fx": "lowpass", "hz": 900}], why="a deeper second edge: that is what reads as huge", bus="impacts")
s.hush(hit - 0.035, 0.035)
s.climax(hit)
s.save()
