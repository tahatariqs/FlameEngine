"""Coin: one bright little coin, short enough to hear a hundred times. All sounds here are in D major, like Flame's glitter."""
from flame_audio import Sound

s = Sound("coin", 0.5, about="ui sounds for a pet simulator: coins", space="none")

s.layer("clink", "strike", 0.01, 0.12, gain=-11, material="metal", size=0.12, hard=0.7, ring=0.2, why="it is metal")
s.layer("clink2", "strike", 0.073, 0.35, gain=-9, material="metal", size=0.1, hard=0.75, ring=0.4, why="and it spins out ringing")
s.layer("ding", "blip", 0.012, 0.12, gain=-11, tune="one", pitch=1174.66, bright=0.35, ring=0.12, material="glass", why="D: picked up")
s.layer("ding2", "blip", 0.075, 0.38, gain=-9, tune="one", pitch=1760, bright=0.35, ring=0.28, material="glass", why="A: yours")
s.layer("body", "osc", 0.075, 0.2, gain=[[0, -60], [0.004, -13], [0.2, -50]], pitch=880, shape="triangle", why="warmth, so it never stings")

s.save()
