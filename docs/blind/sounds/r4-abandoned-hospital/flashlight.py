"""Flashlight switch, on or off."""
from flame_audio import Sound

s = Sound("flashlight", 0.22, space="none", loudness=-22,
          about="Roblox horror game: you walk around in an abandoned hospital at night and something is in there with you. It should be really scary. This one: the click of the player's flashlight, on or off. Small, solid, plastic and a spring.")
s.layer("down", "click", 0.008, 0.08, gain=-3, material="plastic", size=1.4, hard=0.7, bus="interface", why="the button goes in")
s.layer("snap", "click", 0.05, 0.09, gain=-1, material="metal", size=1.0, hard=0.8, bright=0.6, bus="interface", why="the contact snaps")
s.layer("tube", "strike", 0.052, 0.12, gain=-13, material="metal", size=0.5, hard=0.4, ring=0.12, bus="interface", why="the metal tube of the torch")
s.save()
