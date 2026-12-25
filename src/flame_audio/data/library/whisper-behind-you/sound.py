"""Whisper behind you: Something breathes out close to your neck and says three words."""
from flame_audio import Sound

s = Sound("whisper-behind-you", 4.0, space="corridor", loudness=-21)
s.breathe(0.2, 1.3, pace=0.75, who="woman", pan=-0.6, gain=-4)
s.whisper(1.5, "I see you", who="woman", pan=-0.7)
s.whisper(1.85, "I see you", who="man", pan=0.75, gain=-9, name="other")
s.layer("room", "warp", 0.0, 4.0, [[0, -40], [1.4, -27], [3.9, -44]], size=5, why="the room holds its breath", bus="ambience")
s.save()
