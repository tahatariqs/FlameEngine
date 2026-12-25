"""Reward: A climb, a shine, glitter coming down."""
from flame_audio import Sound

s = Sound("reward", 2.6, space="plate")
s.button(0.05, "reward")
s.sparkle(0.45, 1.8, turn=0.5, ring=0.7, gain=-10)
s.button(0.5, "coin", gain=-7)
s.save()
