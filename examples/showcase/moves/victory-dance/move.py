"""An emote that loops on the beat. The body says it, so the arms may stay simple."""
from flame_motion import Move

m = Move("victory-dance", title="Victory dance", about="funny dance emote when you win")
m.dance("twist", bpm=126)
m.save()
