"""Through the wall: Somebody is hit so hard that they leave through the wall."""
from flame_audio import Sound

s = Sound("through-the-wall", 4.2, space="corridor")
hit = s.event("hit", 0.25)
wall = s.event("wall", 0.75)
s.punch(hit, power=1.4, gain=-5)
s.whoosh(wall - 0.12, size=2, speed=2.2, gain=-9)
s.slam(wall, into="concrete", power=1.8, through=True)
s.bodyfall(wall + 1.15, floor="concrete", gain=-9)
s.climax(wall)
s.save()
