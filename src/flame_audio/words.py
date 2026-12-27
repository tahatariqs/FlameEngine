"""The words people actually use, and what Flame calls them. Asking for gold, a church or a shadow spell simply works."""
from __future__ import annotations

SAME = {
    "material": {
        "steel": "gold silver platinum blade sword chrome titanium mithril aluminium aluminum tin coin", "bell": "bronze brass gong copper", "metal": "iron rust rusty metals pipe machine car shield", "armor": "armour chainmail plate-armor",
        "crystal": "gem gems jewel emerald ruby sapphire diamond amethyst quartz prism crystals", "glass": "window mirror bottle porcelain", "ice": "frost frozen icicle", "wood": "oak log tree plank wooden timber branch", "bamboo": "reed cane",
        "stone": "rock rocks boulder marble granite obsidian cliff mountain moon meteor asteroid ruins temple", "concrete": "brick bricks wall asphalt tile tiles building pavement road ceramic cement", "bone": "bones skull teeth tooth horn shell",
        "plastic": "toy", "rubber": "tyre tire tyres tires", "dirt": "earth soil ground gravel", "mud": "slime swamp goo", "sand": "desert ash", "snow": "powder", "grass": "leaves leaf plants hay", "cloth": "fabric silk paper leather cape sail banner linen velvet",
        "flesh": "skin body meat person human monster somebody someone enemy enemies player character npc opponent man woman", "water": "puddle sea ocean river blood"},
    "mood": {
        "holy": "divine light angel heaven heavenly gold golden sacred celestial star sun solar blessing", "arcane": "magic magical mystic mystical spell mana psychic dream purple", "dark": "shadow evil void demon demonic cursed curse death blood horror umbral night necrotic red",
        "electric": "lightning thunder electricity plasma shock spark energy", "nature": "wind leaf earth poison life heal healing green forest air", "gravity": "space cosmic black-hole blackhole singularity galaxy", "fire": "flame flames lava magma burning explosion hot",
        "ice": "frost cold crystal snow frozen winter", "water": "sea ocean aqua wave tide liquid blue", "tech": "sci-fi scifi robot laser digital cyber machine neon"},
    "space": {
        "cathedral": "church temple crystal-hall palace throne-room", "outdoor": "outside open open-air field sea ocean water beach desert street city plaza island sky", "cave": "dungeon mine cavern crypt", "arena": "stadium colosseum coliseum battlefield ring",
        "canyon": "mountains mountain valley cliffs", "corridor": "hallway hospital school", "tunnel": "sewer pipe subway", "void": "space cosmos dream nothing galaxy", "hall": "large-room warehouse factory gym", "forest": "jungle woods park", "room": "house indoors inside office", "tight": "close dry car cockpit",
        "none": "off"},
    "bus": {
        "impacts": "combat hits impact hit fight", "creatures": "creature monster monsters animal", "voices": "voice dialogue dialog people speech", "abilities": "ability magic spell spells cinematic fx", "weapons": "weapon sword gun", "destruction": "breaking debris",
        "movement": "whoosh air cloth", "water": "sea splash", "vehicles": "vehicle car engine", "footsteps": "steps feet foley", "interface": "ui menu button buttons", "ambience": "environment ambient ambiance background weather", "music": "score song"},
    "who": {
        "man": "guy male boy-adult dude player person hero", "woman": "girl female lady", "kid": "child boy baby", "elder": "old wizard grandpa", "giant": "titan ogre troll", "crowd": "audience fans", "people": "everyone group villagers them",
        "dragon": "hydra drake", "void": "ender ender-dragon enderdragon void-dragon alien otherworldly eldritch cosmic boss-dragon", "wyrm": "serpent snake sea-dragon leviathan worm sea-monster", "lion": "tiger cat panther beast dinosaur", "bear": "gorilla monster", "demon": "devil ghoul zombie oni", "bird": "eagle phoenix griffin hawk"},
}
TURNED = {k: {w: to for to, words in v.items() for w in words.split()} for k, v in SAME.items()}


def mean(kind: str, value, known=None):
    """What Flame calls it. Words Flame has itself always win, and only words it can use are given back."""
    if not isinstance(value, str) or kind not in TURNED or (known and value in known):
        return value
    v = value.strip().lower().replace("_", "-").replace(" ", "-")
    if not known or v in known:
        t = TURNED[kind].get(v, v)
        return v if known and v in known else t
    t = TURNED[kind].get(v)
    return t if t in known else value
