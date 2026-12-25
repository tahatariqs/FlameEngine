"""Click: a soft little bubble pop for every button. Run `flame audio make click` after every change."""
from flame_audio import Sound

s = Sound("click", 0.2, about="ui sounds for a pet simulator: clicking stuff", space="none")

s.layer("tap", "click", 0.01, 0.06, gain=-15, material="plastic", size=0.7, hard=0.5, bright=0.5, why="the finger lands")
s.layer("pop", "osc", 0.012, 0.09, gain=[[0, -60], [0.004, -7], [0.03, -10], [0.09, -50]],
        pitch=[[0, 440], [0.045, 880, "exp"]], shape="sine", why="a bubble pops upward, that is the pet-game feeling")

s.save()
