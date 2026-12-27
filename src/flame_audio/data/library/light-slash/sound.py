"""Light slash: A quick, light blade: more air and edge, less weight."""
from flame_audio import Sound

s = Sound("light-slash", 1.4, space="outdoor")
hit = s.event("hit", 0.3)
s.slash(hit, size=2, light=True)
s.climax(hit)
s.save()
