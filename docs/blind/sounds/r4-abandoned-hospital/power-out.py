"""The power goes. Everything goes dark."""
from flame_audio import Sound

s = Sound("power-out", 3.8, space="hall", space_size=1.6, loudness=-14, phones=0.9,
          about="Roblox horror game: you walk around in an abandoned hospital at night and something is in there with you. It should be really scary. This one: the power of the whole hospital fails: a huge breaker trips, the machines run down, then nothing.")
s.impact(0.03, size=2, material="steel", debris=False, gain=-4, name="breaker")
s.layer("arc", "arc", 0.03, 0.35, gain=-8, power=2, rate=50, size=1.5, bus="impacts", why="it sparks as it opens")
s.layer("hum-down", "mains", 0.05, 2.4, gain=[[0, 2], [0.9, 0], [1.9, -10], [2.4, -45]], pitch=[[0, 120], [2.4, 40, "exp"]], rough=0.6, bright=0.4, bus="abilities", why="the building loses its breath")
s.layer("fans-down", "motor", 0.05, 2.6, gain=[[0, 0], [1.2, -4], [2.1, -14], [2.6, -48]], pitch=[[0, 330], [2.6, 45, "exp"]], size=2.5, load=0.2, bus="abilities", why="the fans run out")
s.layer("breaker-2", "strike", 0.62, 0.8, gain=-9, material="steel", size=2.6, hard=0.8, ring=0.25, pan=-0.6, send=1.2, bus="impacts", why="the next floor")
s.layer("breaker-3", "strike", 1.12, 0.8, gain=-14, material="steel", size=2.8, hard=0.7, ring=0.25, pan=0.6, send=1.5, bus="impacts", why="and the one below")
s.save()
