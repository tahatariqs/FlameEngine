"""Chase: a loop for as long as it runs behind you. 150 beats a minute, 32 beats."""
from flame_audio import Sound

B = 0.4
s = Sound("chase", 32 * B, space="hall", wet=0.8, loop=True, loudness=-15, phones=1.0, duck=4,
          about="Roblox horror game: you walk around in an abandoned hospital at night and something is in there with you. It should be really scary. This one: a loop that plays while the monster chases you. Racing heart drums like an orchestra's bass drum, chopping scraped strings that clash, something breathing behind you, no melody, not dance music. It must make you panic.")
BOW = [{"fx": "highpass", "hz": 260}, {"fx": "eq", "hz": 2400, "gain": 5, "q": 0.8}, {"fx": "lowpass", "hz": 6500}, {"fx": "tremolo", "rate": 34, "depth": 0.45, "shape": "random"}]
low = [294, 294, 311, 294, 330, 311, 349, 370]
for bar in range(8):
    t = bar * 4 * B
    # the heart: lub-dub, lub-dub, on a big old drum
    for i, (beat, g) in enumerate([(0, 0), (0.7, -5), (2, -2), (2.7, -7)]):
        s.layer(f"drum-{bar}-{i}", "boom", t + beat * B, 0.6, gain=[[0, -5 + g], [0.15, -11 + g], [0.6, -48]], size=2.4 if beat in (0, 2) else 1.6, hard=0.35, bright=0.1, rough=0.2, fade=(0.003, 0.05), bus="music", why="your heart, as big as the building")
    # bows chop two notes a half step apart; the row of hits is different in every bar, so it never becomes a beat
    hits = [[0, 0.5, 1, 2, 2.5], [0, 1, 1.5, 3, 3.5], [0, 0.5, 1.5, 2, 3], [0.5, 1, 2, 2.5, 3, 3.5], [0, 0.5, 1, 2.5, 3], [0, 1.5, 2, 2.5, 3.5], [0, 0.5, 1, 1.5, 2.5, 3], [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5]][bar]
    for i, beat in enumerate(hits):
        up = 2 if (i + bar) % 3 == 2 else 1
        for k, clash in enumerate([1.0, 1.0595]):
            s.layer(f"bow-{bar}-{i}-{k}", "osc", t + beat * B, 0.21, gain=[[0, -34], [0.03, -7 + bar * 0.4 - (i % 2) * 2], [0.12, -11], [0.21, -46]], pitch=[[0, low[bar] * up * clash * 0.985], [0.05, low[bar] * up * clash]], shape="saw", count=5, rough=0.09,
                    pan=0.4 if k else -0.4, fade=(0.008, 0.03), chain=BOW, bus="music", why="bows chopping at two notes that hurt together")
for i, (beat, p) in enumerate([(7.2, 0.7), (18.6, -0.7), (27.3, 0.5)]):
    s.layer(f"clank-{i}", "strike", beat * B, 0.8, gain=[[0, -14], [0.8, -45]], material="armor", size=2.6, hard=0.8, ring=0.3, pan=p, send=1.2, bus="music", why="something is knocked over behind you")
for i, (beat, p) in enumerate([(4.6, -0.6), (13.0, 0.6), (21.2, -0.5)]):
    s.layer(f"behind-{i}", "growl", beat * B, 1.0, gain=[[0, -35], [0.3, -13], [1.0, -45]], who="bear", size=2, rough=0.9, breath=1.4, pan=p, bus="music", why="it is breathing behind you")
s.layer("rise", "osc", 14 * B, 18 * B, gain=[[0, -45], [6.4, -9], [7.05, -13], [7.2, -60]], pitch=[[0, 587], [7.1, 1318, "exp"]], shape="saw", count=9, rough=0.12, fade=(0.05, 0.06), chain=[{"fx": "highpass", "hz": 500}, {"fx": "lowpass", "hz": 6000}, {"fx": "tremolo", "rate": 13, "depth": 0.4, "shape": "random"}], bus="music", why="it is getting closer")
s.layer("air", "warp", 0, 32 * B, gain=-22, size=5, turn=-0.3, rough=0.4, bus="music", why="the dark behind you")
s.save()
