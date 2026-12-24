from flame.kit import Scene

s = Scene("event-horizon", "Event horizon", 7.9, palette="void", world="void",
          prompt="A black hole tears open in front of the player, pulls everything into a spinning disk, then collapses and blows up. About 8 seconds.")
hole = (0, 17, -34)
tear, back, fold, star, blow = s.mark("tear", 0.80), s.mark("back", 4.85), s.mark("collapse", 5.10), s.mark("last-star", 5.66), s.mark("blow", 5.90)

s.look_of(all="#232C46", head="#2A3552", arms="#2A3552", hands="#33406A")
s.act([(0, "stand-tall"), (0.55, "gather"), (0.95, "reach-up", "back-out"), (2.6, "reach-up"), (4.9, "call"), (fold + 0.3, "gather", "ease-in"), (blow, "gather"), (blow + 0.10, "both-up", "expo-out"), (6.7, "both-up"), (7.8, "stand-tall")])

# the world goes dark, and something under the caster's feet answers first
s.domain(0, 7.9, 190, cover=0.62, fade_in=0.3, fade_out=0.8, center=(0, 0, -20))
s.world("void", key={"strength": [[0, 1.6], [0.5, 0.35], [7.0, 0.35], [7.9, 1.2]]}, rim={"strength": 1.6})
s.pool(0.12, blow - 0.12, (0, 0, 0), 20, power=1.7)
s.light(0.12, blow - 0.12, (0, 1.2, 1), 3.2, 26, "#7C8CFF", [[0, 0], [0.4, 3.2], [blow - 0.2, 2.6], [blow - 0.12, 0]])
s.veins(0.28, blow - 0.5, (0, 0, -4), 74)
s.mist(0.25, 5.3, (0, 12, -84), 80, 12, (190, 8, 10), power=1.1, opacity=0.8)
s.motes(0.4, 5.0, (0, 12, -18), 90, (70, 24, 40), 4)

s.star(0.34, hole, 34, 0.62, power=3)
s.shake(0.36, 0.5, 0.4)
s.black_hole(tear, star, hole, 24)
s.debris(tear + 0.2, (0, 0, -20), 26, (0.4, 1.8), (10, 26), gravity=-6, life=(2.0, 3.2), radius=22, spread=25)

# silence, one white star, then everything
s.dim(star - 0.10, blow - star + 0.12, 0.72, 0.05, 0.02)
s.impact_frame(star - 0.02, blow - star + 0.02, dark=0.02)
white = ("#000000", "#3A3A3A", "#A0A0A0", "#FFFFFF", "#FFFFFF")
s.star(star, hole, 60, 0.30, palette=white, power=5)
s.beam(star, 0.26, (0, 0, -31), 17, 11, white, 3)
s.veins(star, 0.28, (0, 0, -4), 70, white, power=3, accent=False, grow=0.05)
s.blast(blow, hole, 40)
s.veins(blow, 1.2, (0, 0, -6), 110, power=1.8, grow=0.12)
s.scar(blow + 0.05, 2.0, (0, 0, -14), 78)
s.embers(blow + 0.4, 1.4, (0, 0, -10), 90, (70, 1, 50))

s.shot(0, (2.2, 4.2, 15), (0.8, 6.5, -20), 58)
s.shot(0.75, (1.4, 3.2, 17), (0.4, 10, -34), 56)
s.shot(1.35, (0.4, 3.4, 20), (0, 12.5, -34), 60, ease="back-out")
s.shot(2.86, (-3.5, 3.8, 19), (0, 13, -34), 58, roll=-3)
s.cut(2.9, (-13, 9, -2), (0.5, 16.5, -34), 54, roll=13)
s.shot(4.8, (9, 11, -4), (0, 16.5, -34), 50, roll=4)
s.cut(back, (1.2, 2.8, 14), (0, 13.5, -34), 58)
s.shot(blow - 0.02, (0.6, 2.6, 12.5), (0, 13, -34), 52)
s.shot(blow + 0.55, (0, 7, 46), (0, 14, -34), 62, ease="expo-out")
s.shot(7.9, (0, 6, 50), (0, 11, -34), 60)
s.save()
