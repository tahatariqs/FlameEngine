"""Rock smash: A rock wall bursts: concrete cracking, then stone and grit pouring down."""
from flame_audio import Sound

s = Sound("rock-smash", 4.0, space="outdoor")
hit = s.event("hit", 0.25)
s.wall(hit, material="stone", size=5, lead=True)
s.climax(hit)
s.save()
