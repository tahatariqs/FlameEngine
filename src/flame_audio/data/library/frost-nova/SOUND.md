# Frost nova

Cold is drawn together, lets go in one crack, and ice shoots up in a ring.

**Use it for:** Ice spells, a freeze, an ice boss striking the ground.

**Direction:** Hard and dry like stone splitting, with glass only at the edges. It should feel brittle, not pretty.

## Why it is built this way

- The hit is a crack, not a chime: ice is stone that breaks like glass.
- The spikes come after the blast, one by one, so you hear it spread.
- The ice still ticks two seconds later. That is what makes it cold.

## Mistakes to avoid

- Nothing but high bells. That is glitter, not ice.
- A long echo on every spike: they run into one another.

## Try

- bigger=0.6 heavier=0.4 for a boss
- Leave the charge out for a quick cast

## Layers

- `charge/rise` at 0.0, moving level, charge: it climbs and quickens
- `charge/ground` at 0.0, moving level, rumble: the floor starts to feel it
- `charge/pull` at 0.272, -14.0 dB, suck: the air is drawn in
- `burst/light` at blast, -4.0 dB, release: energy let go
- `burst/snap` at blast, -14.0 dB, crack: its edge
- `burst/wave` at blast+0.01, -12.0 dB, shockwave: the push of it
- `burst/sub` at blast, -12.0 dB, sub: weight under the light
- `burst/dust` at blast+0.08, -18.0 dB, sparkle: glitter left in the air
- `impact/snap` at blast, -5.0 dB, crack: the first instant: cuts through everything
- `impact/body` at blast, moving level, boom: the weight in the middle
- `impact/contact` at blast, -9.0 dB, strike: what was hit: ice
- `impact/sub` at blast+0.004, -4.0 dB, sub: pressure in the chest
- `impact/wave` at blast+0.03, -10.0 dB, shockwave: air pushed outward
- `spikes/rush` at blast+0.02, -7.2 dB, whoosh: it shoots up
- `spikes/ring` at blast+0.2, -13.2 dB, strike: and stands there, ringing
- `spikes-2/rush` at blast+0.298, -6.4 dB, whoosh: it shoots up
- `spikes-2/ring` at blast+0.478, -12.4 dB, strike: and stands there, ringing
- `spikes-3/rush` at blast+0.364, -5.6 dB, whoosh: it shoots up
- `spikes-3/ring` at blast+0.544, -11.6 dB, strike: and stands there, ringing
- `spikes-4/rush` at blast+0.6, -4.8 dB, whoosh: it shoots up
- `spikes-4/ring` at blast+0.78, -10.8 dB, strike: and stands there, ringing
- `spikes-5/rush` at blast+0.72, -4.0 dB, whoosh: it shoots up
- `spikes-5/ring` at blast+0.9, -10.0 dB, strike: and stands there, ringing
- `spikes-5/ground` at blast+0.84, -11.0 dB, boom: the biggest one shakes the floor
- `spikes-6/below` at blast-0.11, -7.0 dB, rumble: it works its way under the floor
- `spikes-6/splinters` at blast+0.04, -12.0 dB, rubble: the floor breaks up around them
- `shatter/burst` at blast+0.95, -9.0 dB, shatter: ice giving way
- `shatter/snap` at blast+0.95, -12.0 dB, crack: the break itself
- `shatter/body` at blast+0.95, -15.0 dB, boom: how much of it there was
- `shatter/dust` at blast+1.07, -26.0 dB, sparkle: the last crumbs
- `settling` at blast+1.3, -19.0 dB, fracture: it goes on ticking as it freezes through

## Measured

4 s. -16.4 LUFS, moves by 20.6 dB. Balance in dB: sub -4.3, bass -5.5, low mids -11, mids -11.4, presence -9.8, air -10.9.
A listening machine takes it for Shatter (0.92), Glass (0.88), Breaking (0.72), Crackle (0.58). That says what it resembles, not how good it is.

Seed 1. Licence: Made from nothing by Flame Audio. Use it in anything you make. By Flame Audio.
