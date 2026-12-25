"""Egg open: it wobbles, cracks, holds its breath and bursts at 1.45 s. Start the pet sound at about 1.6 s, when the shell has quietened down."""
from flame_audio import Sound

s = Sound("egg-open", 2.3, about="ui sounds for a pet simulator: opening a egg", space="plate")

for i, (at, gain) in enumerate([(0.05, -16), (0.33, -15), (0.58, -14), (0.79, -13), (0.96, -12)]):
    s.layer(f"wobble/{i + 1}", "strike", at, 0.2, gain=gain, material="wood", size=0.8 - 0.08 * i, hard=0.35 + 0.08 * i,
            ring=0.2, pan=-0.25 if i % 2 else 0.25, why="the egg knocks from side to side, faster each time")
s.layer("crack/1", "fracture", 0.6, 0.18, gain=-16, material="bone", size=0.5, rate=22, why="the first crack")
s.layer("crack/2", "fracture", 0.97, 0.26, gain=-14, material="bone", size=0.6, rate=45, why="it runs around the shell")

burst = s.event("burst", 1.45)
s.charge(0.5, burst - 0.05, mood="holy", size=0.8, gain=-17)
s.hush(burst - 0.16, 0.16)
s.layer("pop", "osc", burst, 0.16, gain=[[0, -60], [0.005, -1], [0.07, -5], [0.16, -50]],
        pitch=[[0, 220], [0.08, 880, "exp"]], shape="sine", why="the same bubble as the buttons, bigger")
s.layer("shell", "shatter", burst, 0.55, gain=[[0, -2], [0.08, -8], [0.25, -18], [0.55, -45]], material="bone", size=0.7, count=60,
        why="bits of shell, gone quickly so the pet can be heard")
s.burst(burst, mood="holy", size=1.2, gain=-5)
s.feel("burst", shorter=0.8)

s.save()
