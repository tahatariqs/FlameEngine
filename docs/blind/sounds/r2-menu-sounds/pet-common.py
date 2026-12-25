"""Common pet: a small happy hello. Three marimba notes, da-da-daa, and done."""
from flame_audio import Sound

s = Sound("pet-common", 1.0, about="ui sounds for a pet simulator: getting a common pet", space="room")

for i, (at, pitch) in enumerate([(0.02, 587.33), (0.1, 739.99), (0.25, 880.0)]):
    s.layer(f"hello/{i + 1}", "modal", at, 0.6, gain=-8 + i, modes=[pitch, pitch * 3.93, pitch * 9.2], rings=[0.5, 0.14, 0.05],
            gains=[1, 0.35, 0.15], why="D F# A on a little marimba: friendly, nothing more")
    s.layer(f"mallet/{i + 1}", "strike", at, 0.08, gain=-17 + i, material="wood", size=0.4, hard=0.5, ring=0.15, why="the mallet")
s.layer("body", "osc", 0.25, 0.5, gain=[[0, -60], [0.006, -11], [0.5, -50]], pitch=293.66, shape="triangle", why="a little warmth under the last note")
s.layer("pop", "osc", 0.25, 0.1, gain=[[0, -60], [0.005, -11], [0.1, -50]], pitch=[[0, 440], [0.05, 880, "exp"]],
        shape="sine", why="the pet hops out")

s.save()
