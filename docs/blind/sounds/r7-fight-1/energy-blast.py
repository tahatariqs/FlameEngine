"""Energy blast: power sucked into two hands, a breath, then it all goes out at once and roars away from you."""
from flame_audio import Sound

ASK = "make me some cool fight sounds. like ... a energy blast. make them hit HARD i want ppl to go omg"
s = Sound("energy-blast", 2.6, space="outdoor", phones=0.8, tilt=0.1, loudness=-14, about="One anime energy blast: a short charge, then a giant ki blast is fired. " + ASK)
fire = s.event("fire", 0.6)
s.charge(0.0, fire, mood="tech", size=5, power=1.6, hush=0.1, gain=-2)
s.burst(fire, mood="tech", size=6, power=2, end=fire + 1.1)
s.take("burst", 4)
s.level("burst/coils", -9)
s.level("burst/light", -1)
s.shot(fire, mood="electric", size=4, gain=1)
s.layer("pew", "bolt", fire, 1.0, [[0, 3], [0.3, -3], [1.0, -20]], mood="tech", size=6, pitch=900, turn=-3.2, why="the shot itself, bending down as it leaves", bus="abilities")
s.layer("sweep", "osc", fire + 0.02, 0.9, [[0, 0], [0.3, -3], [0.9, -26]], pitch=[[0, 1760], [0.18, 740, "exp"], [0.9, 147, "exp"]], shape="saw", count=5, rough=0.03, chain=[{"fx": "distort", "drive": 10, "blend": 0.5}, {"fx": "lowpass", "hz": [[0, 9000], [0.9, 900]]}, {"fx": "phaser", "rate": 5}], why="the energy itself, tearing downward", bus="abilities")
s.layer("stream", "beam", fire + 0.03, 1.2, [[0, -8], [0.5, -10], [1.2, -30]], mood="tech", size=5, rough=0.6, pan=[[0, 0], [1.2, 0.4]], why="the blast pouring away from the hands", bus="abilities")
s.layer("slam", "boom", fire, 1.2, [[0, -4], [0.25, -11], [1.2, -26]], size=6, hard=0.9, bright=0.4, why="the kick of letting go", bus="impacts")
s.layer("weight", "sub", fire + 0.006, 1.1, -6, size=7, pitch=75, turn=1.6, why="felt in the chest", bus="impacts")
s.whoosh(fire + 0.35, size=7, speed=1.4, gain=0, pan=[[0, 0], [0.9, 0.5]], name="rush")
s.layer("crawl", "arc", fire + 0.2, 0.9, [[0, -10], [0.9, -22]], rate=60, size=1.6, why="what is left crawls away", fade=(0.01, 0.2))
s.keep_up("sweep")
s.climax(fire)
s.save()
