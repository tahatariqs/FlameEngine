"""Something is here: A cold breath, a voice with no words, and it is gone."""
from flame_audio import Sound

s = Sound("ghost-presence", 4.0, space="cathedral")
s.layer("cold", "wind", 0.1, 3.6, [[0, -30], [1.6, -14], [3.6, -40]], speed=0.6, howl=0.9, bright=0.6, pan=[[0, -0.8], [3.4, 0.8]], why="cold air that should not move", bus="ambience")
s.layer("voice", "voice", 1.1, 1.6, -11, say="ahh", who="woman", power=0.15, pan=[[0, -0.5], [1.6, 0.5]], send=1.2, chain=[{"fx": "reverse"}, {"fx": "chorus"}], why="a breath drawn in, not let out", bus="voices")
s.layer("under", "warp", 0.4, 3.2, -17, size=6, turn=-0.05, rough=0.15, why="something wrong underneath")
s.layer("tick", "strike", 2.9, 0.7, -21, material="glass", size=0.4, hard=0.4, pan=0.7, send=1.0, why="a glass moves by itself", bus="ambience")
s.save()
