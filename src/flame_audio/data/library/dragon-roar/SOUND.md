# Dragon roar

It draws breath. You have half a second to be afraid.

**Use it for:** A dragon's entrance, a boss changing phase.

**Direction:** Breath, chest, throat, shriek, and the hills answering.

## Why it is built this way

- The breath before it is the best part.
- Throat and shriek are two voices that do not quite agree. One voice would be a lion.
- It falls at the end. A roar that stays up is a siren.

## Mistakes to avoid

- Playing it at every attack. One roar is an event; use growl for the rest.

## Try

- who="wyrm" darker=0.4 for an older one
- smaller=0.7 for a young one

## Layers

- `roar/breath` at 0.13, -15.0 dB, growl: it draws breath
- `roar/voice` at 0.55, 1.0 dB, roar: the roar
- `roar/under` at 0.6, -11.0 dB, roar: a second, deeper throat makes it huge
- `roar/force` at 0.65, -18.0 dB, shockwave: the push of its breath
- `roar/floor` at 0.63, -24.0 dB, rumble: the ground answers
- `wind` at 0.75, -13.0 dB, whoosh: its breath reaches you

## Measured

3.8 s. -14.5 LUFS, moves by 18.4 dB. Balance in dB: sub -2.8, bass -7.5, low mids -7.7, mids -9.3, presence -19.4, air -36.
A listening machine takes it for Vehicle (0.81), Explosion (0.43), Sound effect (0.39), Roar (0.32). That says what it resembles, not how good it is.

Seed 1. Licence: Made from nothing by Flame Audio. Use it in anything you make. By Flame Audio.
