"""Corridor: two rivals in a night train. Every blow, step, slide and swing gets its sound from the movement itself (moments.json, written
with the film by Flame Motion); only what the pictures cannot tell is added by hand: the train, the breath, the silences."""
from flame_audio import Sound

s = Sound("corridor-fight", 44.46, title="Corridor", space="corridor", space_size=0.35)
s.ambience("train")
s.fight("moments.json", ground="wood")
s.save()
