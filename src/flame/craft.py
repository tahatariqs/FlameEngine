"""What an agent needs who has never seen Flame: which block is which kind of thing, what somebody's words ask for, a first scene that already has all the
parts of a strong move, and a check that says which part is missing. Nothing here judges beauty; it knows what strong effects are made of."""
from __future__ import annotations

import math
import re

from . import elements, realstart
from .core import spoken
from .endings import hanging, stickers
from .outfits import OUTFITS, PEOPLE, called
from .rng import stream
from .turned import INTO, STUFF, first_scene, stuff_in, unanswered

# How the kit is listed: by what a block is for. Everything in here exists in Scene; what is not named here comes last.
GROUPS = {
    "Made of an element (start here when they name fire, water, blood, lightning, ice, shadow, wind, light, poison, petals)": ["element"],
    "The realistic side, for a game that looks like a film (guns, cars, a robbery, bombs, fire); flame guide realistic": ["gunfire", "bullet_hit", "real_explosion", "rocket", "grenade", "hydrant", "rotor_wash", "nitro", "backfire", "police_lights", "scrape", "hot_sparks", "money", "burning", "car_explodes", "car_crash", "station_explodes", "fire_run", "fire_jet", "door_blown", "cut_open", "beam_line", "window_breaks", "lit_charge", "burnout", "headlights", "wreck", "rocked", "gone", "fire_sheet"],
    "Their own models in the film, and things to judge an effect on when there are none": ["gun", "car", "model", "face", "stand_in_gun", "stand_in_car", "stand_in_vault_door", "stand_in_dynamite", "street", "town", "vault"],
    "Real 3D liquid (water, blood, lava, slime, poison)": ["liquid", "water_drop", "water_body", "puddle"],
    "The big thing itself, finished": ["rift", "sun", "black_hole", "drawn_in", "domain", "dragon", "creature", "hydra", "bite", "ram", "swarm", "roots", "meteor", "tornado", "geyser", "ray", "shaft", "breath", "aura", "strike", "explosion", "fireball", "great_wave", "crystal", "seal", "nucleus", "whirlpool", "dark_matter", "void", "ground_portal", "cleave", "energy_blade"],
    "A small story: somebody steals the egg and its keeper wakes": ["dragon", "treasure", "steals", "carries", "caught", "flees", "burnt"],
    "A small story: an egg hatches, a chest opens, a rare prize, everybody jumps": ["crowd", "rattles", "hatches", "shell_cap", "opens", "rises", "pillar", "halo", "confetti", "letters", "leans_in", "gasp", "cheers"],
    "Something happens to a whole map and everybody in it (meteor, tornado, tsunami, earthquake)": ["crowd", "looks_up", "runs", "scattered", "sucked_in", "gets_up", "meteor", "tornado", "great_wave", "chasm", "upheaval"],
    "A giant boss comes out of the ground, roars, strikes and has a name": ["climbs_out", "pounds", "letters", "scattered", "runs"],
    "Somebody becomes coins, gems, bricks, money, hearts, bones or the buyer's own model, and many of those things": ["turns_into", "bursts", "throws", "fountain", "gathers", "giant", "heap", "rains", "small", "small_look"],
    "Things of the buyer's own game, and a game made of blocks": ["theirs", "their_map", "cubes", "hoop"],
    "Simulated and moving pictures (what makes it look expensive)": ["fluid", "film", "fire", "smoke", "ink_cloud", "flipbook", "paint"],
    "Cuts and strokes": ["ink_slash", "slash_storm", "screen_cut", "slash", "arc_cut", "whirl", "feathers", "swing", "fire_arc", "blade_fire", "fire_river", "ablaze", "crackle"],
    "Threads, ribbons, cloth": ["spider_web", "web", "wrap", "cord", "light_ribbons", "threads", "helix", "bolts", "veil", "scraps"],
    "People and light": ["dissolve", "assemble", "encase", "shatter_body", "cut_body", "drag_under", "giant_hand", "left_behind", "send_flying", "act", "perform", "victim", "react", "flinch", "look_of", "portrait", "hand"],
    "The hit": ["ink_frame", "impact_frame", "blast", "flash", "star", "rays", "ring", "hit", "clang", "thud", "dent", "snap", "shatter", "shatter_seal"],
    "The ground": ["crater_pit", "chasm", "crater", "debris_storm", "debris", "upheaval", "veins", "scar", "pool", "lake", "crystals", "frost", "ripple", "heave", "splash", "dust", "puff", "ruin", "scuff", "grind"],
    "The air and what is left": ["embers", "motes", "mist", "pull", "beam", "glow", "light", "sparks", "floaters", "shed"],
    "Time and the camera": ["mark", "shot", "cut", "hit_shot", "flying_shot", "bite_shot", "beaten_shot", "last_look", "last_face", "start_film", "end_film", "shake", "handheld", "focus", "punch", "dim", "grey", "freeze", "hitstop", "time_stop"],
    "Building parts of your own": ["add", "asset", "sculpt", "point", "move", "thing", "prop", "sheet", "world", "sky", "save"],
}

# Which body `dark_matter` takes, by their words, and how wide it is then.
DARK = [("hand", "hands?|fists?|claws?|grabs?"), ("snake", "snakes?|serpents?|worms?"), ("spikes", "spikes?|spears?|thorns?|blades?"), ("pool", "pools?|puddles?|slime|goo|liquid"), ("man", "clones?|soldiers?|army|twin|ninjas?|demons?|ghosts?|(?:his|her|their|my|own) (?:own )?shadows?")]
SIZES = {"hand": 18, "snake": 24, "spikes": 26, "pool": 28, "man": 17}

# Words people use, and the block that already is that thing. (pattern, block, what to say about it)
THINGS = [
    (INTO + r" (?:\w+ ){0,3}?(?:" + "|".join(w for w, *_ in STUFF.values()) + ")", "turns_into", "s.turns_into(who, 'coins', hit): limb by limb they become coins, gems, bricks, money, blocks, hearts, bones or a model of the buyer's own map, their face last; then s.bursts(who, boom), s.fountain, s.gathers(...) into one point, s.giant with their face on it, s.heap, s.rains, s.throws"),
    (r"dark ?matter|(?:living|his|her|their|my|own|dark) shadows?|shadows? (?:\w+ )?(?:hands?|monsters?|beasts?|creatures?|dragons?|demons?|clones?|soldiers?|army|snakes?|things?)", "dark_matter", "s.dark_matter(at, seconds, where, shape, size, toward=who): a shadow with a real 3D body and stars inside it comes up out of a hole in the floor: dragon, hydra, snake, hand, man, spikes, pool, or your own lines. Never a flat picture on the floor"),
    (r"dragons?|serpents?|leviathan", "creature", "s.creature: a sculpted beast that flies a path; or s.swarm(..., [(0, 'burst'), (0.8, 'dragon')]) for one of light"),
    (r"hydras?|headed|heads|monsters?|beasts?|krakens?|snakes?|summon\w* (?:\w+ ){0,3}?(?:stuff|things?|something|creatures?|demons?|pets?|minions?|servants?)", "hydra", "heads = s.hydra(at, ...): it breaks out of the ground, with three heads or one; then s.bite(heads[1], who, at, then='slam' | 'throw' | 'swallow') or s.ram(heads[0], who, at): somebody really is in its teeth. s.bite_shot(head) films it"),
    (r"(?:portals?|gates?|holes?|abyss|pits?) (?:\w+ )?(?:in|on|under|into|out of|from|below) (?:\w+ )?(?:ground|floor|earth|feet)|quicksand|grave", "ground_portal", "s.void(at, seconds, where, size): a hole whips open in the floor and one looks down into mist and stars at real depths; s.drag_under takes somebody down into it. Film it from above"),
    (r"beam\w* (?:\w+ )?up|abduct\w*|ufos?|aliens?|spotlights?|god ?rays?|heavenly light", "shaft", "s.shaft(at, seconds, a, b): a widening shaft of light from an eye, a ship or a god, with flecks drawn up in it; lift them with s.move"),
    (r"burnouts?|drift\w*|tires?|tyres?|(?:race|sports?|muscle|police) ?cars?|cars?|racing|street ?race|trucks?|motorbikes?", "burnout", "s.burnout(at, seconds, car): thick volumetric tyre smoke, rubber and black marks; car = s.stand_in_car() to judge it on; s.headlights shine through the smoke"),
    (r"fog\w*|mist\w*|haz[ey]|volumetric\w*|atmospher\w*|smok(?:e|ey|y)|gas|gases|smog|fumes?|steam\w*|grenades?", "fog", "s.fog: real fog banks; s.smoke(at, seconds, where, kind): thick 3D smoke; both light up in the lamps that s.light_beam and s.god_rays give back. In a whole game instead of one effect: `flame air` packs fog, beams and smoke for Studio"),
    (r"(?:sun|light) ?(?:beams?|shafts?|rays?)|sunlight|searchlights?|flashlights?|torchlight|headlights?|stage lights?", "light_beam", "s.light_beam(at, seconds, where, toward): a beam that stands in the air; s.god_rays: sun that falls through; s.headlights for a car"),
    (r"(?:giant|huge|big|demon|shadow|stone|clawed|skeleton) (?:\w+ )?hands?|hands? (?:out of|from|comes?|rises?|reach\w*)", "giant_hand", "s.giant_hand(who, at, seconds, size, down=True): a clawed hand breaks out of the ground behind them, stands open, shuts round them and takes them down"),
    (r"grabs?|grabbed|grabbing|drags?|dragged|dragging|swallow\w*|devour\w*|pull\w* (?:\w+ )?(?:down|under|in|into)", "drag_under", "s.drag_under(who, at, seconds): roots wind round them and tear them down in jerks until the gate snaps shut"),
    (r"rift|portal|tear|tears|dimension|gate|crack(?:s)? in the sky|eye", "rift", "s.rift(inside='eye' | 'nebula' | 'void' | 'fire'): the sky tears open"),
    (r"suns?|solar|supernova|star ?ball|spirit ?bomb|giant fireball", "sun", "s.sun: a boiling sun that grows with every blow and can be cut in two"),
    (r"black hole|singularity|gravity", "black_hole", "s.black_hole"),
    (r"domain|realm", "domain", "s.domain for the sky and floor, s.rift in it"),
    (r"meteors?|comets?|asteroids?", "meteor", "s.meteor"),
    (r"waves?|tsunamis?|tidal ?waves?|flood\w*|ocean|surf", "great_wave", "s.great_wave(at, seconds, a, b): a wall of water that rears up, curls over with claws of foam and breaks on b; other palettes for lava, blood, shadow"),
    (r"(?:fire|flame|water|blood|lava|slime|acid|poison|ice|energy|lightning|shadow|light|magic|giant|huge|big) ?(?:balls?|orbs?|spheres?|bombs?)|(?:fire|water|ice|energy|plasma|spirit|snow|lava|magma)balls?", "ball", "element.ball(at, hold, to, hit, size): it streams together over their head or in a hand, is thrown and bursts on somebody exactly at `hit`; water, blood and poison are one body of real 3D liquid"),
    (r"(?:water|blood|lava|slime|acid|liquid|poison) ?(?:bubbles?|prisons?|jets?|cannons?|beams?|whips?)|bubbles?|slime|goo|liquids?|lava|magma|geysers?|fountains?|splash\w*|waterfalls?|drown\w*|acid|puddles?", "liquid", "s.liquid(at, where, kind): real 3D liquid. \"orb\" holds together and bursts at until=, \"jet\" shoots at toward=, \"whirl\" shuts somebody in, \"burst\", \"pillar\", \"crown\", \"pour\", \"wave\", \"slash\""),
    (r"fr[eo]e?z\w*|frozen|shatter\w*|statues?|petrif\w*|turn\w* to (?:stone|ice|glass)", "encase", "s.encase(who, at, until): ice shoots up round them, and at `until` they break into pieces with it; s.shatter_body alone for stone and glass"),
    (r"(?:turns?|turning|burst\w*|becom\w*|dissolv\w*) into (?:\w+ )?(?:petals?|blossoms?|flowers?|water|ash(?:es)?|fire|flames?|smoke|blood|shadows?|ravens?|butterfl\w+|lightning|light)|melt(?:s|ed|ing)? (?:a |the |an |his |her |their |some )?(?:guy|man|woman|person|people|enem\w+|someone|somebody|body|him|her|them|dude|player\w*|face|noob\w*)", "unmake", "element.unmake(who, at): they come apart into their element, bit by bit along its stream; bring them back with s.assemble or a second victim elsewhere"),
    (r"tornado|cyclone|twister|hurricane", "tornado", "s.tornado"),
    (r"explosions?|explode|explodes|boom|nuke|bomb|blast", "explosion", "s.explosion, or element.hit / element.finish"),
    (r"beams?|lasers?|ray|cannon|kame\w*", "ray", "s.ray, a hard beam; s.breath when it should billow"),
    (r"breath|breathes|breathing fire|flamethrower", "breath", "s.breath(a, b)"),
    (r"swords?|katanas?|blades?|slash\w*|cuts?|slic\w*|scythe|samurai|ninja", "cuts", "element.cut two or three times, faster each time; s.slash_storm; s.screen_cut for the last one; element.sever(who, at) when it goes right through somebody: a line, a pause, two halves"),
    (r"auras?|power ?ups?|charg\w*|transform\w*|awaken\w*|super", "charge", "element.charge(who='caster')"),
    (r"teleport\w*|vanish\w*|disappear\w*|ghost|soul|spirit|dissolv\w*|dies|death", "dissolve", "element.blink(who, at, to): gone and there, in a bolt, for anything fast; element.flurry(who, times): cuts from every side; slow and magical: s.dissolve and s.assemble"),
    (r"(?:kick|launch|knock|punch|throw|uppercut)\w* (?:\w+ ){0,3}(?:up|into the (?:air|sky))", "launch", "element.launch(who, at, high=20), then element.smash(who, later) brings them down into a crater"),
    (r"roots?|trees?|vines?|tentacles?|plants?|nature|wood", "roots", "s.roots(reach=who)"),
    (r"webs?|threads?|strings?|spiders?|chains?|ropes?", "web", "s.spider_web behind them, s.cord from her hands to them, s.wrap round them and crush; s.web(lines) for threads of your own"),
    (r"crystals?|gems?|diamonds?", "crystals", "s.crystals and s.crystal"),
    (r"magic circles?|seals?|runes?|spells?|summon\w*|rituals?|wizards?|mages?", "seal", "s.seal, upright or on the floor"),
    (r"wings?|angels?|phoenix|birds?|swarms?|particles?|galax\w*|stars?", "swarm", "s.swarm(..., [(0,'burst'), (0.8,'wings')]): thousands of flecks that become things"),
    (r"earthquakes?|crater|ground|smash\w*|slams?|stomps?|punch\w*|fists?", "slam", "element.finish on the ground: crater, stone, ring"),
    (r"time ?stops?|frozen time|slow ?mo\w*", "time_stop", "s.time_stop"),
]

# What Flame can do that nobody guesses: the machines somebody would otherwise fake with a few parts, or never offer. (pattern of the words that call for it, its name, what it is for,
# a line to copy, how a scene shows that it was used). `flame brief` prints all of them, the ones the sentence calls for first, and `flame make` says when one of those is missing.
FEATURES = [
    (r"liquids?|water\w*|waves?|ocean|sea|rain\w*|river|aqua|tide|tidal|flood\w*|tsunamis?|blood\w*|bleed\w*|gore|lava|magma|molten|poison\w*|acid|venom|toxic|slim\w+|goo|gooey|ooz\w+|milk|honey|oil|juice|paint|splash\w*|bubbles?|geysers?|fountains?|waterfalls?|pour\w*|drown\w*|drip\w*|spill\w*|melt\w*",
     "3D liquid simulation", "real liquid that bursts, sprays, pours, holds together as a ball, whirls round somebody, falls and runs out over the floor", 's.liquid(hit, (6, 4, -30), "burst", 24)   # or "orb" (until=hit), "jet" (toward=, who=), "pillar", "crown", "pour", "whirl", "wave", "slash"; power.pour(...) in the colours of an element',
     r"\.(?:liquid|pour|ball|water_drop|water_body)\(", ("liquid",)),
    (r"fir\w*|flam\w*|burn\w*|blaz\w*|infern\w*|smok\w*|explo\w*|bombs?|nukes?|blasts?|ink|fog|portals?|steam|gas", "fluid simulation", "fire, smoke, ink and energy that roll and curl as they really do, as moving pictures in flat anime tones", 's.film(hit, 1.0, (6, 7, -30), s.fluid("burst"), 30)   # burst, flame, smoke, ink, swirl, jet; ready made: s.explosion, s.fire, s.ink_cloud',
     r"\.(?:fluid|fire|smoke|ink_cloud|explosion|fireball|breath|element)\(", ()),
    (r"smok\w*|fog\w*|mist\w*|haz[ey]|gas|gases|smog|grenades?|clouds?|dust\w*|steam\w*|fumes?|exhaust|explo\w*|bombs?|nukes?|cars?|drift\w*|burnouts?|tires?|tyres?|racing|race|trucks?|motorbikes?|headlights?|searchlights?|flashlights?|torch(?:es)?|spotlights?|god ?rays?|sun ?(?:light|beams?|rays?)|light ?(?:beams?|shafts?|rays?)|volumetric\w*|atmospher\w*|spooky|horror|haunted|forests?|rockets?|jets?|engines?|chimneys?|landing|lands",
     "volumetric smoke, fog and light", "thick 3D smoke that shades itself and lights up in every beam: tyre smoke, explosion clouds, dust, plumes, fog banks, headlights, god rays", 's.smoke(hit, 3, (6, 0, -30), "burst", 34)   # "burst", "column", "ring", "gust", "vortex" are simulated; "tire", "exhaust", "dust", "rocket", "fire", "magic", "plume" follow what moves; s.fog, s.light_beam, s.god_rays, s.headlights(at, seconds, car), s.burnout(at, seconds, car)',
     r"\.(?:smoke|fog|light_beam|god_rays|headlights|burnout|explosion)\(", ("volume",)),
    (r"cloths?|silk\w*|fabric|capes?|cloaks?|flags?|banners?|curtains?|ribbons?|scar(?:f|ves)|veils?|sails?|robes?|ghosts?|jellyfish\w*|(?:giant|huge|tidal) waves?|tsunamis?", "dynamic surfaces", "sheets that bend, billow and change their shape: cloth, silk of light, sails, a sea that rears up", 's.light_ribbons(grow, 3.0, "caster")   # s.veil, s.sheet, s.great_wave, s.scraps',
     r"\.(?:veil|sheet|light_ribbons|great_wave|scraps|domain|wrap)\(", ("surface", "ribbon")),
    (r"dragons?|serpents?|snakes?|beasts?|monsters?|hydras?|leviathan|krakens?|creatures?|phoenix|wol(?:f|ves)|animals?", "sculpted creatures", "a beast with jaws, fins and whiskers that swims a path, or breaks out of the ground and bites, lifts and slams somebody", 'heads = s.hydra("beast", grow, 6, (6, 0, -62)); end, place = s.bite(heads[1], "target", hit)   # s.ram, s.creature on a path; s.swarm(..., [(0, "burst"), (0.8, "dragon")]) for one of light',
     r"\.(?:creature|hydra|swarm|sculpt|dragon)\(", ("spine",)),
    (r"kill\w*|dies?|death|slic\w*|cuts?|sever\w*|halves|half|freez\w*|frozen|teleport\w*|vanish\w*|disappear\w*|dissolv\w*|turn\w* into|transform\w*", "bodies that come apart", "somebody falls in two halves, freezes and shatters, turns into petals, embers, water or light, or limb by limb into coins, gems, bricks, money or the buyer's own model", 'power.sever("target", hit)   # power.unmake, s.encase(until=hit), s.dissolve, s.assemble, s.giant_hand',
     r"\.(?:blink|flurry|sever|unmake|encase|dissolve|assemble|shatter_body|cut_body|giant_hand|drag_under|left_behind|turns_into|bursts)\(", ()),
    (r"smash\w*|slam\w*|ground|earth\w*|quak\w*|crater|stomp\w*|punch\w*|meteors?|impact|rocks?|stones?|break\w*|destr\w+|debris|collaps\w*", "ground that really breaks", "a crater with depth, slabs that fold up, stones that fly in one arc, land, bounce and sink; cracks that end at the rim", "s.crater_pit(hit, (6, 0, -30), 24); s.debris(hit, (6, 0, -30), 40)   # s.chasm, s.upheaval, s.ruin, s.dent",
     r"\.(?:crater_pit|chasm|upheaval|debris\w*|ruin|finish|dent|meteor|cleave|shatter)\(", ("debris", "fracture")),
    (r"swarms?|souls?|spirits?|particles?|stars?|galax\w*|butterfl\w+|ravens?|bats|fireflies|petals?|words?|letters?|names?|summon\w*|wings?|angels?", "swarms that take shapes", "thousands of flecks that are a dragon, wings, a sword, a galaxy, a word or somebody's body, and turn into each other", 's.swarm(grow, 3, (6, 11, -30), [(0, "galaxy"), (0.8, "wings"), (1.8, "burst")], 1600)   # "words:GO", "body:target"',
     r"\.(?:swarm|assemble|dissolve|unmake|hydra|creature)\(", ("swarm",)),
    (r"shadows?|dark\w*|void|abyss|curs\w+|nether|portals?|holes?|gates?", "dark matter and a void with depth", "a shadow with a real 3D body and stars inside it (dragon heads, a giant hand, a snake, a dark twin, spikes) that comes up out of a hole one looks down into",
     's.dark_matter(grow, 2.2, (6, 0, -44), "hydra", 26, toward="target")   # or "dragon", "hand", "snake", "man", "spikes", "pool", "strokes" (lines=); s.void(at, seconds, where, size) is the hole alone', r"\.(?:dark_matter|void|ground_portal|drag_under|black_hole|rift|domain)\(", ()),
    (r"webs?|threads?|strings?|chains?|ropes?|spiders?|whips?|puppet\w*|roots?|vines?|tentacles?", "living threads and roots", "cords that sag, shiver when plucked, tear and burn; webs that shut like a fist; roots that wind round somebody", 's.cord(grow, 2, s.hand("left"), "target", cut=hit)   # s.spider_web, s.wrap, s.web, s.roots',
     r"\.(?:cord|web|spider_web|wrap|threads|roots|drag_under|helix)\(", ("strand",)),
]
FIGHT = r"\b(?:fights?|fighting|vs\.?|versus|duel\w*|battle(?!ground)\w*|brawl|clash\w*|against)\b"
STAGE = {"fire": "night-arena", "water": "moonlit-sea", "blood": "night-arena", "lightning": "night-arena", "ice": "night-arena", "shadow": "night-arena", "wind": "dusk-arena", "light": "dusk-arena", "poison": "night-arena", "blossom": "dusk-arena"}


CREW = [(-13, -5), (12, -8), (-7, -16), (8, -20), (20, -16), (-20, -18), (0, -28)]  # where the others stand, seen from the target
WHO = {"fire": ("swordsman", "demon"), "water": ("monk", "demon"), "blood": ("weaver", "swordsman"), "lightning": ("mage", "demon"), "ice": ("mage", "swordsman"), "shadow": ("demon", "king"), "wind": ("monk", "swordsman"), "light": ("king", "demon"),
       "poison": ("mage", "swordsman"), "blossom": ("weaver", "demon")}  # who casts it, and at whom


# Series people name when they mean a way of drawing. What to take from each is the craft, in general words; its people, names, marks and moves stay with their owners.
STYLES = [
    (r"demon ?slayer|kimetsu\w*", "inked sword cuts made of one element that streams like a coloured woodblock print; the element is far bigger than the person; stillness, one breath, then a run of cuts that join into one river; flat bright tones with dark outlines"),
    (r"jujutsu ?kaisen|jjk", "heavy bodies, black and one burning colour, drawn impact frames, a world of its own that closes over the fight (s.domain, s.rift, element shadow)"),
    (r"dragon ?ball\w*|dbz", "a long charge that shakes the ground, a hard beam that meets another, craters, speed so high that only the hits are seen (element.charge, s.ray, s.crater_pit)"),
    (r"naruto|boruto", "hand poses, a ball or a storm of energy in one palm, smoke, a run-up along the ground (s.nucleus, element.throw)"),
    (r"one ?piece", "a huge wind-up, a fist far too big, white shock rings, sky and sea that split (s.feathers, s.ring, s.cleave)"),
    (r"bleach", "one black and coloured crescent as wide as the street, silence before it, the picture turned to ink (element shadow, s.screen_cut, s.ink_frame)"),
    (r"solo ?leveling", "violet black flames on the floor, shapes rising out of it, glowing eyes, afterimages (element shadow, s.assemble, s.roots)"),
    (r"chainsaw ?man|attack ?on ?titan|aot|my ?hero\w*|mha|one ?punch ?man|opm|anime", "few drawings for the blows and many for the camera, held poses on contact, drawn impact frames, speed lines, hard colours"),
]


def style(text: str) -> tuple[str, list[tuple[str, str]]]:
    """Takes the names of series out of a sentence, so that "demon slayer" is not heard as a demon: (the rest, [(name, what makes that look)])."""
    found, low = [], spoken(text).lower()
    for pat, how in STYLES:
        if m := re.search(rf"\b(?:{pat})\b", low):
            found.append((m.group(0), how))
            low = low.replace(m.group(0), " " * len(m.group(0)))
    return low, found[:1] if found and found[0][0] == "anime" else [q for q in found if q[0] != "anime"]


def heard_of(low: str) -> set[str]:
    return {key for pat, key, _ in THINGS if re.search(rf"\b(?:{pat})\b", low)}


def heard(text: str) -> dict:
    """What somebody's sentence asks for."""
    kind, (low, looks) = realstart.wants(text), style(text)
    text = low
    if kind:
        things = [{"word": m.group(0), "block": re.sub(r"^s\.|\(.*", "", call), "how": f"{call}: {about}"} for words, call, about in realstart.BLOCKS if (m := re.search(rf"\b(?:{words})\b", low)) and m.group(0)]
        return {"elements": [], "things": things, "styles": [], "fight": False, "crowd": 1, "real": kind}
    things, seen = [], set()
    for pat, key, how in THINGS:
        if (m := re.search(rf"\b(?:{pat})\b", low)) and key not in seen:
            seen.add(key)
            things.append({"word": m.group(0), "block": key, "how": how})
            if key == "drag_under" and "great_wave" in heard_of(low) and re.match(r"swallow|devour", m.group(0)):  # a wave that swallows somebody needs no hole in the ground
                things.pop()
            if key in ("ground_portal", "shaft"):  # "a portal in the ground" is no tear in the sky, and "beams him up" is no laser
                text = low = low.replace(m.group(0), " ")
    return {"elements": [{"name": n, "word": w} for n, w in elements.heard(low)], "things": things, "styles": looks, "fight": bool(re.search(FIGHT, low)), "crowd": crowd(low)}


def features(text: str) -> tuple[list[dict], list[dict]]:
    """The machines of Flame a sentence calls for, and the others: [{name, what, line, ...}] each."""
    low, yes, no = spoken(text).lower(), [], []
    if stuff_in(low):  # "they explode into bricks" is no explosion, and "burst into coins" no liquid
        low = re.sub(rf"\b{INTO}\b", " turn ", low)
    for pat, name, what, line, used, kinds in FEATURES:
        m = re.search(rf"\b(?:{pat})\b", low)
        (yes if m else no).append({"name": name, "word": m.group(0) if m else "", "what": what, "line": line, "used": used, "kinds": kinds})
    return yes, no


def crowd(low: str) -> int:
    """How many others the sentence speaks of: "three enemies" are three, "everybody" is five, 1 when it does not say."""
    m = re.search(r"\b(two|both|three|four|five|six|seven|eight|[2-9]|\d\d)\s+(?:\w+\s+)?(?:enem\w+|guys?|men|people|persons?|soldiers?|players?|demons?|warriors?|knights?|victims?|targets?|others)\b", low)
    n = {"two": 2, "both": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8}
    if m:
        return min(8, n.get(m.group(1)) or int(m.group(1)))
    return 5 if re.search(r"\b(?:everyone|everybody|army|crowd|horde|all (?:the |of )?(?:enemies|them|people))\b", low) else 1


def pick(text: str) -> str:
    """The element of a move whose words name none: another one for other words, always the same for the same."""
    return ("lightning", "shadow", "fire", "blood", "light")[int(stream(7, "pick", text.strip().lower()).integers(0, 5))]


ARMS = {"greatsword": "great ?swords?|big swords?|huge swords?|claymores?|broadswords?", "scythe": "scythes?|reapers?", "spear": "spears?|lances?|halberds?|tridents?", "dagger": "daggers?|knife|knives|kunai", "staff": "staffs?|staves|wands?", "katana": "swords?|katanas?|blades?|samurai|swordsm[ae]n|slash(?:es)?|demon slayer"}


VEHICLE = r"\b(?:cars?|drift\w*|burnouts?|tires?|tyres?|racing|street ?race|trucks?)\b"
PLACE = r"\b(?:fog\w*|mist\w*|god ?rays?|sun ?(?:light|beams?|rays?)|light ?(?:shafts?|rays?)|volumetric\w*|atmospher\w*|spooky|haunted|forests?)\b"
DOING = r"\b(?:attack|spell|ability|move|hit|kill\w*|sword|slash\w*|punch\w*|fight\w*|cast\w*|summon\w*|jutsu|ult(?:imate)?|explo\w*|blast|beam)\b"


def _head(id: str, title: str, ask: str, seconds: float, world: str, rest: str = "") -> list[str]:
    return [f'"""{title}. Run `flame make {id}`, then `flame look {id}` and `flame watch {id}`."""', "from flame.kit import Scene", "", f's = Scene("{id}", "{title}", {seconds}, palette="void", world="{world}"{rest},', f"          prompt={ask!r})", ""]


def _car(id: str, title: str, ask: str) -> str:
    """A car that spins its wheels, vanishes in its own smoke and leaves through it."""
    boom = bool(re.search(r"explo\w*|crash\w*|bomb|blows? up", ask.lower()))
    L = _head(id, title, ask, 8.6, "dusk-arena" if re.search(r"day|sun(?:set|ny)|dusk", ask.lower()) else "night-arena", ", caster=None") + [
        "# 1. The beats: it stands and growls, the wheels spin, smoke swallows it, it breaks out sideways and is gone. Move these and everything moves along.",
        'spin, thick, launch, away = s.mark("spin", 0.8), s.mark("thick", 2.6), s.mark("launch", 4.6), s.mark("away", 6.4)', "",
        "# 2. The car is a stand-in for the preview and never ships: the game puts its own in the place called \"car\" (nose toward -Z).",
        'car = s.stand_in_car(color="#D8261C", rolls=[(0, 0), (launch, 0.3), (8.6, 24)], spins=[(0, 0), (spin, 0.1), (8.6, 56)])',
        's.move("car", 0, [(0, (0, 0, 0)), (spin, (0, 0, 0)), (thick, (0.4, 0, -1)), (launch, (1, 0, -3)), (launch + 0.9, (-3, 0, -20), "ease-in"), (away, (-17, 0, -52), "linear"), (8.6, (-74, 0, -150), "linear")],',
        "       turn=[(0, (0, 0, 0)), (spin, (0.9, 0, 0)), (spin + 0.9, (0.9, 6, 0)), (thick + 0.6, (0.9, -8, 0)), (launch - 0.3, (1.1, 10, 0)), (launch + 0.9, (1.5, 42, 0)), (away, (0.4, 58, 0)), (away + 1.2, (0, 30, 0)), (8.6, (0, 30, 0))])   # it squats, wags its tail, slides out",
        "", "# 3. Volumetric smoke: simulated billows that shade themselves and light up in the beams that shine through them.",
        "lamps = s.headlights(0.2, 8.3, car, reach=70)", 'red = s.lamp((car["binding"], car["tail"]), (0, 0.05, 1), None, "#FF2A14", 0.9, 22, 150)   # the tail lights colour the smoke behind it',
        "s.burnout(spin, thick - spin + 0.4, car, size=11, lamps=[*lamps, red], marks=False)", "s.burnout(thick, away - thick + 1.4, car, size=18, lamps=[*lamps, red])   # now it swallows everything",
        's.smoke(0.1, spin + 0.6, (car["binding"], car["exhaust"][0]), "exhaust", 2.4)', "s.fog(0, 8.6, (0, 0, -40), density=0.10, lamps=lamps, count=40)   # a little air for the light to stand in",
        "s.shake(spin, 0.15, 1.8); s.shake(launch + 0.3, 0.5, 0.5); s.punch(launch + 0.3, 0.4, 0.3)"]
    if boom:
        L.append("s.explosion(away + 0.5, (-30, 3, -78), 26, floor=0); s.shake(away + 0.5, 1.6, 0.9)   # and it ends badly")
    L += ["", "# 4. The camera: low at the wheel, round it while the smoke grows, in front of it when it breaks out, then it is passed.",
          "s.shot(0, (11, 1.4, 13), (1.5, 2.0, 5), 44, 4)", 's.shot(thick, (17, 2.0, 7), (0, 4.2, 5), 60, 2, "ease-in-out")', "s.cut(thick + 0.02, (12, 3.2, -24), (0, 4.6, 4), 54, -4)   # from in front: two lights in a wall of smoke", 's.shot(launch + 0.55, (7, 2.0, -34), (0, 4.0, -4), 58, -2, "ease-in-out")',
          's.shot(away, (5, 1.8, -64), (-17, 3.6, -50), 64, 5, "ease-in-out")', 's.shot(8.6, (9, 4.6, -92), (-34, 7, -84), 66, 0, "ease-out")   # it goes, and the smoke it made stays', "s.save()", ""]
    return "\n".join(L)


def _place(id: str, title: str, ask: str) -> str:
    """A place one can feel the air of: fog, light that stands in it, something that passes through."""
    low = ask.lower()
    dark = bool(re.search(r"night|spooky|horror|haunt\w*|dark|scary|moon\w*|creepy", low))
    L = _head(id, title, ask, 9, "night-arena" if dark else "day-field", ", caster=(5, 0, -19)") + [
        "# 1. The light comes first. What shines gives back a lamp, and fog and smoke light up in it.",
        *(['ray = s.god_rays(0.4, 8.4, (0, 0, -30), wide=60, high=48, color="#BFD6FF", power=0.8)   # the moon through a broken roof', 'lamp = s.light_beam(1.2, 7.4, (-13, 6, -20), (0.8, -0.16, -0.55), cone=24, reach=56, color="#FFD9A0")   # somebody is looking for something'] if dark else
          ['ray = s.god_rays(0.4, 8.4, (0, 0, -30), wide=70, high=52)', 'lamp = s.god_rays(1.6, 7.2, (14, 0, -52), wide=40, high=52, count=5, motes=False)']), "",
        "# 2. The air: banks of fog that slide by, thicker on the ground.",
        f's.fog(0, 9, (0, 0, -30), (130, 7, 100), "{"#8FA3C4" if dark else "#DDE6EE"}", density=0.3, lamps=[ray, lamp])', 's.fog(0, 9, (0, 0, -60), (150, 24, 60), density=0.14, count=40, lamps=[ray, lamp])',
        "s.motes(0, 9, (0, 8, -26), 80, (60, 14, 40), rise=0.4)", "",
        's.look_of(outfit="swordsman")   # somebody small in it, or nobody can tell how big it is', 's.act([(0, "ready"), (3.4, "ready"), (4.4, "gather", "ease-in-out"), (7.5, "ready", "ease-in-out")])', "",
        "# 3. The camera drifts through it, never still, never in a hurry.", "s.shot(0, (-12, 4.2, 14), (1, 8, -30), 54, 2)", 's.shot(4.2, (-7, 3.4, 4), (3, 7, -34), 52, 0, "ease-in-out")', 's.shot(9, (0, 2.6, -5), (5, 6.5, -36), 48, -2, "ease-in-out")', "s.save()", ""]
    return "\n".join(L)


def _sky(e: str) -> list[str]:
    c = elements.AGAINST.get(e)
    return [f's.sky("{c}")   # a colour the power does not have: it stands out from it, and so do the people', ""] if c and STAGE[e] == "night-arena" else []


def _beast(id: str, title: str, ask: str, e: str, who: str, foe: str, heads: int) -> str:
    """Somebody calls a beast out of the ground, and it takes the other one."""
    pal = elements.ELEMENTS[e]["palette"]
    pal = f'"{pal}"' if isinstance(pal, str) else repr(tuple(pal))
    wet = STAGE[e] == "moonlit-sea"
    end = "swallow" if re.search(r"\b(?:swallow|devour|eat|eats|eaten)\w*", ask.lower()) else "throw" if re.search(r"\b(?:throw|toss|fling|yeet)\w*", ask.lower()) else "slam"
    L = [f'"""{title}. Run `flame make {id}`, then `flame look {id}` and `flame watch {id}`."""', "from flame.kit import Scene", "",
         f's = Scene("{id}", "{title}", 10.0, palette={pal}, world="{STAGE[e]}", caster=(-7, 0, -4),', f"          prompt={ask!r})", *(_sky(e) or [""]),
         "# 1. The beats: they call it, it breaks out of the ground behind the other one, it roars, it takes them. Move these and everything moves along.",
         'call, rise, roar, take = s.mark("call", 0.35), s.mark("rise", 1.25), s.mark("roar", 2.75), s.mark("take", 4.25)',
         "X, Y, Z = C = (6, 3, -30)   # where the other one stands", f'power = s.element("{e}")   # knows how to cut, hit, charge, throw, trail and finish in its own moving art', "",
         "# 2. People act. The one it comes for hears it, turns round, looks up and goes back a step.",
         f's.look_of(outfit="{who}", accent=power.pal.main)   # or ' + ", ".join(k for k in OUTFITS if k != who) + '; shirt=, pants=, face= change a part',
         f's.victim("target", C, pose="ready", outfit="{foe}", floats=0)',
         's.move("target", 0, [(0, (0, 0, 0)), (roar + 0.35, (0, 0, 0)), (roar + 0.75, (0, 0, 1.6), "ease-out"), (roar + 0.95, (0, 0, 1.6)), (roar + 1.25, (0, 0, 2.8), "ease-out")], turn=[(0, (0, 0, 0)), (rise + 0.35, (0, 0, 0)), (rise + 0.75, (0, 165, 0), "ease-in-out")])',
         's.react("target", [(0, "ready"), (rise + 0.1, "flinch", "expo-out"), (rise + 0.75, "ready", "ease-in-out"), (rise + 1.2, "lean-back", "ease-in-out"), (roar + 0.1, "guard", "expo-out"), (roar + 0.95, "lean-back", "ease-in-out"), (take - 0.3, "guard", "back-out")])', "",
         "# 3. The call: a seal under them, the power runs up their arms, and the ground breaks open behind the other one.",
         "s.portrait(0, rise - 0.3, power=1.3)   # light for their face: the film opens on it", "s.seal(call, 2.2, (-7, 0.1, -4), 22)", 'power.charge(call, 1.0, "caster", 0.7)', *([] if e != "shadow" else ['s.dark_matter(call, rise + 0.9 - call, (-7, 0, 9), "hydra", 24, power.pal, toward=C)   # his own shadow rears up behind him, with a real body']), *([] if wet else ["s.void(rise - 0.25, 2.2, (X - 1, 0.05, Z - 28), 46, power.pal, close=0.3)"]), "s.shake(rise - 0.3, 0.7, 0.6)",
         f's.heads = heads = s.hydra("beast", rise, 9.9 - rise, (X - 1, 0, Z - 32), heads={heads}, height=54, face=C, colors={"None" if wet else "power.pal"})   # one head is a serpent, five are a nightmare'.replace("s.heads = ", ""),
         "s.roar(heads, roar)", "",
         f"# 4. It takes them: low over the ground, jaws wide, up into the air. They push against its teeth, it shuts, and it ends in a {end}. then= can be slam, throw or swallow.",
         f'end, place = s.bite(heads[{heads // 2}], "target", take, hold=1.15, then="{end}", element=power)']
    L.append('s.act([(0, "ready"), (call, "gather", "back-out"), (rise - 0.1, "raise", "ease-in-out"), (rise + 0.1, "both-up", "back-out"), (roar - 0.1, "spread", "ease-in-out"), (take - 0.35, "raise", "ease-in-out"), (take, "point", "expo-out"), (take + 1.05, "call"), (take + 1.17, "clench", "back-out"), (end - 0.3, "raise", "ease-in-out"), (end, "slam", "expo-out"), (end + 1.0, "slam"), (end + 1.55, "turn-away", "ease-in-out"), (9.8, "turn-away")])')
    if end == "slam":
        L.append("power.finish(end, (place[0], 2, place[2]), 34, cuts=False)   # everything at once, where it beats them into the ground")
    elif end == "swallow":
        L += ['s.left_behind("target", end - 0.4)   # something of theirs falls out of its mouth and lies there', "s.roar(heads, end + 0.75, 0.8)"]
    L += ["", "# 5. The camera: their face, the empty dark behind the other one, up along the beast, into its teeth, and a last look at what is left.",
          "s.shot(0, (-3.6, 1.8, -13), (-7.0, 5.2, -4), 50, 5)", 's.shot(rise - 0.32, (-4.4, 2.2, -11.6), (-7.0, 5.4, -4), 44, 1, "ease-in-out")',
          "s.cut(rise - 0.30, (X + 3.4, 1.5, Z + 12.5), (X - 1.0, 7, Z - 8), 62, -4)   # past them into the dark it comes out of", 's.shot(rise + 0.45, (X + 3.6, 1.3, Z + 14.0), (X - 1.4, 13, Z - 14), 68, 1, "ease-out")', 's.shot(roar - 0.27, (X + 2.8, 1.2, Z + 15.5), (X - 1.4, 17, Z - 16), 72, 3, "ease-in-out")',
          "s.cut(roar - 0.25, (-3.0, 2.4, 9), (1.5, 17, -46), 62, -4)   # the widest picture: who called it, who it is for, and how big it is", 's.shot(take - 0.52, (-1.8, 2.8, 5), (2.0, 16, -46), 58, 2, "ease-in-out")',
          f"seen = s.bite_shot(heads[{heads // 2}], lead=0.5)"]
    if end == "slam":
        L += ['s.shot(seen + 0.22, (X + 6, 2.6, Z + 24), (X, 7, Z - 4), 62, -2, "expo-out")   # the burst throws us back', "s.cut(seen + 0.24, (-2.5, 2.4, 9), (2.5, 13, -36), 62, 4)", 's.shot(seen + 0.95, (-3, 3.0, 10.5), (2, 12, -36), 60, 0, "ease-out")', 's.beaten_shot(seen + 0.97, "target", until=seen + 1.75)' if e != "ice" else "s.last_look(seen + 0.97, (X, 0, Z), 34, until=seen + 1.75)   # from above: near the ground the ice stands in the way", "s.last_face(seen + 1.77, (X, 0, Z))"]
    elif end == "throw":
        L += ['seen = s.beaten_shot(seen, "target")', "s.last_face(seen, (X, 0, Z))"]
    else:
        L += ["s.cut(seen + 0.02, (-2.5, 2.4, 9), (1.5, 15, -44), 62, 4)", 's.shot(end + 1.7, (-2, 2.6, 6.5), (1.5, 14, -44), 58, 0, "ease-in-out")', "s.last_face(end + 1.72, (X, 0, Z - 20))"]
    return "\n".join(L + ["s.save()", ""])


KEEPER = r"\b(?:dragons?|wyverns?|drakes?|guardians?|beasts?|monsters?|boss(?:es)?)\b"
THEFT = r"\b(?:steal\w*|stole\w*|thie(?:f|ves)|robs?|robb\w*|burglar\w*|loot\w*|snatch\w*|takes?|grabs?)\b"
TREASURE = [("egg", "eggs?"), ("chest", "chests?|treasures?|loot"), ("gold", "gold|coins?"), ("gem", "gems?|crystals?|diamonds?|rub(?:y|ies)|jewels?")]
AWAKE = r"\b(?:wak\w*|woke\w*|awak\w*|sleep\w*|asleep|roar\w*|guard\w*)\b"


def _keeper(id: str, title: str, ask: str, e: str, who: str) -> str:
    """The beast that keeps something: somebody sneaks up and takes it, an eye opens, it rises, roars, comes after them and burns them; then it takes its treasure home."""
    low = spoken(ask).lower()
    thing = next((k for k, w in TREASURE if re.search(rf"\b(?:{w})\b", low)), None)
    theft = bool(thing or re.search(THEFT, low))
    thing = thing or "egg"
    words = next((m[0] for k, w in TREASURE if k == thing for m in [re.search(rf"\b(?:(?:dragon|golden?|magic|giant|royal|legendary|rare)\w*(?:'s)? )?(?:{w})\b", low)] if m), thing).replace("'s", "")
    if words.split()[-1].rstrip("s") != thing:  # "treasure" is a chest
        words = thing
    pal = elements.ELEMENTS[e]["palette"]
    pal = f'"{pal}"' if isinstance(pal, str) else repr(tuple(pal))
    skin = {"fire": ("#7E1016", "#F2BF40"), "ice": ("#3C8FD8", "#E8F6FF"), "shadow": ("#4A2A78", "#C8A0FF"), "poison": ("#3E9A34", "#E4F06A"), "lightning": ("#3A56C8", "#FFE46A"), "water": ("#1F7FA8", "#BFF0E8"), "blood": ("#8E0F1C", "#F0C0A8"), "light": ("#F0D890", "#FFFFFF")}.get(e, ("#7E1016", "#F2BF40"))
    L = [f'"""{title}. Run `flame make {id}`, then `flame look {id}` and `flame watch {id}`."""', "from flame.kit import Scene", "",
         f's = Scene("{id}", "{title}", 13.4, palette={pal}, world="day-field", caster=None,', f"          prompt={ask!r})", "",
         "# 1. The beats. Move these and everything moves along.",
         'grab, eye, roar, hit, ash, home = s.mark("grab", 1.55), s.mark("eye", 2.35), s.mark("roar", 4.35), s.mark("hit", 7.4), s.mark("ash", 10.3), s.mark("home", 11.0)',
         "burst = hit + 0.46   # the fire has them; now it goes up", f'power = s.element("{e}")', "",
         "# 2. Who is there. Things of the buyer's own game come first: `flame game <place file>` reads their map, and s.treasure and s.theirs then show their own models.",
         f'nest = s.treasure("{words}", (0, 0, -20))   # their own model when the map has one with that name' if theft else 's.point("nest", (0, 0, -20))',
         *(["s.their_map(nest, (0, 0, -20), clear=48)   # what stands round it in their map"] if theft else []),
         f's.victim("thief", (-10, 3, -3), pose="ready", floats=0, outfit="{who}")   # dress them like the players of this game: outfit=, shirt=, color=, hair=',
         f'd = s.dragon("dragon", (0, 0, -20), (0, 0, 30), color="{skin[0]}", belly="{skin[1]}")   # blocks with studs in a voxel game, scales in every other; height= makes it smaller', "",
         "# 3. The story, one line for each deed.", "d.asleep(0, eye)"]
    if theft:
        L += ['s.steals("thief", nest, grab)', 's.carries("thief", nest, eye + 0.15, (0.8, 0, -5.5), 1.25)', "up = d.wake(eye)   # an eye, then the whole beast behind them", 's.caught("thief", nest, 3.75, d.at("head", (0, 0, 8), roar), roar=roar)']
    else:
        L += ['s.flees("thief", 0.2, (0.8, 0, -5.5), 1.6)   # somebody comes too near', "up = d.wake(eye)   # an eye, then the whole beast before them"]
    L += ["d.roar(roar, 1.2)", 's.flees("thief", roar + 0.8, (4.2, 0, 21.5), hit - roar - 0.8)', 'd.walk(roar + 1.25, "thief", 2, 0.75)', 'd.fire(hit, "thief", 1.15)', 's.burnt("thief", hit, ash, burst, deep=2.8)   # they stand in the crater, black, and look about',
          'B = s.place("thief", hit)', "s.dim(hit - 0.55, 0.3, 0.4, 0.1, 0.04)", "s.ink_frame(burst - 0.02, B, 0.10)", "s.explosion(burst - 0.01, (B[0], 2, B[2]), 30, 1.2, power.pal, floor=0)",
          "s.ring(burst + 0.08, (B[0], 0.4, B[2]), 64, 0.55)", 's.crater_pit(burst, (B[0], 0, B[2]), 24, depth=3.0, palette=power.pal, glow=0.12)', 's.debris(burst, (B[0], 0.5, B[2]), 70, (0.4, 2.4), (30, 78), 0.8, 62, (1.3, 2.1), radius=5)',
          "s.shake(burst, 2.0, 0.9)", "s.punch(burst + 0.02, 0.9, 0.3)", "s.embers(burst + 0.4, 5.0, (B[0], 0.5, B[2]), 40, (26, 1, 26), 0.5)", 'd.sniff(ash - 1.32, (B[0], 1, B[2]))   # it blows once, and they fall to ash', "d.lie_down(home)"]
    if theft:
        L += ["s.glow(grab + 0.05, 0.5, (nest, (0, 3, 0)), 13, power.pal.main, 0.6, 0.45, behind=3)   # it answers the hand that takes it",
              's.glow(0, eye + 0.1, (nest, (0, 3, 0)), 12, "#FFE9A0", 1.1, 0.7, behind=2.6)   # what is precious shines, and stands out from the beast behind it']
    L += ["", "# 4. The camera: what they see, what they do not see yet, then how large it is.",
          "s.shot(0, (-23, 7, 2), (2, 5.0, -8), 50, -2)          # it sleeps, and somebody tiptoes past its nose", 's.shot(0.80, (-21, 6.4, 1), (2, 5.0, -9), 47, 1, "ease-in-out")']
    if theft:
        L += ["s.cut(0.82, (-6.2, 4.4, -25.5), (0.6, 4.6, -10), 56, 2)     # over the treasure: their face, and the sleeping head behind them", 's.shot(grab - 0.10, (-5.2, 3.8, -25.2), (0.8, 4.8, -10), 54, 0, "ease-in-out")', "s.cut(grab - 0.08, (-9.6, 3.6, -21.5), (0.2, 4.2, -17.6), 48, -3)",
              's.shot(eye - 0.02, (-9.2, 2.6, -21.8), (0.4, 6.4, -16.8), 52, 2, "ease-in-out")']
    L += ["d.eye_shot(eye, eye + 0.72)", "s.cut(eye + 0.74, (-2.6, 2.4, 3.5), (1.0, 5.6, -13), 54, 0)   # low before them: it rises behind their back", 's.shot(roar - 0.06, (-5.6, 1.7, 7.4), (2.4, 10.4, -12), 62, 5, "ease-in-out")',
          "s.cut(roar - 0.04, (-11.5, 1.8, 14), (1.0, 19, -30), 74, -3)", 's.shot(roar + 0.95, (-9.5, 1.7, 11.5), (1.0, 18.5, -30), 72, 4, "ease-in-out")', "s.cut(roar + 0.98, (0.0, 1.9, 16.0), (1.6, 10.5, -10), 72, 2)    # they run at us, it comes after them",
          's.shot(hit - 0.62, (1.2, 1.5, 29), (3.0, 13.5, 0), 66, -3, "ease-in-out")', 's.shot(hit - 0.32, (1.5, 1.6, 33), (3.4, 13.0, 2), 60, -5, "ease-in")', "s.cut(hit - 0.30, (-10.2, 2.8, 25.0), (2.2, 5.4, 15.5), 56, -4)", 's.shot(burst + 0.07, (-9.0, 2.6, 28.5), (3.4, 4.8, 21), 52, -1, "ease-out")',
          "s.cut(burst + 0.09, (-37, 3.6, 21), (1, 14, 5), 68, 4)", 's.shot(burst + 1.2, (-32, 5, 24), (1, 13, 6), 62, -1, "ease-out")', "s.cut(burst + 1.22, (-3.5, 5.0, 35), (3.0, 4.2, 18.5), 50, 2)    # face to face with what is left", 's.shot(home - 0.02, (-2.2, 5.0, 37), (2.1, 3.8, 18), 50, 0, "ease-out")',
          "s.cut(home, (-24, 6.0, 9), (0, 9.5, -14), 58, 0)", 's.shot(13.35, (-14, 4.8, 4), (1.6, 6.4, -7.5), 48, 0, "ease-in-out")   # home again, one eye on you']
    if theft:
        L.append("s.move(nest, home, [(0, (0, 0, 0))]) if False else None")
    L += ["s.save()", ""]
    return "\n".join(x for x in L if "if False" not in x)


HOLDER = [*TREASURE[:2], ("crate", "crates?|(?:loot|mystery|gift|lucky) ?box(?:es)?|box(?:es)?|capsules?|presents?|gifts?|packs?")]
OPENING = r"\b(?:drops? (?:from|out)|hatch\w*|open\w*|unbox\w*|unlock\w*|reveal\w*|gacha|roll(?:s|ed|ing)?|cracks? open|comes? out)\b"
SOMEBODY = r"him|her|them|they|he|she|people|person|some(?:one|body)|players?|enem(?:y|ies)|guys?|man|woman|bod(?:y|ies)|victims?|targets?|opponents?|kill\w*"
HARM = r"\b(?:attack\w*|kill\w*|destroy\w*|damage\w*|enem(?:y|ies)|steal\w*|thie(?:f|ves)|explo\w*|punch\w*|slash\w*|jutsu|cursed|slic\w*|cuts?|kick\w*|shoot\w*|beams?|blasts?|strik\w*|slam\w*|crush\w*|fights?|fighting|blood\w*|demons?|behind (?:him|her|them))\b"
YOUNG = {"fire": ("#E2452A", "#FFD98A"), "ice": ("#5CB8F0", "#F0FAFF"), "shadow": ("#5A3A94", "#D8B8FF"), "poison": ("#5CC04A", "#F0F6A0"), "lightning": ("#4A6AE0", "#FFE46A"), "water": ("#2FA0C8", "#D8FFF4"), "light": ("#FFF0C0", "#FFFFFF"), "blood": ("#C0202E", "#FFD8C0"), "wind": ("#8FDCC0", "#FFFFFF"), "blossom": ("#F48AB8", "#FFF0F6")}


def _reveal(id: str, title: str, ask: str, e: str | None) -> str:
    """Something wonderful comes out of an egg, a chest or a crate: it knocks, light leaks out, a hush, it opens; a small beast or a prize stands in the light and everybody round it jumps."""
    from .heist import prize_in
    from .reveal import RARITY, rarity
    low = spoken(ask).lower()
    held = next((k for k, w in HOLDER if re.search(rf"\b(?:{w})\b", low)), "egg")
    rare = rarity(ask)
    pal = RARITY[rare] if rare else {"egg": "#FFB21A"}.get(held, "#FFB21A") if not e else None
    pal = f'"{pal}"' if pal else repr(elements.ELEMENTS[e]["palette"])
    egg = held == "egg"
    words = next((m[0] for k, w in HOLDER if k == held for m in [re.search(rf"\b(?:(?:dragon|golden?|magic|giant|royal|legendary|mythic(?:al)?|epic|rare|common|fire|ice)\w*(?:'s)? )?(?:{w})\b", low)] if m), held).replace("'s", "")
    if egg and "egg" not in words:
        words = "egg"
    prize = prize_in(low)
    skin = YOUNG.get(e or "fire", YOUNG["fire"])
    L = [f'"""{title}. Run `flame make {id}`, then `flame look {id}` and `flame watch {id}`."""', "from flame.kit import Scene", "",
         f's = Scene("{id}", "{title}", 10.0, palette={pal}, world="day-field", caster=None,   # one colour = how rare it is: s.palette of a common, rare, epic, legendary one, see flame.reveal.RARITY', f"          prompt={ask!r})", "",
         "# 1. The beats: it knocks, each time sooner and harder, light leaks out, a hush, it opens, everybody jumps. Move these and everything moves along.",
         'knock, crack, hush, hatch, roar = s.mark("knock", 0.85), s.mark("crack", 2.75), s.mark("hush", 3.75), s.mark("hatch", 4.35), s.mark("roar", 6.55)', "E = (0, 0, -20)   # where it stands", "",
         "# 2. Who is there. Things of the buyer's own game come first: `flame game <place file>` reads their map, and s.treasure and s.theirs then show their own models.",
         f'egg = s.treasure("{words if egg or held != "crate" else "chest"}", E)   # their own model when the map has one with that name; s.theirs("TheirModel", E) for any other',
         "s.their_map(egg, E, clear=13)   # what stands round it in their map", "fans = s.crowd(egg, 6, 12)   # players of this game who stand round it: outfits=(...) dresses them", "",
         "# 3. The story, one line for each deed.",
         "s.glow(0, hatch, (egg, (0, 2.4, 0)), 12, s.pal.main, 0.5, 0.5, behind=3)   # what is precious shines", "s.embers(0, hatch, E, 16, (9, 1, 9), 0.2, [s.pal.main, s.pal.hot])",
         "s.rattles(egg, (knock, knock + 0.95, knock + 1.6, crack, crack + 0.36, crack + 0.66))", "s.leans_in(fans, knock + 1.0)",
         "s.light_ribbons(crack - 0.2, hatch - crack + 0.15, (egg, (0, 0, 0)), 4.5, 6, 7, into=0.8)   # light winds round it, tighter and tighter", "s.pull(hush, hatch - hush, (egg, (0, 2.4, 0)), 26, 120)", "s.dim(hush, hatch - hush, 0.7, 0.12, 0.02)"]
    if egg:
        L += ["s.hatches(egg, hatch, since=crack)   # the shell burns in its cracks and flies apart, a pillar of light", "s.gasp(fans, hatch)",
              f'd = s.dragon("pet", E, (0, 0, 10), baby=True, at=hatch, color="{skin[0]}", belly="{skin[1]}")   # small, big head, stubby wings. Another pet? their own model: pet = s.theirs("TheirPet", E), then s.rises(pet, hatch, up=0.4)',
              "d.born(hatch + 0.10)   # it shakes itself, looks about, throws its wings open", "s.shell_cap(d, egg, hatch, roar + 0.12)   # a piece of the shell on its head, until it roars it off", "d.roar(roar, 0.9)   # its first roar, as large as it can", 'd.pose(roar + 1.35, "proud").pose(roar + 1.9, "proud").pose(roar + 2.25, "tilt", "back-out")   # and it puts its head on one side']
    else:
        L += ["s.opens(egg, hatch)", "s.gasp(fans, hatch)", f'prize = s.treasure("{prize}", (E[0], E[1] + 1.2, E[2]), name="prize")   # better: s.theirs("TheirSword", ...) for the thing they really win', "s.rises(prize, hatch + 0.12, 6.0)   # it comes up into the light and turns before a halo of rays"]
    L += ["s.halo(roar + 0.05, 9.9 - roar, (E[0], 4.6, E[2] - 4), 17)" if egg else "s.star(roar, (prize, (0, 1, 0)), 16, 0.4)", "s.confetti(roar + 0.1, (E[0], 2, E[2] - 2), 80)", "s.cheers(fans, roar + 0.35, 2.6)", "s.ring(roar + 0.1, (E[0], 0.2, E[2]), 40, 0.6)", "",
          "# 4. The camera: small and quiet, closer with every knock, then as wide as the light is high, then face to face.",
          "s.shot(0, (-10.5, 3.4, -1), (0.4, 3.0, -20), 50, -2)", 's.shot(knock + 0.90, (-8.0, 3.0, -5), (0.2, 2.8, -20), 46, 0, "ease-in-out")',
          "s.cut(knock + 0.92, (4.6, 2.2, -11.5), (0, 2.6, -20), 44, 3)   # its face", 's.shot(crack - 0.06, (3.6, 2.4, -12.4), (0, 2.7, -20), 38, 1, "ease-in-out")',
          "s.cut(crack - 0.04, (-5.4, 1.2, -11.6), (0, 3.0, -20), 46, -5)   # low, light in the cracks", 's.shot(hatch - 0.02, (-3.4, 1.4, -13.6), (0, 2.7, -20), 36, -2, "ease-in")',
          "s.cut(hatch, (13, 2.0, 7), (0, 13, -22), 70, 4)   # the biggest picture of all: the pillar and everybody small round it", 's.shot(hatch + 0.80, (11, 2.2, 4), (0, 9.5, -21), 64, 1, "ease-out")']
    L += (["s.cut(hatch + 0.82, (5.4, 2.6, -9.0), (0.2, 3.3, -19), 48, 2)   # who came out", 's.shot(roar - 0.10, (2.0, 2.2, -8.0), (0, 3.6, -19), 46, -1, "ease-in-out")', "s.cut(roar - 0.08, (-5.6, 1.2, -9.0), (0, 4.6, -19.5), 58, -5)   # its roar, from below",
           's.shot(roar + 0.95, (-4.6, 1.2, -7.4), (0, 4.8, -19.5), 58, -2, "ease-out")'] if egg else
          ["s.cut(hatch + 0.82, (3.4, 5.0, -8.0), (0, 7.6, -20), 48, 2)   # what it is", 's.shot(roar + 0.4, (-2.0, 5.4, -7.0), (0, 7.8, -20), 44, -1, "ease-in-out")'])
    L += [f's.cut(roar + {0.97 if egg else 0.42}, (-9.5, 4.0, -1.5), (0.4, {4.4 if egg else 5.6}, -20), 54, -3)   # all of them', f's.shot(9.95, (-5.5, 3.6, -4.5), (0.2, {3.8 if egg else 6.2}, -20), 46, 0, "ease-in-out")', "s.save()", ""]
    return "\n".join(L)


# What a game does for a player and to nobody: (kind, their words, its colour, what is written in light over them)
GIFTS = [("heal", r"heal\w*|regen\w*|cure\w*|bless\w*|buffs?|reviv\w*", "#4FE07A", None), ("teleport", r"teleport\w*|warp\w*|blink", "#5AC8FF", None), ("spawn", r"spawn\w*|respawn\w*|joins?|log ?in|enters? the game", "#5AC8FF", None),
         ("change", r"transform\w*|goes super|super (?:form|mode)|powers? ?up|power(?:ing)? up|awaken\w*|evolv\w*|evolution|(?:second|final|new) form", "#FFC02E", None),
         ("level", r"level(?:s|ed|ing)?[- ]?up|levelup|new level", "#FFC02E", "LEVEL UP"), ("level", r"rank(?:s|ed|ing)?[- ]?up|promot\w*|prestige", "#FFC02E", "RANK UP"), ("level", r"rebirths?|reborn", "#FF5AD8", "REBIRTH"),
         ("level", r"wins?|winner|won|victory|champion|first place|trophy", "#FFC02E", "WINNER"), ("level", r"achievements?|quest (?:done|complete\w*)|mission (?:done|complete\w*)|celebrat\w*|congrat\w*|birthday", "#FFC02E", "YES!"),
         ("prize", r"(?:picks? ?up|pickup|collect\w*|coins?|rewards?|prizes?|drops?|loot|catch|caught|unlock\w*|rare|legendary|mythic\w*)", "#FFC02E", None)]


def _gift(id: str, title: str, ask: str, kind: str, color: str, words: str | None, e: str | None) -> str:
    """Something good happens to a player: a level, a win, a healing, a new form, an arrival, a prize. Light gathers round them, a hush, it breaks out; everybody near sees it."""
    from .heist import prize_in
    from .reveal import RARITY, rarity
    if kind == "prize" and rarity(ask):
        color = RARITY[rarity(ask)]
    pal = repr(elements.ELEMENTS[e]["palette"]) if e and kind != "heal" else f'"{color}"'
    L = [f'"""{title}. Run `flame make {id}`, then `flame look {id}` and `flame watch {id}`."""', "from flame.kit import Scene", "",
         f's = Scene("{id}", "{title}", 8.4, palette={pal}, world="day-field", caster=None,', f"          prompt={ask!r})", "",
         "# 1. The beats: something begins, it grows, a hush, it breaks out, one last look. Move these and everything moves along.",
         'go, grow, hush, hit, show = s.mark("go", 0.4), s.mark("grow", 1.3), s.mark("hush", 2.95), s.mark("hit", 3.5), s.mark("show", 4.5)', "P = (0, 0, -20)   # the ground under them", "",
         "# 2. Who is there. `flame game <place file>` reads the buyer's place: its style, its ground, its people and models.", "s.their_map()   # their own map round it, when it is known",
         's.victim("player", (0, 3, -20), pose="ready", floats=0, outfit="street")   # dress them like the players of this game: outfit=, shirt=, color=, hair=', f"fans = s.crowd((0, 0, -20), {6 if words else 4}, 13)   # others who see it", "", "# 3. What happens."]
    party = re.search(BRIGHT, ask.lower()) or re.search(r"\b(?:celebrat\w*|congrat\w*|birthday|part(?:y|ies)|confetti)\b", ask.lower())
    burst = ["s.star(hit, (0, 4, -20), 30, 0.35)", "s.flash(hit, 0.10, 0.5)", "for i in range(2):", "    s.ring(hit + 0.08 * i, (0, 0.2, -20), 30 + 22 * i, 0.6)", "s.sparks(hit, (0, 4, -20), 70, (24, 80), (0.5, 1.2), 0.22, [\"#FFFFFF\", s.pal.hot, s.pal.main], 30)",
             "s.light(hit, 2.4, (0, 5, -20), 10, 60, s.pal.main, [[0, 0], [0.04, 13], [0.7, 6], [2.4, 0]])"]
    if kind == "prize":
        L = [q.replace('"player", (0, 3, -20)', '"player", (-5.6, 3, -15.5)') for q in L]
    if kind == "level":
        L += ['s.light_ribbons(go, hit - go, "player", 5.0, 8, 8, into=0.85)   # light winds round them, tighter and tighter', "s.embers(go, hit - go, P, 40, (9, 1, 9), 0.24, [s.pal.main, s.pal.hot], rise=9)", 's.glow(grow, hit - grow, "player", 15, s.pal.main, 0.8, 0.5, behind=3)',
              's.react("player", [(0, "ready"), (go + 0.25, "guard", "back-out", "wide"), (grow, "reach-up", "ease-in-out", "wide"), (hush, "spread", "ease-in-out", "closed"), (hit - 0.05, "clench", "ease-in", "closed"), (hit + 0.10, "both-up", "expo-out", "shout"), (hit + 1.0, "both-up", "smooth", "shout"), (hit + 1.24, "low", "ease-in", "grin"), (hit + 1.7, "low", "smooth", "grin"), (hit + 2.2, "stand-tall", "back-out", "grin")])',
              's.move("player", grow, [(0, (0, 0, 0)), (hush - grow, (0, 3.2, 0), "ease-in-out"), (hit - grow, (0, 2.8, 0)), (hit - grow + 0.18, (0, 5.4, 0), "expo-out"), (hit - grow + 0.95, (0, 5.0, 0), "ease-in-out"), (hit - grow + 1.24, (0, 0, 0), "ease-in")], hover={})   # it lifts them off the ground, and lets them down again',
              "s.pull(hush, hit - hush, (0, 6, -20), 28, 130)", "s.dim(hush, hit - hush, 0.7, 0.12, 0.02)", *burst, "s.pillar(hit, 1.5, (0, 0, -23.5), 8, 80)   # seen from the other side of the map", "s.halo(hit + 0.15, 4.6, (0, 6.5, -24), 15)",
              *([f's.letters(hit + 0.22, 4.4, (0, 12.6, -17), "{words}", 3.0)   # solid letters over their head: they asked for words'] if words else []), *(["s.confetti(hit + 0.05, (0, 5, -20), 80)"] if party else ["s.floaters(grow, hit - grow + 0.4, P, 9, 8, 30)   # stones let go of the ground", "s.veins(grow, hit - grow + 1.2, P, 34)", "s.crater_pit(hit, P, 17, depth=2.0, palette=s.pal, glow=0.3)", "s.debris(hit, P, 40, (0.3, 1.6), (24, 64), 0.8, 62, (1.0, 1.8), radius=5)", "s.aura(hit, 8.2 - hit, (0, 0, -21.5), 13, power=0.6)"]),
              "s.dust(hit + 1.24, P, 12, 10)", "s.shake(hit, 1.0, 0.5)", "s.punch(hit + 0.01, 0.6, 0.3)", "s.leans_in(fans, grow)", "s.gasp(fans, hit)", "s.cheers(fans, show + 0.2, 2.8)"]
    elif kind == "heal":
        L += ['s.react("player", [(0, "kneel"), (grow, "kneel", "smooth", "closed"), (hush, "kneel", "smooth", "wide"), (hit, "gather", "ease-in-out", "wide"), (hit + 0.5, "spread", "back-out", "closed"), (show + 1.0, "stand-tall", "ease-in-out", "grin")])   # they are down, and it lifts them to their feet',
              "s.god_rays(go, 7.4, P, 16, 40, color=s.pal.hot)   # a soft light finds them", 's.light_ribbons(go + 0.3, hit - go + 0.6, "player", 4.0, 6, 7, into=0.3)', "s.helix(grow, 3.4, P, 4.2, 13, 2.4, power=1.2)", "s.whirlpool(go + 0.2, 6.2, P, 15)   # it turns slowly round their feet",
              "s.embers(go, 7.4, P, 46, (9, 1, 9), 0.26, [s.pal.main, s.pal.hot, \"#FFFFFF\"], rise=7)", 's.glow(hit, 3.2, "player", 17, s.pal.main, 0.9, 0.5, behind=3)', "s.star(hit, (0, 4.5, -20), 20, 0.5)", "s.ring(hit, (0, 0.2, -20), 34, 0.8)", "s.ring(hit + 0.22, (0, 0.2, -20), 22, 0.8)",
              "s.sparks(hit, (0, 3, -20), 50, (8, 26), (0.8, 1.6), 0.22, [\"#FFFFFF\", s.pal.hot, s.pal.main], -10)   # they rise, nothing falls: it is gentle", "s.leans_in(fans, grow)", "s.cheers(fans, show + 0.6, 2.4)"]
    elif kind == "change":
        L += ['s.react("player", [(0, "ready"), (go + 0.3, "clench", "back-out", "angry"), (grow, "gather", "ease-in-out", "angry"), (hush, "low", "ease-in-out", "closed"), (hit, "lean-back", "expo-out", "shout"), (show, "lean-back", "smooth", "shout"), (show + 0.5, "stand-tall", "back-out", "angry")])',
              's.aura(go + 0.3, hush - go - 0.3, P, 8)   # it leaks out of them', "s.floaters(grow, hit - grow + 0.3, P, 9, 8, 34)   # stones let go of the ground", "s.veins(grow, hit - grow, P, 26)", "s.pull(hush, hit - hush, (0, 4, -20), 34, 150)", "s.dim(hush, hit - hush, 0.8, 0.10, 0.02)", *burst,
              "s.aura(hit, 8.2 - hit, P, 15, power=1.3)   # and now all of it", "s.pillar(hit, 1.2, P, 12, 90)", "s.crater_pit(hit, P, 17, depth=2.0, palette=s.pal, glow=0.2)", "s.debris(hit, P, 50, (0.3, 1.8), (26, 70), 0.8, 62, (1.0, 1.8), radius=5)", "s.shake(hit, 1.7, 0.9)", "s.punch(hit + 0.01, 0.9, 0.3)", "s.leans_in(fans, grow)", "s.gasp(fans, hit)"]
    elif kind in ("spawn", "teleport"):
        there = "(0, 3, -20)"
        if kind == "teleport":
            L += ['s.victim("gone", (-15, 3, -20), pose="ready", floats=0, outfit="street")   # the same person: here before, there after', 's.react("gone", [(0, "ready"), (go + 0.3, "gather", "back-out", "focus"), (grow, "spread", "ease-in-out", "closed")])', 's.light_ribbons(go, grow - go + 0.3, "gone", 3.6, 5, 7, into=0.9)', 's.dissolve(grow + 0.2, "gone", 1.3, power=1.2)', "s.star(grow + 0.2, (-15, 4, -20), 18, 0.3)", "s.ring(grow + 0.2, (-15, 0.2, -20), 24, 0.5)"]
        L += [f's.assemble(hit - 1.35, "player", 1.35, "galaxy", power=1.2)   # they come together out of light at {there}, whole on the hit', "s.whirlpool(hit - 1.7, 3.0, P, 18)", *burst, "s.pillar(hit - 0.05, 1.3, P, 9, 70)", "s.embers(hit, 3.4, P, 40, (9, 1, 9), 0.24, [s.pal.main, s.pal.hot], rise=8)",
              's.react("player", [(0, "low"), (hit + 0.35, "low", "smooth", "focus"), (show, "stand-tall", "back-out", "grin")])', "s.shake(hit, 0.8, 0.4)", "s.punch(hit + 0.01, 0.5, 0.3)", "s.gasp(fans, hit)"]
    else:
        L += ['prize = s.treasure("' + prize_in(ask) + '", (0, 0.5, -20), 0.8, name="prize")   # better: s.theirs("TheirThing", (0, 0.5, -20), id="prize"), the thing they really get', 's.react("player", [(0, "ready"), (go + 0.3, "guard", "back-out", "wide"), (hush, "reach-up", "ease-in-out", "wide"), (hit + 0.1, "both-up", "expo-out", "shout"), (show + 0.6, "stand-tall", "ease-in-out", "grin")])',
              "s.glow(go, hit - go, (0, 1, -20), 14, s.pal.main, 0.8, 0.6)   # light in the ground, before anything is there", "s.whirlpool(go, hit - go + 0.6, P, 12)", "s.embers(go, hit - go, P, 40, (6, 1, 6), 0.22, [s.pal.main, s.pal.hot], rise=8)", "s.pull(hush, hit - hush, (0, 3, -20), 24, 120)", "s.dim(hush, hit - hush, 0.7, 0.12, 0.02)",
              *burst, "s.pillar(hit, 1.4, (0, 0, -23.5), 7, 70)", "s.rises(prize, hit + 0.05, 4.6)   # it comes up into the light and turns before a halo of rays", *(["s.confetti(hit + 0.05, (0, 3, -20), 70)"] if party else ["s.sparks(hit + 0.05, (0, 2, -20), 60, (10, 34), (0.8, 1.6), 0.26, [\"#FFFFFF\", s.pal.hot, s.pal.main], 18)"]), "s.shake(hit, 0.8, 0.4)", "s.punch(hit + 0.01, 0.5, 0.3)", "s.leans_in(fans, grow)", "s.gasp(fans, hit)", "s.cheers(fans, show + 0.2, 2.8)"]
    high = {"level": 6.2, "prize": 5.0}.get(kind, 4.2)
    L += ["", "# 4. The camera: small and near, nearer, then as wide as the light is high, then face to face."]
    L += (["s.shot(0, (-26, 3.2, -4), (-13, 3.2, -20), 52, -2)   # where they are", 's.shot(grow + 0.55, (-23, 3.0, -7), (-14, 3.6, -20), 46, 1, "ease-in-out")', "s.cut(hit - 1.40, (7.5, 1.8, -8), (0, 3.2, -20), 50, -3)   # where they will be"] if kind == "teleport" else
          ["s.shot(0, (-10, 3.6, -3), (0, 3.4, -20), 50, -2)", 's.shot(grow - 0.06, (-7.5, 3.2, -6.5), (0, 3.6, -20), 46, 0, "ease-in-out")', "s.cut(grow - 0.04, (7.0, 1.7, -6.5), (-2.4, 3.3, -18), 52, 4)   # they see the light begin" if kind == "prize" else f"s.cut(grow - 0.04, (5.4, 1.6, -9.5), (0, {high - 0.8:.1f}, -20), 50, 4)   # low before them"])
    L += ['s.shot(hit - 0.02, (5.0, 1.8, -8.0), (-2.6, 3.4, -18), 44, -1, "ease-in")' if kind == "prize" else f's.shot(hit - 0.02, (3.2, 1.8, -11.5), (0, {high - 0.6:.1f}, -20), 42, -1, "ease-in")', *(["s.cut(hit, (9, 1.6, -4), (0, 6, -20), 62, 3)   # one step back: the light is higher than they are", 's.shot(show - 0.12, (7.6, 2.0, -5.5), (0, 5, -20), 56, 0, "ease-out")'] if kind == "heal" else
            ["s.cut(hit, (14, 2.0, 8), (0, 12, -22), 70, 4)   # the biggest picture of all: everybody small beside it", 's.shot(show - 0.12, (12, 2.3, 5), (0, 9.5, -21), 64, 1, "ease-out")']),
          f"s.cut(show - 0.10, (-6.0, 2.0, {-4.5 if words else -7.0}), (0, {high + (2.4 if words else 0):.1f}, -20.5), {58 if words else 48}, -3)   # face to face", f's.shot(8.35, (-3.0, 2.6, {-2.0 if words else -8.0}), (0, {high + (1.6 if words else -0.4):.1f}, -20.5), {56 if words else 46}, 0, "ease-in-out")', "s.save()", ""]
    return "\n".join(L)


# What happens to a whole place and everybody in it: (kind, their words, its palette, its world of light)
EVENTS = [("meteor", r"meteors?|meteorites?|asteroids?|comets?", "ember"), ("tornado", r"tornado(?:e?s)?|cyclones?|twisters?|hurricanes?", "storm"), ("wave", r"tsunamis?|tidal ?waves?|floods?", "sea"),
          ("hole", r"black ?holes?|singularity", "void"), ("quake", r"earth ?quakes?|quakes?", "ember")]
AREA = r"events?|disasters?|maps?|city|town|village|island|servers?|admins?|everyone|everybody|all (?:the |of the )?(?:players|people)|players|people"
CASTER = r"attacks?|abilit(?:y|ies)|skills?|moves?|spells?|jutsu|ultimates?|ults?|cast\w*|character|caster|guy|he|she|his|her|him|boss|demon|enem(?:y|ies)|opponent|swords?|mages?|wizards?|ninjas?|anime|punch\w*|kick\w*|slash\w*|throws?|shoots?"
BEAST = r"\b(?:boss\w*|monsters?|creatures?|beasts?|titans?|golems?|giants?|zombies?|dragons?|kings?|queens?|slimes?|krakens?|worms?|hydras?|demons?|bosses|mobs?)\b"


def _event(id: str, title: str, ask: str, kind: str, palette: str) -> str:
    """Something comes over a whole map: everybody stands about, looks up, runs; it lands and throws them all; one gets up in what is left."""
    C = {"meteor": (0, 0, -50), "tornado": (0, 0, -34), "wave": (0, 0, -24), "hole": (0, 30, -48), "quake": (0, 0, -34)}[kind]
    end = 11.4 if kind == "hole" else 9.6
    L = [f'"""{title}. Run `flame make {id}`, then `flame look {id}` and `flame watch {id}`."""', "from flame.kit import Scene", "", f's = Scene("{id}", "{title}", {end}, palette="{palette}", world="day-field", caster=None,', f"          prompt={ask!r})", "",
         "# 1. The beats: they stand about, they see it, they run, it is here, what is left. Move these and everything moves along.",
         'see, run, hit, left = s.mark("see", 0.9), s.mark("run", 1.9), s.mark("hit", 3.9), s.mark("left", 6.2)', f"C = {C}   # where it happens", "",
         "# 2. The place and its people. `flame game <place file>` reads the buyer's map; this puts it round the scene.", "s.their_map()", "fans = s.crowd((0, 0, -18), 8, 9, arc=320)   # the players: outfits= for the clothes they wear in this game",
         "s.looks_up(fans, see)", "", "# 3. It comes, and it is bigger than everything."]
    if kind == "meteor":
        L += ["s.meteor(hit, C, start=(-80, 135, -210), size=36, seconds=hit - see + 0.2)   # small behind the clouds, then as big as a house", "s.dim(see, hit - see, 0.35, 0.8, 0.05)", "s.light(see, hit - see, (0, 24, -40), 9, 90, s.pal.main, [[0, 0], [1.5, 3], [hit - see, 9]])   # its fire on the ground before it is there",
              "s.runs(fans, run, C, 15, hit - run)", "s.dust(hit + 0.05, C, 60, 40, (40, 110), 2.2)   # the shock that rolls over the map", "s.ring(hit + 0.03, (0, 0.4, -50), 120, 0.9)", "s.ring(hit + 0.14, (0, 0.4, -50), 80, 0.9)", "down = s.scattered(fans, hit, C, 32, 13)", "s.debris(hit, C, 60, (0.6, 4.0), (30, 95), 0.9, 62, (1.4, 2.4), radius=10)",
              "s.smoke(hit + 1.3, 9.4 - hit - 1.3, C, 'column', 46)", "for x, z in ((-14, -34), (12, -38), (24, -26)):   # it goes on burning", "    s.fire(hit + 1.2, 9.4 - hit - 1.2, (x, 0, z), 7)", "s.embers(hit + 0.6, 9.4 - hit - 0.6, (0, 2, -34), 60, (40, 6, 40), 0.3, [s.pal.main, s.pal.hot], rise=5)"]
    elif kind == "tornado":
        L += ["way = [(0, (-60, 0, -90)), (hit - see, (0, 0, 0), 'ease-in-out'), (hit - see + 1.6, (10, 0, 6), 'ease-in-out'), (9.4 - see, (62, 0, -60), 'ease-in')]   # over the map, from their places in the scene", "s.tornado(see, 9.4 - see, C, 90, 26, path=way, rocks=80, power=0.42)", "s.dim(see, 9.0 - see, 0.35, 0.8, 0.5)", "s.runs(fans, run, (-20, 0, -60), 12, hit - run)",
              "s.sucked_in(fans[:5], hit - 0.2, (4, 60, -32), 2.4, 2.2)   # five are carried up in it", "down = s.scattered(fans[5:], hit + 0.1, C, 24, 9)", "s.debris(hit, C, 50, (0.4, 2.6), (20, 60), 1.0, 40, (1.4, 2.4), radius=14)", "s.dust(hit, C, 40, 30, (30, 80), 2.0)"]
    elif kind == "wave":
        L += ["s.great_wave(see - 0.3, 6.6, (0, 0, -170), (0, 0, -16), height=46, width=150, breaks=hit)   # it stands behind the houses, then over them", "s.dim(see, hit - see, 0.3, 0.8, 0.1)", "s.runs(fans, run, (0, 0, -70), 14, hit - run)", "down = s.scattered(fans, hit + 0.05, (0, 0, -30), 30, 8, way=(0, 1))", "s.splash(hit, (0, 0, -16), 60, 34, 1.8, 1.4)", "s.splash(hit + 0.12, (-26, 0, -14), 40, 24, 1.6)", "s.splash(hit + 0.2, (26, 0, -14), 40, 24, 1.6)",
              "s.lake(hit + 0.25, 9.55 - hit - 0.25, (0, 0.05, -14), 120, grow=0.9)   # the water stays", "for i in range(5):", "    s.ripple(left + 0.6 * i, (-14 + 8 * i, 0.1, -10 + 6 * (i % 2)), 14)", "s.mist(hit + 0.4, 9.2 - hit - 0.4, (0, 2, -34), 60)"]
    elif kind == "hole":
        L += ["s.black_hole(see, left + 0.9, C, 30, rocks=60)", "s.dim(see, left + 0.6 - see, 0.45, 1.0, 0.3)", "s.runs(fans, run, (0, 0, -48), 9, hit - run)", "s.floaters(run, left - run, (0, 0, -30), 30, 24, 60)   # the ground lets go", "s.pull(run, left - run, C, 80, 160)", "s.sucked_in(fans[1:], hit, C, 2.0, 1.2, 0.12)   # one after another", "down = s.scattered(fans[:1], left + 0.95, (0, 0, -60), 22, 8, wave=220)   # it closes, and the last one is thrown back",
              "s.star(left + 0.95, C, 110, 0.45)", "s.blast(left + 0.95, C, 44)", "s.ring(left + 1.0, (0, 0.4, -40), 130, 0.8)", "s.flash(left + 0.95, 0.10, 0.3)", "s.debris(left + 0.95, C, 60, (0.6, 3.0), (30, 90), 0.4, 62, (1.4, 2.2), radius=6)"]
    else:
        L += ["for i in range(6):   # it begins as a tremble and does not stop", "    s.shake(see + 0.4 * i, 0.25 + 0.12 * i, 0.5)", "s.floaters(see, hit - see, (0, 0, -24), 26, 5, 50)", "s.runs(fans, run, (0, 0, -40), 12, hit - run)", "s.chasm(hit, (-60, 0, -52), (46, 0, -24), 20, open=0.5)   # the map tears in two", "s.upheaval(hit + 0.05, (0, 0, -40), 70)", "down = s.scattered(fans, hit, C, 22, 9)",
              "s.debris(hit, (0, 0, -36), 60, (0.6, 3.4), (26, 80), 1.0, 62, (1.4, 2.4), radius=24)", "s.dust(hit, (0, 0, -36), 60, 40, (30, 90), 2.4)"]
    L += ["s.flash(hit, 0.10, 0.5)" if kind in ("meteor", "quake") else "", "s.shake(hit, 2.4, 1.6)", "s.punch(hit + 0.01, 1.0, 0.4)", "", "# 4. What is left, and somebody who lives.",
          "last = min(down, key=lambda n: abs(s._place_at(n, down[n])[0]) + abs(s._place_at(n, down[n])[2] + 4))   # the one who lies nearest to the camera" if kind != "hole" else "last = fans[0]", "x, _, z = s._place_at(last, down[last])", "s.gets_up(last, max(left + 0.6, down[last] + 0.2), 1.6)", "",
          "# 5. The camera: small people and a wide sky, their faces, then it, then all of it at once, then one of them close.",
          "s.shot(0, (-13, 2.4, 6), (0, 6, -30), 56, -2)", 's.shot(see + 0.30, (-10, 2.0, 2), (0, 8, -30), 54, 1, "ease-in-out")', "s.cut(see + 0.34, (5, 2.2, -6), (-2, 5.0, -20), 48, 4)   # they look up", 's.shot(run - 0.06, (4, 2.0, -7.5), (-2, 5.4, -20), 42, 2, "ease-in-out")']
    sky = {"meteor": (-24, 34, -110), "tornado": (-14, 26, -70), "wave": (0, 14, -80), "hole": (0, 24, -48), "quake": (0, 5, -40)}[kind]
    L += [f"s.cut(run - 0.04, (7, 1.6, 8), {sky}, 66, -5)   # from the ground, past them: how big it is", f's.shot(hit - 0.30, (4, 2.4, 13), {(0, 12 if kind != "hole" else 22, -46)}, 68, 0, "ease-in-out")', f's.shot(hit + 0.9, {(3, 15, 22) if kind == "quake" else (3, 4.2, 25)}, {(0, 3, -34) if kind == "quake" else (0, 12 if kind != "hole" else 22, -46)}, 74, 3, "expo-out")   # it lands, and drives the camera back',
          f's.shot(left - 0.06, {(-4, 17, 22) if kind == "quake" else (-4, 5.0, 27)}, {(0, 0, -34) if kind == "quake" else (0, 10 if kind != "hole" else 20, -44)}, 66, -1, "ease-in-out")', *(['s.shot(left + 1.2, (-4, 5.0, 27), (0, 18, -44), 66, 1, "ease-in-out")', "after = left + 1.9"] if kind == "hole" else ["after = left"]),
          "s.cut(after, (x + 3.2, 1.3, z + 7.5), (x - 0.6, 2.4, z), 52, -3)   # the last look: one of them, and all of it behind", f's.shot({end - 0.05:.2f}, (x + 1.6, 2.4, z + 10.5), (x - 0.8, 5.4, z - 4), 58, 1, "ease-in-out")', "s.save()", ""]
    return "\n".join(L)


BOSS = r"\b(?:boss(?:es)?|titans?|golems?|colossus|(?:giant|huge|big|massive) (?:\w+ )?(?:kings?|knights?|robots?|ninjas?|samurais?|demons?|zombies?|skeletons?|guys?|man|monsters?|slimes?))\b"
ARRIVES = r"\b(?:spawn\w*|ris(?:e|es|ing)|rose|appear\w*|comes?|coming|arriv\w*|enters?|entrance|intro|events?|wak\w+|awak\w+|climb\w*|emerg\w*|crawl\w*|summon\w*)\b"


def _boss(id: str, title: str, ask: str, e: str | None) -> str:
    """A giant comes out of the ground in the middle of a map: it trembles, fists break through, he stands over everybody, roars, strikes, and has a name."""
    low = ask.lower()
    who = next((k for k in called(low) if k not in ("gentleman", "street", "weaver")), None)
    said = re.search(r"\b((?:(?:slime|stone|rock|ice|fire|lava|shadow|dark|blood|water|crystal|gold|golden|iron|frost|magma|toxic|zombie|skeleton|robot|demon|ninja|knight|samurai|undead|evil) )?(?:king|queen|golem|titan|colossus|knight|robot|ninja|samurai|demon|zombie|skeleton|slime))\b", low)
    name = (said.group(1) if said else "boss").upper()
    stone = re.search(r"golem|titan|colossus|stone|rock", low)
    look = f'outfit="{who or ("golem" if stone else "demon")}", eyeGlow=3.0, mood="angry"'
    if re.search(r"slime|zombie|goo", low):
        look += ', head="#6BD63A", hands="#6BD63A", arms="#6BD63A"'
    L = [f'"""{title}. Run `flame make {id}`, then `flame look {id}` and `flame watch {id}`."""', "from flame.kit import Scene", "", f's = Scene("{id}", "{title}", 10.4, palette={elements.ELEMENTS[e]["palette"]!r}, world="day-field", caster=None,' if e else f's = Scene("{id}", "{title}", 10.4, palette="ember", world="day-field", caster=None,', f"          prompt={ask!r})", "",
         "# 1. The beats: it trembles, he breaks through, he stands, he roars, he strikes, his name. Move these and everything moves along.", 'see, out, roar, hit, name = s.mark("see", 0.7), s.mark("out", 1.7), s.mark("roar", 4.35), s.mark("hit", 6.3), s.mark("name", 8.0)', "B = (0, 21, -58)   # his middle when he stands: 3 studs times his scale", "",
         "# 2. The place and its people. `flame game <place file>` reads the buyer's map; a boss of their own goes here as s.theirs(\"TheirBoss\", (0, 0, -58)).", "s.their_map(clear=16)", "fans = s.crowd((0, 0, -16), 7, 9, arc=320)   # the players", f's.victim("boss", B, scale=7, floats=0, pose="both-up", {look})', "s.looks_up(fans, out + 0.2)", "",
         "# 3. He comes, and everything he does shakes the ground.", "for i in range(3):   # it begins under their feet", "    s.shake(see + 0.33 * i, 0.3 + 0.15 * i, 0.4)", 's.climbs_out("boss", out)', *([f'power = s.element("{e}")   # what he is made of', "for i, u in enumerate((0.24, 1.0, 1.78)):   # it bursts out of the ground with him", "    power.jets(out + u, (0, 1, -58), 26 + 8 * i, 13, 0.9)", 'power.pour(out + 1.78, (0, 2, -58), "crown", 34)'] if e else []),
         's.react("boss", [(roar - 0.35, "gather", "ease-in-out", "closed"), (roar, "lean-back", "expo-out", "shout"), (roar + 1.0, "lean-back", "smooth", "shout")])', "for i in range(4):   # one can see the roar", "    s.ring(roar + 0.14 * i, (0, 37, -54), 60 + 18 * i, 0.7, flat=False)", "s.shake(roar, 1.1, 1.0)", "s.runs(fans, roar + 0.15, (0, 0, -58), 15, hit - roar - 0.2)",
         'C = s.pounds("boss", hit)', "down = s.scattered(fans, hit, C, 30, 13)", *(["power.finish(hit + 0.02, (C[0], 2, C[2]), 44, cuts=0)"] if e else []), *([f's.letters(name, 2.35, (0, 47, -52), "{name[:16]}", 6.5)   # his name over him: they asked for it'] if re.search(WORDS, ask.lower()) else []), 's.react("boss", [(name - 0.2, "low", "smooth", "angry"), (name + 0.35, "stand-tall", "back-out", "angry")])', "",
         "# 4. The camera: them, the ground, up along him from their feet, the blow, and he over all of them.", "s.shot(0, (-11, 2.6, 6), (0, 4.6, -26), 54, -2)", 's.shot(out + 0.15, (-8, 2.2, 3), (0, 5, -34), 52, 2, "ease-in-out")', "s.cut(out + 0.17, (11, 1.8, -30), (0, 7, -58), 64, -4)   # nobody between: two fists come out of the ground", 's.shot(out + 1.70, (9, 1.8, -28), (0, 18, -58), 70, -2, "ease-in-out")',
         's.shot(roar - 0.40, (7, 1.8, -25), (0, 27, -58), 74, 0, "ease-out")', "s.cut(roar - 0.38, (6, 27, -20), (0, 34, -56), 50, 3)   # his face", 's.shot(roar + 1.05, (3, 29, -24), (0, 35, -56), 46, -3, "ease-in-out")', "s.cut(roar + 1.07, (-9, 2.0, 12), (0, 17, -52), 68, 4)   # they run, he lifts his fists over them", 's.shot(hit - 0.02, (-6, 2.2, 14), (0, 14, -50), 66, 1, "ease-in-out")',
         's.shot(hit + 0.7, (-5, 4.4, 24), (0, 15, -48), 74, -3, "expo-out")', 's.shot(name - 0.12, (-3, 4.0, 22), (0, 18, -50), 70, 0, "ease-in-out")', 's.shot(name + 0.7, (0, 3.0, 17), (0, 28, -54), 72, 0, "ease-in-out")   # up to his name', "s.shot(10.35, (2, 2.6, 13), (0, 29, -54), 70, 1)", "s.save()", ""]
    return "\n".join(L)


WORDS = r"\b(?:text|words?|letters?|says?|saying|written|writes?|titles?|captions?|named?|called)\b"   # only then something is written in the picture
BRIGHT = r"\b(?:day(?:light|time)?|sunny|sun(?:shine)?|morning|noon|cute|cartoon\w*|kids?|simulator|bright|colou?rful|lego|voxel\w*|studs?|blocky|low.?poly)\b"


def starter(id: str, title: str, ask: str) -> str:
    """A first scene out of somebody's words. Where nobody says otherwise it is lit like Flame's own films: dark, with a sky that lets the power stand out. In a known game their own place wins (`Scene.film_night`)."""
    script = _starter(id, title, ask)
    if 'world="day-field"' in script and "s.their_map(" in script and not re.search(BRIGHT, spoken(ask).lower()):
        at = script.index("\n", script.index("s.their_map("))
        script = script[:at] + "\ns.film_night()   # no map is known: the night of an anime film, in which light looks like light. With their map it does nothing" + script[at:]
    return script


HUES = [("purple|violet|magenta", "violet"), ("red|crimson|blood", "crimson"), ("gold(?:en)?|yellow", "solar"), ("orange|fiery", "ember"), ("green", "emerald"), ("pink", "blossom"), ("blue|cyan", "void")]
HOLE = '''# 1. The beats: they gather it, it tears open, it takes the ground and the other one, it folds into one star, everything comes back out.
gather, tear, lift, gone, fold, star, hit = s.mark("gather", 0.35), s.mark("tear", 1.75), s.mark("lift", 3.40), s.mark("gone", 5.85), s.mark("collapse", 6.60), s.mark("last-star", 7.10), s.mark("hit", 7.38)
torn = s.mark("torn", 4.35)
H = (0, 21, -52)      # the hole
X, Y, Z = V = (5, 3, -24)   # the other one
PIT = (0, 0, -48)

# 2. The move brings its own world, and the ground answers first.
s.domain(0, 11.0, 200, cover=0.60, fade_in=0.3, fade_out=0.06, center=(0, 0, -20))
s.look_of(outfit="WHO")
s.victim("target", V, pose="ready", outfit="FOE", floats=0)
s.act([(0, "stand-tall"), (gather, "gather", "back-out"), (tear - 0.18, "gather"), (tear + 0.05, "reach-up", "expo-out"), (lift, "reach-up"), (lift + 0.6, "both-up", "ease-in-out"), (fold, "both-up"), (star - 0.05, "gather", "ease-in"), (hit, "gather"), (hit + 0.10, "both-up", "expo-out"), (hit + 1.0, "both-up"), (9.0, "stand-tall", "ease-in-out"), (9.6, "turn-away", "ease-in-out")])
s.portrait(0, tear, power=1.2)
s.pool(gather, star - gather, (0, 0, 0), 22, power=1.7)
s.veins(gather + 0.1, star - gather - 0.1, (0, 0, -6), 80)
s.mist(0.2, star - 0.2, (0, 14, -110), 90, 12, (230, 10, 10), power=1.1, opacity=0.8)
s.motes(0.4, star - 0.6, (0, 12, -20), 90, (80, 24, 50), 4)
s.light_ribbons(gather, tear - gather, "caster", 4.6, 5, 6, into=0.9)
s.pull(gather + 0.4, tear - gather - 0.4, (0, 5, 0), 20, 120)

# 3. It tears open and takes the ground.
s.star(tear - 0.22, H, 40, 0.6, power=3)
s.dim(tear - 0.25, 0.27, 0.6, 0.1, 0.02)
s.black_hole(tear, star, H, 30, rocks=40)
s.shake(tear, 1.0, 0.8); s.punch(tear + 0.02, 0.8, 0.3)
s.floaters(tear + 0.4, fold - tear, (0, 0, -26), 26, 26, 50)
for i, t in enumerate((tear + 0.5, lift - 0.5, lift + 0.6, gone - 0.6)):   # the floor goes too, piece after piece, each more than the last
    s.debris(t, (0, 0, -40), 24 + 10 * i, (0.8, 3.2 + i), (10, 26), gravity=-9, life=(1.6, 2.6), radius=30, spread=25, kind="plate" if i % 2 else "stone", floor=None, spin=(20, 160))
    s.shake(t, 0.4 + 0.15 * i, 0.6)

# 4. The other one holds on, slides, loses the ground and is drawn into it.
s.react("target", [(0, "ready"), (tear + 0.1, "flinch", "expo-out", "wide"), (tear + 0.7, "guard", "ease-in-out", "wide"), (lift - 0.7, "low", "ease-in-out", "shout"), (lift + 0.05, "flung", "expo-out", "shout"), (lift + 0.55, "struggle", "ease-in-out", "shout"), (torn - 0.02, "spread", "ease-in", "shout")])
s.move("target", 0, [(0, (0, 0, 0)), (tear + 0.8, (0, 0, 0)), (lift - 0.5, (-1.0, 0, -1.5), "ease-in"), (lift, (-2.0, 0, -4), "ease-in"), (lift + 0.4, (-3.2, 6, -5), "ease-out"), (torn, (-5, 14.5, -7), "ease-in-out")], turn=[(0, (0, 0, 0)), (lift, (0, 0, 0)), (lift + 0.35, (34, 10, 14), "ease-out"), (torn, (52, -8, -10), "ease-in-out")])
s.portrait(lift - 0.6, torn - lift + 0.9, "target", power=1.4)
s.drawn_in("target", torn, H, gone - torn, mouth=15)

# 5. One star in the dark, then everything it took.
s.dim(star - 0.10, hit - star + 0.12, 0.72, 0.05, 0.02)
s.impact_frame(star - 0.02, hit - star + 0.02, dark=0.02)
white = ("#000000", "#3A3A3A", "#A0A0A0", "#FFFFFF", "#FFFFFF")
s.star(star, H, 64, 0.30, palette=white, power=5)
s.crater_pit(hit, PIT, 54, depth=20)
s.upheaval(hit + 0.05, PIT, 124, steps=4, height=6, start=0.62, spare=6)
s.blast(hit, H, 48, lens=(0, 6, 30), floor=0)
s.blast(hit + 0.24, (0, 6, -46), 28, ring=False, debris=0.4, star=False, flash=False)
s.veins(hit, 1.6, (0, 0, -30), 140, power=1.8, grow=0.12)
s.shake(hit, 2.0, 1.2); s.shake(hit + 1.3, 0.4, 1.4)
s.light(hit + 0.7, 3.4, (0, 5, 6), 3.2, 18, "#BFE4FF", [[0, 0], [0.8, 3.2], [3.4, 2.6]])
s.embers(hit + 0.4, 3.2, (0, 0, -24), 130, (90, 1, 70))
s.helix(hit + 0.8, 2.8, PIT, 12, 70, 2.2, power=1.4)   # what is left of it still whirls out of the wound
s.mist(hit + 0.9, 3.6, (0, 12, -100), 80, 9, (200, 10, 10), power=1.2, opacity=0.8)

# 6. The camera.
s.shot(0, (3.6, 1.7, -8.5), (0.0, 5.0, 0), 50, 5)
s.shot(tear - 0.30, (2.2, 2.0, -6.6), (0, 5.2, 0), 44, 1, "ease-in-out")
s.cut(tear - 0.28, (-3.0, 2.2, 15), (0.5, 12, -40), 60, -3)
s.shot(tear + 0.5, (-3.4, 2.4, 19), (0.4, 13.5, -40), 64, 2, "back-out")
s.shot(tear + 1.15, (-3.0, 2.6, 18), (0.4, 13.5, -40), 62, 1, "ease-in-out")
s.cut(tear + 1.17, (X + 4.2, 1.5, Z + 9.0), (X - 1.2, 8, Z - 8), 64, -5)
s.shot(lift + 0.35, (X + 2.6, 1.6, Z + 5.5), (X - 2.5, 9, Z - 12), 66, 2, "ease-in-out")
s.cut(lift + 0.37, (3.2, 13.5, -17.0), (0.6, 13.5, -32), 58, 8)   # before them in the air, the hole behind
s.shot(torn + 0.10, (1.6, 17.4, -21.6), (-0.2, 18.2, -34), 56, 3, "ease-in-out")   # near: their face
s.shot(torn + 0.85, (2.6, 19.0, -16.5), (-0.2, 19.6, -40), 60, -2, "ease-in-out")
s.shot(gone + 0.12, (4.6, 19.6, -14), (0, 20, -52), 56, -4, "ease-in-out")
s.cut(gone + 0.14, (1.4, 2.6, 13), (0, 15, -46), 58)
s.shot(hit - 0.02, (0.6, 2.4, 11.5), (0, 14.5, -46), 53, 0, "ease-in-out")
s.shot(hit + 0.55, (0, 6.5, 34), (0, 14, -46), 66, 0, "expo-out")
s.shot(hit + 0.95, (1, 7.5, 33), (0, 12, -46), 65, 0)
s.last_look(hit + 1.0, PIT, 54, until=hit + 2.7)
s.last_face(hit + 2.72, PIT)
s.save()
'''


def _hole(id: str, title: str, ask: str, who: str, foe: str, pal: str) -> str:
    """The move that IS a black hole: it tears open behind the other one, takes the ground and then them, limb by limb, folds into one star, and everything comes back out."""
    return f'''"""{title}. Run `flame make {id}`, then `flame look {id}` and `flame watch {id}`."""
from flame.kit import Scene

s = Scene("{id}", "{title}", 11.0, palette={pal}, world="void", caster=(0, 0, 0),
          prompt={ask!r})
''' + HOLE.replace("WHO", who).replace("FOE", foe)


# One move for a fight game: short, fast, from every side. "pvp", "battlegrounds", "combo", "he teleports behind him and slashes", "kicks him up"
COMBO = r"\b(?:pvp|battlegrounds?|combos?|flash ?step\w*|blitz\w*|barrage|flurry|(?:super|so|really|very|too) fast|(?:kick|punch|launch|knock|throw|uppercut)\w* (?:\w+ ){0,3}(?:up|into the (?:air|sky))|teleport\w* (?:\w+ ){0,3}behind|(?:smash|slam)\w* (?:\w+ ){0,3}down)\b"
RUSH = '''gone = s.mark("gone", 0.50)
cuts = [s.mark(f"cut{i + 1}", t) for i, t in enumerate((0.86, 1.09, 1.25, 1.36, 1.45))]   # each sooner than the last: that is what fast looks like
up, high, down = s.mark("up", 1.80), s.mark("high", 2.10), s.mark("down", 2.40)
X, Y, Z = C = (4, 3, -26)   # where the other one stands
TOP = 20                    # how high they are kicked
SIDE = (X + 9.5, 2.2, Z + 9.0)   # the camera of the cuts; he is never between it and them
power = s.element("{e}")

# 1. The two of them
s.look_of(outfit="{who}", accent=power.pal.main)
s.act([(0, "low"), (gone - 0.02, "low"), (gone + 0.14, "wind-up", "ease-out"), (cuts[0] - 0.06, "wind-up"), (cuts[0], "slash"), (cuts[1] - 0.09, "backhand"), (cuts[1], "slash-back"), (cuts[2] - 0.08, "raise"), (cuts[2], "slash-down"),
       (cuts[3] - 0.06, "wind-up"), (cuts[3], "slash"), (cuts[4] - 0.05, "backhand"), (cuts[4], "slash-back"), (up - 0.13, "chamber", "ease-out"), (up, "kick-up"), (up + 0.24, "kick-up"), (high + 0.04, "low", "ease-out"), (down - 0.08, "raise", "ease-in"), (down, "slash-down"),
       (down + 1.15, "low", "ease-out"), (down + 1.42, "backhand", "ease-in-out"), (down + 1.54, "slash-back"), (down + 2.0, "stand-tall", "ease-in-out")])
{arm}s.victim("target", C, pose="run", outfit="{foe}", floats=0, turn=(0, 210, 0))
s.move("target", 0, [(0, (6, 0, -10), "linear"), (0.46, (0.6, 0, -1), "ease-out"), (0.58, (0, 0, 0))])   # they come at him
s.react("target", [(0, "run"), (0.40, "run"), (0.58, "ready", "back-out", "angry"), (cuts[0] - 0.02, "ready", "linear", "wide")])
s.aura(0.0, gone, "caster", 7, power=0.7)
s.portrait(0, gone, color=power.pal.main, power=1.6)
s.portrait(0, 4.9, "target", "#FFD9C4", 1.8)
s.dust(0.12, (-9, 0.2, -4), 5, 8, (10, 24), 0.8)

# 2. Gone; behind them; then from every side at once. Every cut tears them round another way
power.flurry("target", cuts, eye=SIDE, size=16)

# 3. Knee, foot, and they leave the ground
px, _, pz = s.place("target", up)
power.blink("caster", up - 0.20, (px + 2.7, 0, pz + 0.9), 0.05, face=(px, 3, pz), bends=1, power=0.7, ghost=0)
power.launch("target", up, high=TOP, seconds=0.30, press=0.12)

# 4. He is already over them: a blink of stillness with his knees up, then he comes down on them
HI, TO = (px - 4.4, Y + TOP + 3.4, pz + 1.0), (px - 3.0, Y + TOP + 1.3, pz + 0.5)
there = power.blink("caster", high - 0.05, HI, 0.08, face=(px + 6, 20, pz), bends=1, ghost=0)
off = lambda q, d=0.0: (q[0] + 9, q[1] + d, q[2] + 4)   # places of a move count from where he stands at 0
s.move("caster", there, [(0, off(HI), "linear"), (down - there - 0.07, off(HI, 0.7), "expo-in"), (down - there, off(TO), "linear"), (down - there + 0.1, off(TO, -0.4))])
s.dim(there, down - there, 0.6, 0.05, 0.02)
s.star(there + 0.06, s.hand("right"), 11, down - there - 0.08)
s.pull(there, down - there - 0.03, (px - 2, Y + TOP + 3, pz), 26, 170)
s.portrait(there, 0.5, color=power.pal.hot, power=1.8)
land, where = power.smash("target", down, size=38, power=0.9)
s.dim(down + 0.50, 0.62, 0.74 if power.name in ("lightning", "light") else 0.3, 0.10, 0.02)
s.light(land + 0.30, 0.7, (px + 2, 5, pz + 3), 4.5, 20, "#FFE6D6")   # a warm one for whoever lies in the crater

# 5. He is already walking away from it, toward us
END = (px - 2.0, 0, pz + 18.5)
end = power.blink("caster", land + 0.84, END, 0.08, face=(px + 3, 0, pz + 60), bends=1, ghost=0)
s.portrait(end, 1.6, color=power.pal.main, power=1.8)

# The camera is as fast as he is: the step from the side, the cuts close, the kick from the side without the sword, both in the sky, the fall with both of them in it, what is left, his face
s.shot(0, (-4.6, 1.2, -13.6), (-8.8, 4.0, -4), 52, 8)
s.shot(gone - 0.03, (-6.6, 1.9, -11.4), (-8.9, 3.9, -4), 42, 2, "ease-in-out")
s.cut(gone - 0.01, (14.5, 2.2, -9.0), (-3.5, 4.2, -15), 62, -4)
s.shot(gone + 0.24, (14.2, 2.2, -11.0), (0.4, 4.0, -21.5), 58, 2, "ease-in")
s.cut(cuts[0] - 0.08, SIDE, (X, 3.9, Z), 46, 6)
s.shot(cuts[4] + 0.10, (X + 3.5, 2.0, Z + 12.0), (X, 4.0, Z), 44, -6, "ease-in-out")
s.cut(up - 0.16, (px + 0.5, 1.6, pz + 11.0), (px + 0.9, 4.4, pz), 46, -4)
s.shot(up + 0.10, (px + 0.3, 1.5, pz + 10.4), (px + 0.8, 4.6, pz), 46, -5, "linear")
s.shot(high - 0.02, (px + 6.0, 12, pz + 9), (px, Y + TOP - 1, pz), 52, 6, "ease-out")
s.cut(high, (px + 3.2, Y + TOP - 5.0, pz + 13.5), (px - 2.0, Y + TOP + 2.2, pz), 55, 8)
s.shot(down + 0.07, (px + 2.4, Y + TOP - 3.0, pz + 11.5), (px - 1.4, Y + TOP + 1.0, pz), 50, -3, "ease-in-out")
s.cut(down + 0.09, (px + 5, 15, pz + 17), (px - 0.6, 18, pz), 60, 5)
s.shot(land - 0.01, (px + 4, 2.6, pz + 14), (px, 4.5, pz), 58, 4, "ease-in")
s.shot(land + 0.13, (px + 4, 2.4, pz + 14), (px, 5, pz), 58, 4, "linear")
s.cut(land + 0.14, (px + 4, 2.6, pz + 19), (px, 7.5, pz), 60, -5)
{crater}s.cut(land + 0.94, (END[0] + 4.0, 1.0, END[2] + 11.0), (END[0] + 0.3, 4.4, END[2]), 50, 5)   # and up to the one who did it: the moon and the burning crater behind him
s.shot(end + 1.1, (END[0] + 3.2, 1.2, END[2] + 9.4), (END[0] + 0.2, 4.1, END[2]), 50, 3, "ease-out")
s.end_film(end + 1.15)
s.save()
'''

CLEAR = '''s.shot(land + 0.48, (px + 5, 4.4, pz + 21), (px, 6.0, pz), 58, -1, "ease-out")
s.cut(land + 0.50, (px + 3.0, 8.5, pz + 9.5), (px + 0.2, -4.2, pz + 0.4), 50, -8)   # down into the hole, to the one who lies there
s.shot(land + 0.93, (px + 2.6, 7.0, pz + 8.6), (px + 0.2, -4.2, pz + 0.4), 48, -5, "ease-out")
'''
CLOUDED = '''s.shot(land + 0.93, (px + 6, 5.0, pz + 24), (px, 7.0, pz), 58, 2, "ease-out")   # fire, smoke and liquid lie over the crater: from above one would see nothing
'''


def _rush(id: str, title: str, ask: str, e: str, who: str, foe: str, arm: str | None) -> str:
    """One fast move for a PvP game: gone, there, cuts from every side, up, down. Five seconds of film; the moves of the two are their game's own."""
    pal = elements.ELEMENTS[e]["palette"]
    pal = f'"{pal}"' if isinstance(pal, str) else repr(tuple(pal))
    steel = f's.sword(0.05, 4.9, "{e}", "{arm or "katana"}", power=0.9)\n'
    return "\n".join([f'"""{title}. Run `flame make {id}`, then `flame look {id}` and `flame watch {id}`."""', "from flame.kit import Scene", "", f's = Scene("{id}", "{title}", 5.0, palette={pal}, world="night-arena", caster=(-9, 0, -4),',
                      f"          prompt={ask!r})", *(_sky(e) or [""]), ""]) + RUSH.replace("{e}", e).replace("{who}", who).replace("{foe}", foe).replace("{arm}", steel).replace("{crater}", CLEAR if e in ("lightning", "light", "ice", "wind", "blossom") else CLOUDED)


def _starter(id: str, title: str, ask: str) -> str:
    """A first scene out of somebody's words: all five beats, their element, the things they named, a camera. It is meant to be changed, but it is not a toy."""
    q = heard(ask)
    if q.get("real"):
        return realstart.first(q["real"], id, title, ask)
    if re.search(VEHICLE, ask.lower()) and not q["elements"] and not q["fight"]:
        return _car(id, title, ask)
    if re.search(PLACE, ask.lower()) and {e["name"] for e in q["elements"]} <= {"light"} and not q["fight"] and not re.search(DOING, ask.lower()):
        return _place(id, title, ask)
    names = [e["name"] for e in q["elements"]] or [pick(ask)]
    e1, blocks = names[0], {t["block"] for t in q["things"]}
    plain = spoken(ask).lower()
    become = stuff_in(plain)
    if become and not q["fight"] and (not any(re.search(rf"\b(?:{w})\b", plain) for _, w in HOLDER) or re.search(rf"\b(?:{SOMEBODY})\b", plain)):
        arm = next((k for k, w in ARMS.items() if re.search(rf"\b(?:{w})\b", plain)), None)
        said = called(ask)
        return first_scene(id, title, ask, become[0], plain, arm, said[0] if len(said) > 1 else "swordsman", said[-1] if said else "street")
    if re.search(KEEPER, plain) and not q["fight"] and (re.search(AWAKE, plain) or re.search(THEFT, plain) and any(re.search(rf"\b(?:{w})\b", plain) for _, w in TREASURE)):
        return _keeper(id, title, ask, e1 if q["elements"] else "fire", next(iter(called(ask)), "street"))
    if re.search(OPENING, plain) and any(re.search(rf"\b(?:{w})\b", plain) for _, w in HOLDER) and not q["fight"] and not re.search(HARM, plain):
        return _reveal(id, title, ask, e1 if q["elements"] else None)
    for kind, words, palette in EVENTS:  # nobody casts it: it happens to a place
        if re.search(rf"\b(?:{words})\b", plain) and not re.search(rf"\b(?:{CASTER})\b", plain) and (kind in ("tornado", "wave", "quake") or re.search(rf"\b(?:{AREA})\b", plain)):
            return _event(id, title, ask, kind, palette)
    if re.search(BOSS, plain) and re.search(ARRIVES, plain) and not q["fight"] and not re.search(r"\b(?:kills?|attacks?|punch\w*|slash\w*|dragons?|hydras?|serpents?|krakens?|worms?|wins?|beat\w*|defeat\w*|loot|rewards?)\b", plain):
        return _boss(id, title, ask, e1 if q["elements"] else None)
    if not q["fight"] and not re.search(HARM, plain) and not re.search(r"\b(?:he|she|they|him|her|them|guys?|people) (?:gets?|got|is|are)? ?(?:hit|crushed|thrown)|\bat (?:him|her|them|someone|somebody|an?)\b", plain):
        for kind, words, color, written in GIFTS:
            if re.search(rf"\b(?:{words})\b", plain) and not (kind in ("spawn", "teleport", "change") and re.search(BEAST, plain)):
                return _gift(id, title, ask, kind, color, written if re.search(WORDS, plain) else None, e1 if q["elements"] and q["elements"][0]["name"] not in ("light",) else None)
    if "black_hole" in blocks and not q["fight"] and not blocks & {"creature", "hydra", "great_wave", "tornado", "meteor"} and len([e for e in names if e not in ("shadow", "light")]) < 2:
        own = next((e for e in names if e not in ("shadow", "light")), None)
        tone = next((p for w, p in HUES if re.search(rf"\b(?:{w})\b", plain)), None)
        said = called(ask)
        return _hole(id, title, ask, said[0] if len(said) > 1 else "mage", said[-1] if said else "knight", repr(tone or (elements.ELEMENTS[own]["palette"] if own else "void")).replace("'", '"'))
    pal = elements.ELEMENTS[e1]["palette"]
    pal = f'"{pal}"' if isinstance(pal, str) else repr(tuple(pal))
    L = [f'"""{title}. Run `flame make {id}`, then `flame look {id}` and `flame watch {id}`."""', "from flame.kit import Scene", "",
         f's = Scene("{id}", "{title}", 8.5, palette={pal}, world="{STAGE[e1]}", caster=(-7, 0, -4),', f"          prompt={ask!r})", *(_sky(e1) or [""]),
         "# 1. The beats. A move is a small story: gather, grow, a quiet breath, the hit, what it leaves. Move these and everything moves along.",
         'gather, grow, quiet, hit = s.mark("gather", 0.25), s.mark("grow", 1.5), s.mark("quiet", 3.35), s.mark("hit", 3.7)',
         "X, Y, Z = C = (6, 7, -30)   # where it lands", f'power = s.element("{e1}")   # knows how to cut, hit, charge, throw, trail and finish in its own moving art']
    if len(names) > 1:
        L.append(f'other = s.element("{names[1]}")')
    who, foe = WHO.get(e1, ("swordsman", "demon"))
    said, low = called(ask), spoken(ask).lower()  # "a ninja", "the king", "a blood web woman": the people they named, in their order; one alone is the one who is hit when something is done to them
    if said and not re.search(rf"\b(?:grab|catch|catche|hit|cut|kill|freeze|crushe|trap|slice|drag|attack|fight|beat|destroy|against|versus|vs|at|onto|toward|into|on)(?:s|ing)?\.? (?:[a-z]+ ){{0,4}}?(?:{PEOPLE[said[0]]})s?\b", low):
        who = said[0]
    elif said:
        foe = said[0]
    if len(said) > 1 and said[1] != who:
        foe = said[1]
    if "hydra" in blocks and not q["fight"] and not blocks & {"creature", "great_wave", "rift", "sun", "black_hole", "meteor", "tornado", "domain"}:
        if foe == who:
            foe = "knight" if who != "knight" else "swordsman"
        few = re.search(r"\b(?:snakes?|serpents?|worms?|eels?|one[- ]headed)\b", low)
        many = re.search(r"\b(five|seven|nine|5|7|9)[- ]?head", low)
        return _beast(id, title, ask, e1, who, foe, 1 if few else 5 if many else 3)
    if re.search(COMBO, low) and not q["fight"] and blocks <= {"cuts", "dissolve", "slam", "charge", "explosion", "crystals", "launch"} and not re.search(r"\b(?:beams?|balls?|lasers?|summon\w*|heal\w*)\b", low):
        if foe == who:
            foe = "fighter" if who != "fighter" else "demon"
        return _rush(id, title, ask, e1, who if said else "ninja", foe if said else "fighter", next((k for k, w in ARMS.items() if re.search(rf"\b(?:{w})\b", low)), None))
    duel = q["fight"] and len(names) > 1  # "a fire sword against a blood web woman": the first element is the caster's, the second belongs to the one opposite
    # Nothing named but an element ("a blood attack", "a huge explosion move"): it needs one great shape everybody can follow from their hands to the one it strikes, not many small ones round them
    if not duel and blocks <= {"explosion", "charge", "liquid"} and not re.search(r"\b(?:punch\w*|kick\w*|fists?|palms?|swords?|blades?|knife|knives|katanas?|spears?|scythes?|hammers?|axes?|arrows?|bows?|whips?|guns?|shields?|heal\w*|auras?|domes?|rain\w*|pillars?|walls?|traps?|prisons?|combos?|barrage|dash\w*|rush\w*)\b", low):
        blocks.add("ball")
    if duel and foe not in said:
        foe = WHO.get(names[1], (foe,))[0]
    if foe == who:
        foe = "demon" if who != "demon" else "swordsman"
    blow = "slash" if "cuts" in blocks else "push" if blocks & {"ray", "breath", "great_wave"} and "slam" not in blocks else "thrust" if re.search(r"\b(?:punch|fist)", ask.lower()) else "slam" if blocks & {"slam", "encase", "drag_under", "ground_portal"} else "slash"
    arm = next((k for k, w in ARMS.items() if re.search(rf"\b(?:{w})\b", low)), None)
    swings = not blocks & {"shaft", "ray", "breath"}  # the cuts of the build are really swung, by whoever makes them
    move = "slash" if arm or "cuts" in blocks else "push"
    back, down_ = (("backhand", "slash-back"), ("raise", "slash-down")) if move == "slash" else (("wind-up", move), ("wind-up", move))  # no two cuts of a run come the same way
    crew = ["target"] + [f"target-{i}" for i in range(2, q["crowd"] + 1)]
    L += ["", "# 2. People act. The caster winds up and follows through; the target floats, struggles and is thrown.",
          f's.look_of(outfit="{who}", accent=power.pal.main)   # or ' + ", ".join(k for k in OUTFITS if k != who) + '; shirt=, pants=, face= change a part',
          's.act([(0, "ready"), (gather, "gather", "back-out"), ' + (f'(grow + 0.1, "wind-up", "ease-in-out"), (grow + 0.3, "{move}", "expo-out"), ' + ("" if len(names) > 1 else f'(grow + 0.65, "{back[0]}"), (grow + 0.85, "{back[1]}", "expo-out"), ') + f'(grow + 1.05, "{down_[0]}"), (grow + 1.2, "{down_[1]}", "expo-out"), ' if swings else '(grow, "both-up", "ease-in-out"), ') + '(quiet, "wind-up", "ease-in-out"), (hit, "' + blow + '", "expo-out"), (hit + 1.4, "brace", "ease-in-out"), (hit + 2.45, "turn-away", "ease-in-out")])',
          *([f's.victim("target", (X, 3, Z), pose="ready", outfit="{foe}", accent=other.pal.main, floats=0.2)   # the other fighter, with an element of their own', 's.react("target", [(0, "ready"), (gather + 0.3, "both-up", "back-out"), (grow + 0.65, "gather", "ease-in-out"), (grow + 0.85, "push", "expo-out"), (grow + 1.25, "both-up"), (grow + 1.42, "push", "expo-out"), (quiet, "brace", "back-out")])', 'other.charge(gather + 0.3, quiet - gather - 0.3, "target")']
            if duel else [f's.victim("target", (X, 3, Z), pose="struggle", outfit="{foe}")']), *([f'for i, (name, x, z) in enumerate({[(n, *CREW[i]) for i, n in enumerate(crew[1:])]!r}):   # the others they spoke of', f'    s.victim(name, (X + x, 3, Z + z), pose=("brace", "struggle")[i % 2], outfit="{foe}")'] if len(crew) > 1 else []), "s.portrait(0, grow, color=power.pal.main)   # light for their faces: dark clothes before a dark sky are a black hole in the picture", f's.portrait(grow - 0.5, 0.6, "target", color={"other" if duel else "power"}.pal.main)', "", "# 3. Gather and grow: something new joins every half second, each thing bigger and faster than the last.", "power.charge(gather, quiet - gather, \"caster\")"]
    if "ball" in blocks and not duel:  # it is held up with both arms, and thrown with the whole body
        i = next(i for i, l in enumerate(L) if l.startswith("s.act("))
        L[i] = 's.act([(0, "ready"), (gather, "gather", "back-out"), (gather + 0.45, "both-up", "back-out"), (grow, "both-up"), (grow + 0.32, "heave", "ease-out"), (hit - 1.62, "both-up", "back-out"), (hit - 1.3, "heave", "ease-in-out"), (hit - 0.86, "raise", "ease-in-out"), (hit - 0.68, "push", "expo-out"), (hit + 0.9, "push"), (hit + 1.3, "ready", "ease-in-out"), (hit + 1.8, "turn-away", "ease-in-out"), (hit + 2.2, "turn-away"), (hit + 2.5, "clench", "back-out")])   # held up, one breath back, thrown with the whole body, and the arms stay where the throw left them'
        i = next((i for i, l in enumerate(L) if l.startswith('s.victim("target"')), None)
        if i is not None:
            L[i] = L[i].replace('pose="struggle"', 'pose="ready"').replace('")', '", floats=0)', 1) + '\ns.react("target", [(0, "ready"), (grow + 0.6, "ready"), (hit - 1.0, "lean-back", "ease-in-out"), (hit - 0.55, "guard", "back-out"), (hit - 0.04, "flinch", "ease-in")])   # they stand, see it, start back and throw up their arms; their feet stay down until it touches them'
    if re.search(r"\b(?:light ?sab[er]+s?|energy (?:swords?|blades?)|laser (?:swords?|blades?))\b", ask.lower()):
        L.append("s.energy_blade(gather + 0.2, 7.6, length=6.6, palette=power.pal, cage=False)   # a blade made of light")
    elif arm:
        L.append(f's.sword(gather + 0.2, 7.6, "{e1}", "{arm}")   # real steel in their hand; the element runs up the blade and streams along every cut of `act`')
    if "rift" in blocks:
        L.append('s.rift(gather + 0.3, 7.6 - gather, (4, 34, -80), 95, angle=100, inside="eye")')
    if "black_hole" in blocks:
        L.append("s.black_hole(grow, hit, (X, 16, Z - 14), 12)")
    if "sun" in blocks:
        L.append('s.sun(grow, hit - grow + 1.6, (X, 13, Z - 9), [(0, 3, "back-out"), (0.5, 12), (1.1, 20, "back-out"), (hit - grow, 27)], split=hit, angle=70)')
    if "seal" in blocks:
        L.append("s.seal(gather + 0.2, quiet - gather, (X, 0.1, Z), 34)")
    if "web" in blocks and duel:
        L += ['s.spider_web(gather + 0.4, hit - gather, (X, 8, Z - 4), 40, palette=other.pal, cut=hit, pluck=[grow + 0.8, quiet])   # it is their web: it hangs behind them, and it is torn by the last blow',
              'for i, (x, y) in enumerate(((-3.5, 1.5), (3.0, 7.5), (-1.0, 9.0))):   # threads shoot at the caster and are cut one after another', '    s.cord(gather + 0.8 + 0.12 * i, 1.8, "target", (-7 + x, y, -3), 0.8, other.pal, cut=grow + (0.3, 0.85, 1.2)[i], cut_at=0.8)']
    elif "web" in blocks:
        L += ['s.cord(gather + 0.7, hit - gather - 0.7, s.hand("left"), "target", 0.9, power.pal, pluck=[grow, quiet])   # it comes out of the hand and takes them',
              's.spider_web(grow, hit - grow + 0.4, (X, 6, Z - 2), 32, palette=power.pal, cut=hit, pluck=[grow + 0.8, quiet])', 's.wrap("target", grow + 0.5, hit - grow - 0.45, power.pal, crush=quiet + 0.1)']
    if "shaft" in blocks:
        L.append("s.shaft(grow, hit - grow + 0.3, (4, 34, -78), (X, 0, Z), 14)   # it finds them")
    if "great_wave" in blocks:
        L += ["# The wave comes in from the left while everything holds its breath, stands over them and breaks exactly on the hit.", 's.great_wave(quiet - 1.2, 8.3 - quiet + 1.2, (X - 52, 0, Z - 8), (X, 0, Z), 32, 60, breaks=hit)']
    wet = next((n for n in names if n in ("water", "blood", "poison")), None)
    up = "shaft" in blocks
    if "ball" in blocks and not up and not duel:
        L += ["# The ball: it streams together over their head, trembles, is thrown and lands exactly on the hit. In the element it is made of; hold= may be a hand, size= is its width.",
              'go = power.ball(gather + 0.05, (-7, 16.5, -5), C, hit, 20, fly=0.7, who="target", bursts=False, press=0.13)   # it has to dwarf both of them', "s.ring(go, (-7, 0.4, -4), 30, 0.45)   # the throw is felt under their feet"]
    elif ("liquid" in blocks or wet) and not blocks & {"great_wave", "shaft", "drag_under", "ground_portal", "giant_hand", "web"}:
        own = "other" if len(names) > 1 and wet == names[1] else "power"
        whirl = bool(re.search(r"\b(?:prison|trap\w*|drown\w*|whirl\w*|surround\w*|catch\w*)\b", low))
        L += ["# Real 3D liquid, simulated: streams fly in, it holds together, trembles, and is let go on the hit. power.pour makes it in this element's colours; s.liquid takes any palette.",
              f'{own}.pour(grow - 0.2, (X, 0, Z), "whirl", 11, until=hit, who="target")   # it climbs round them and shuts them in' if whirl else f'{own}.pour(grow - 0.2, (X - 9, 15, Z - 8), "orb", 21, until=quiet + 0.15)',
              f'{own}.pour(quiet + 0.05, (-5, 5, -6), "jet", toward="target", who="target")   # and it is shot at them']
    if "encase" in blocks:
        L.append(f'for i, name in enumerate({crew!r}):   # frozen one after another, bang bang, and all break into pieces at once\n    s.encase(name, quiet - 0.75 + 0.13 * i, hit + 0.02 + 0.05 * i, shards=16)')
    if "roots" in blocks and "drag_under" not in blocks:
        L.append('s.roots(grow, 6.6, (X, 0, Z), 11, 13, reach=(X, 5, Z))')
    if "hydra" in blocks:
        L.append('s.hydra("beast", grow, 8.4 - grow, (X, 0, Z - 30), heads=3, height=52)')
    elif "creature" in blocks:
        L += ["# It comes out of the dark behind, circles over them, dives into the target exactly on the hit and rises again. `travel` = studs along the path.",
              "way = [(-90, -20, -120), (-60, 22, -100), (-18, 40, -78), (26, 38, -66), (44, 24, -48), (30, 12, -34), (X, 6, Z), (-24, 16, -40), (-52, 40, -66), (-30, 58, -92), (30, 60, -110), (90, 70, -130)]",
              's.creature("beast", 8.4 - gather, way, [[0, 30], [grow - gather, 118, "ease-out"], [quiet - gather, 172, "ease-in-out"], [hit - gather + 0.04, 236, "expo-in"], [5.2, 330, "ease-out"], [8.4 - gather, 372]],',
              f'           jaw=[[0, 8], [quiet - gather - 0.2, 14], [hit - gather - 0.08, 62, "back-out"], [hit - gather + 0.5, 12]], at=gather, scale=1.35, length=104, colors={pal})']
    elif "swarm" in blocks:
        L.append('s.swarm(grow, quiet - grow + 0.4, (X, 11, Z), [(0, "galaxy"), (0.7, "wings"), (quiet - grow + 0.1, "burst")], 1600)')
    if "fog" in blocks:
        L += ["# Real volumetric smoke: it rolls in along the floor, shades itself, and stays round them until the hit blows it away.", "s.fog(0, hit + 0.2, (X - 3, 0, Z + 4), (90, 6, 70), density=0.3)", 's.smoke(hit + 0.05, 2.6, (X, 0, Z), "ring", 44)']
    if "meteor" in blocks:
        L.append("s.meteor(hit, (X, 0, Z), seconds=1.6)")
    if "tornado" in blocks:
        L.append("s.tornado(grow, 6.4, (X, 0, Z - 10), 60, 18)")
    if "dark_matter" in blocks and not blocks & {"hydra", "creature", "drag_under", "ground_portal", "giant_hand", "shaft"}:
        shape = next((s for s, w in DARK if re.search(rf"\b(?:{w})\b", low)), "dragon")
        L += ["# Dark matter with a real body: it runs from the caster's feet over the floor, rears up behind the one it is for, and is still there when the blow lands.",
              f's.dark_matter(grow, hit - grow + 0.9, (X + 3, 0, Z - 13), "{shape}", {SIZES.get(shape, 22)}, power.pal, toward="target", come=((-7, 0, -6), 0.8))']
    if up:
        L += ["# They lose the ground, rise along the light, hang there for one breath and are gone into it on the hit.",
              's.move("target", grow, [(0, (0, 0, 0)), (0.5, (0, 0.6, 0), "ease-in-out"), (quiet - grow, (-0.8, 9, -8), "ease-in-out"), (hit - grow - 0.1, (-0.9, 10, -9), "ease-out"), (hit - grow, (-2, 27, -46), "expo-in")], turn=[(0, (0, 0, 0)), (quiet - grow, (-46, 50, 8), "ease-in-out")])']
    elif "ball" in blocks and not duel:
        pass
    elif blocks & {"ray", "breath"}:
        L.append("power.throw(quiet - 0.55, (-5, 5, -6), C, 7, 0.9)")
    else:
        L += ["for i, (t, angle) in enumerate(((grow + 0.3, -30), (grow + 0.85, 150), (grow + 1.2, 20), (grow + 1.42, 200))):   # cuts, each sooner after the last",
              f"    {'(other if i % 2 else power)' if len(names) > 1 else 'power'}.cut(t, (X - 1 + i, 6 + i % 2, Z), 17 + 3 * i, angle, flip=i % 2 == 1)", "    s.shake(t, 0.3 + 0.1 * i, 0.25)"]
    if "crystals" in blocks:
        L.append("s.crystals(grow + 0.4, (X + 2, 0, Z - 10), 24, 18, 5.0)")
    L += ["", "# 4. One quiet breath: dark, almost still, everything pulled into one point. Then everything at once.", "s.dim(quiet, hit - quiet, 0.75, 0.10, 0.02)", "s.star(quiet + 0.08, C, 14, hit - quiet - 0.08)", "s.pull(quiet, hit - quiet, C, 30, 160)"]
    if "cuts" in blocks:
        L.append("s.screen_cut(hit - 0.10, C, 0.35, 80, behind=6)")
    down, sea, falls = bool(blocks & {"drag_under", "ground_portal", "giant_hand"}), STAGE[e1] == "moonlit-sea", "cuts" in blocks and not blocks & {"encase", "unmake", "shaft", "drag_under", "ground_portal", "giant_hand"}
    if "ball" in blocks and not duel:  # it is its own light: a dark breath before it lands would hide the one it is for
        i = next((i for i, l in enumerate(L) if l.startswith("s.dim(quiet")), None)
        if i is not None:
            L[i] = "s.dim(quiet, hit - quiet, 0.35, 0.10, 0.02)"
            L[:] = [l for l in L if not l.startswith(("s.star(quiet + 0.08", "s.pull(quiet"))]  # nothing may flash on them before it is there
    flies = not (up or down or falls or blocks & {"encase", "unmake", "dissolve", "great_wave", "creature", "hydra", "rift", "sun", "black_hole", "tornado"})  # those take somebody with them in their own way
    if up:
        L += ['s.dissolve(hit - 0.05, "target", 0.6, "burst", power.pal, 500)', "TOP = (4, 34, -76)   # the blow lands up there, where the light comes from; on the floor only a glowing spot is left", "s.ink_frame(hit, TOP, 0.13)",
              "s.star(hit + 0.1, TOP, 150, 0.6, power=3.2)", "s.ring(hit + 0.12, TOP, 260, 1.0, flat=False, power=3)", "s.rays(hit + 0.1, TOP, 50, 50, (150, 340), (0.25, 0.6), power.pal.hot)", "power.hit(hit + 0.12, TOP, 1.6, 60)",
              "s.shake(hit + 0.1, 1.8, 1.0)", "s.punch(hit + 0.1, 0.8, 0.35)", "s.dust(hit + 0.2, (X, 1, Z), 14, 16, (20, 60), 1.8)", 's.pool(hit + 0.1, 3.0, (X, 0.05, Z), 20)', "s.scar(hit + 0.2, 2.8, (X, 0.08, Z), 17)", "s.light(hit + 0.2, 2.8, (X, 3, Z), 6, 34, power.pal.main)"]
    elif down:
        L += ["s.ink_frame(hit, C)", "power.hit(hit + 0.03, C, 1.2)", "s.flash(hit, 0.6, color=power.pal.main)", "s.ground_portal(hit + 0.05, 2.70, (X, 0, Z - 1.5), 26, power.pal, close=0.30)   # the gate opens under them", 's.roots(hit + 0.10, 2.4, (X, 0, Z - 20), 11, 17, 12, power.pal, curl=0.7)', 's.giant_hand("target", hit + 0.65, 2.10, 9.5, grab=0.50, palette=power.pal, down=True)   # a hand comes out of it, stands open over them, shuts, and takes them down']
    else:
        L += [f"power.finish(hit, C, 38{', wound=' + chr(34) + 'trench' + chr(34) if falls and not sea else ''})   # drawn impact frame, crossed cuts, burst, crater, ring, and what goes on burning"]
    if up or down or "encase" in blocks:
        pass
    elif falls:
        L.append('power.sever("target", hit, 0.75, 24, eye=(X + 5.5, 3.4, Z + 11), lasts=1.8)   # the line is in them at the hit, for three quarters of a second nobody knows it, then they slide apart')
        if wet and "web" in blocks:
            L.append(f'{"other" if len(names) > 1 and wet == names[1] else "power"}.pour(hit + 0.72, (X, 4.5, Z), "burst", 17)   # and then it all comes out of them: real 3D liquid')
    elif "unmake" in blocks:
        L.append('power.unmake("target", hit + 0.5, 2.0, 1.4)   # they come apart into it, bit by bit')
    elif "dissolve" in blocks:
        L.append('s.dissolve(hit + 0.9, "target", 2.4)   # they come apart into light')
    elif flies:
        L.append('power.send_flying("target", hit' + (', press=0.13' if "ball" in blocks and not duel else '') + ')   # they fold round the blow, are thrown out of it in front of the burst, and come down hard: whoever is hit has to be SEEN')
    else:
        L.append('s.move("target", hit + 0.12, [(0, (0, 0, 0)), (0.10, (0.6, 1.5, -3), "expo-out"), (0.9, (9, 13, -46), "ease-out"), (1.7, (15, -2, -78), "ease-in")], turn=[(0, (0, 0, 0)), (1.7, (-420, 60, 200), "ease-out")])   # the blow throws them out of the picture')
    if up or sea and not flies or down or blocks & {"unmake", "dissolve", "creature", "hydra"} or not (falls or flies or "encase" in blocks):
        L.append('s.left_behind("target", hit + %s)   # what became of them: something they wore falls before the winner\'s feet and lies there' % ("2.9" if down else "1.4" if up else "0.5"))
    L += ["", "# 5. The camera is part of the move: low, close, turning, one hard cut at the hit, then a last look at what is left.",
          "s.shot(0, (-3.4, 1.8, -13), (-7.0, 5.4, -4), 48, 5)   # their face first, from low in front, with the power round them", 's.shot(grow - 0.52, (-4.4, 2.2, -11.6), (-7.0, 5.2, -4), 44, 1, "ease-in-out")',
          "s.cut(grow - 0.50, (X + 3.6, 2.2, Z + 10.5), (X - 0.6, 5.0, Z), 50, -5)   # who it is for, seen once from near by", 's.shot(grow - 0.02, (X + 3.0, 2.4, Z + 9.2), (X - 0.6, 5.0, Z), 46, -2, "ease-in-out")',
          "s.cut(grow, (-12.5, 2.4, 6.5), (-2, 6.5, -13), 58, 4)   # behind the one, the other small at the far end: now it can grow"]
    wide = ["s.cut(hit + 0.02, (-1.5, 2.2, 6.5), (1, 10, -30), 62, -5)   # the biggest picture of all: it has to leave the frame", 's.shot(hit + 0.9, (-2, 3.2, 8.5), (0, 9, -30), 58, 0, "ease-out")']
    low = ['s.shot(hit + 2.6, (2, 6, 5), (0, 6, -28), 52, 2, "ease-in-out")', 's.shot(8.5, (-0.5, 1.8, 4.5), (-4, 8, -28), 46, -2, "ease-in-out")', "s.end_film(hit + 3.6)   # stop while it is still beautiful"]
    face = ("power.in_hand(hit + 1.9, 1.3)   # it is still in them\n" if flies else "") + ("s.last_face(hit + %s, (X, 0, Z))   # and their face, with all of it behind them: the film ends on somebody, not on smoke" % ("2.05" if flies else "2.6"))
    if up:
        L += ['s.shot(grow + 0.88, (-5, 2.2, 7), (1, 14, -40), 64, 2, "ease-in-out")', "s.cut(grow + 0.90, (X + 0.8, 1.4, Z + 8), (X - 0.9, 13, Z - 9), 54, -4)   # right under them: a small dark body in front of the light", 's.shot(hit - 0.03, (X + 0.4, 3.0, Z + 6), (X - 1.4, 17, Z - 14), 46, 2, "ease-in-out")',
              "s.cut(hit + 0.02, (-2, 2.2, 10), (2, 20, -60), 72, -6)", 's.shot(hit + 1.25, (-2.6, 3.0, 11), (2, 15, -56), 66, 0, "ease-out")', "s.cut(hit + 1.30, (-1.4, 2.6, 7), (1, 8, -36), 56, 4)   # the empty place", 's.shot(hit + 2.5, (-1.2, 3.2, 4.5), (1, 9.5, -38), 52, -1, "ease-out")', face]
    else:
        if "ball" in blocks and not duel:
            L[-1] = "s.cut(grow, (-1.6, 1.6, 12.5), (-4.6, 10.4, -8), 74, 4)   # low and near: they strain under it, it fills the sky, and the one it is for stands small beside it"
            L += ['s.shot(hit - 1.67, (-3.2, 1.3, 7.5), (-5.4, 10.8, -8), 76, 1, "ease-in-out")', "s.cut(hit - 1.65, (-3.6, 1.4, -13.5), (-6.8, 7.4, -4), 62, -5)   # their face, under all that weight, and the arms go back", 's.shot(hit - 1.19, (-4.0, 1.5, -12.0), (-6.9, 7.0, -4), 56, -3, "ease-in")', "s.cut(hit - 1.17, (6.0, 1.7, -10.5), (-5.4, 7.6, -5.5), 80, -5)   # from the side, as it leaves the hands: from left to right as in every other shot", 's.shot(hit - 0.42, (16.5, 2.8, -11), (0, 7.8, -19), 70, 1, "ease-in")',
                  *(['seen = s.flying_shot("target", hit, lead=0.4)   # square to it: we see it touch them; then the camera goes with them and swings round before them, until they lie there'] if flies else
                    ["s.cut(hit - 0.4, (X + 6.0, 2.2, Z - 12), (X - 1, 6.5, Z), 60, 5)   # behind them: it comes down on them and on us, and the blow is still seen from here", 's.shot(hit - 0.03, (X + 5.4, 2.3, Z - 11), (X - 0.5, 5.2, Z), 56, 2, "ease-in")'])]
        elif "great_wave" in blocks:
            L += ['s.shot(quiet - 0.32, (-1.5, 2.6, 7), (-1, 9, -26), 58, 4, "ease-in-out")', "s.cut(quiet - 0.30, (X + 8.4, 2.2, Z + 10), (X - 4, 8, Z - 3), 66, 6)   # beside the one it is for, looking into the curl: huge is only huge beside somebody small", 's.shot(hit - 0.03, (X + 7.4, 2.2, Z + 8.8), (X - 3, 7.5, Z - 3), 62, 3, "ease-in")']
        elif blocks & {"rift", "sun", "black_hole", "tornado", "hydra"}:
            L += ['s.shot(quiet - 0.57, (-3.5, 2.5, 8), (-1, 8, -22), 56, 2, "ease-in-out")', "s.cut(quiet - 0.55, (X + 5.5, 1.6, Z + 13), (X - 0.8, 10, Z - 6), 66, 5)   # beside the target, looking up past them: huge is only huge beside somebody small", 's.shot(quiet + 0.03, (X + 4.5, 1.8, Z + 12), (X - 0.6, 10.5, Z - 6), 60, 2, "ease-in-out")', "s.cut(quiet + 0.05, (-1.5, 2.6, 7), (-1, 8, -26), 54, 4)"]
        elif "encase" in blocks:
            L += ['s.shot(quiet - 0.80, (-3.5, 2.5, 8), (-1, 7, -24), 54, 3, "ease-in-out")', "s.cut(quiet - 0.78, (X + 4.5, 2.2, Z + 11), (X - 0.4, 3.8, Z), 52, -4)   # close: the ice goes up over them, and their faces are in it", 's.shot(quiet - 0.02, (X + 3.6, 2.3, Z + 9.5), (X - 0.4, 3.9, Z), 46, 0, "ease-in-out")', "s.cut(quiet, (-1.5, 2.6, 7), (-1, 7, -26), 50, 4)"]
        else:
            L += ['s.shot(quiet - 0.47, (-1.5, 2.6, 7), (-1, 7, -26), 54, 3, "ease-in-out")', *(
                ["s.cut(quiet - 0.45, (X + 14, 2.0, Z + 3), (X - 0.4, 9, Z), 64, 5)   # from the side: they stand there, and it comes down on them", 's.shot(hit - 0.02, (X + 12, 2.2, Z + 2.6), (X, 6.5, Z), 56, -3, "ease-in")'] if "creature" in blocks else
                ["s.cut(quiet - 0.45, (X + 5, 2.4, Z + 9.5), (X - 0.4, 4.4, Z), 50, 5)   # them, close, while it still holds its breath: who is hit has to be seen", 's.shot(hit - 0.03, (X + 4, 2.6, Z + 8.0), (X - 0.2, 4.2, Z), 45, -2, "ease-in")'])]
        if down:
            L += ["s.cut(hit + 0.10, (X - 11, 13, Z + 13), (X, 1.5, Z), 48, -5)   # from above, or nobody sees that it is a hole", 's.shot(hit + 0.62, (X - 8, 11, Z + 11), (X, 1.8, Z), 45, 0, "ease-in-out")', "s.cut(hit + 0.64, (X - 4.4, 1.7, Z + 13.6), (X + 0.2, 6.2, Z - 2), 58, 6)   # low before them: it stands up behind their back", 's.shot(hit + 1.10, (X - 4.0, 1.8, Z + 12.6), (X + 0.2, 6.0, Z - 2), 56, 3, "ease-out")',
                  's.shot(hit + 1.28, (X - 3.4, 2.2, Z + 9.2), (X + 0.2, 4.2, Z), 48, -3, "expo-out")   # their face between the claws', 's.shot(hit + 1.90, (X - 3.0, 2.4, Z + 8.0), (X + 0.2, 4.0, Z), 44, 2, "ease-in-out")',
                  "s.cut(hit + 1.92, (X - 7.0, 4.6, Z + 12.6), (X + 0.2, 2.6, Z - 1), 50, -5)   # and down it goes with them", 's.shot(hit + 2.76, (X - 5.8, 4.8, Z + 10.6), (X + 0.2, 0.8, Z - 1), 46, 0, "ease-in")', "s.cut(hit + 2.80, (-3, 2.6, 8), (1, 5, -26), 56, -3)",
                  "power.finish(hit + 2.74, (X, 1, Z), 30, cuts=False)", 's.shot(8.5, (-1, 2.2, 5.5), (0, 6, -26), 46, 2, "ease-in-out")', "s.end_film(8.1)   # stop while it is still beautiful"]
        elif falls:
            L += [wide[0], 's.shot(hit + 0.58, (-2, 2.8, 8), (0, 9, -30), 59, -2, "ease-out")', "s.cut(hit + 0.60, (X + 5.5, 3.4, Z + 11), (X - 0.3, 3.4, Z), 46, -4)   # now look at them: this is what the sentence is about", 's.shot(hit + 1.72, (X + 4.8, 2.8, Z + 9.6), (X - 0.2, 2.2, Z), 42, 0, "ease-out")',
                  *(["s.cut(hit + 1.75, (-1, 2.4, 7), (0, 8, -30), 58, 3)", *low[1:]] if sea or blocks & {"rift", "hydra", "creature", "tornado"} else ["s.last_look(hit + 1.75, C, 38, until=hit + 2.55)   # from above, down into the wound it left, with the caster small at its edge", face])]
        elif flies:
            if "ball" not in blocks or duel:
                L.append('seen = s.flying_shot("target", hit)   # the camera stands in their way and is driven back with them, before the burst, until they lie there: do not cut away from a blow')
            L += [wide[0].replace("hit + 0.02", "seen"), "s.portrait(seen, 1.2, power=0.8, turned=True)   # the winner is seen from behind: the light has to stand on that side", 's.shot(hit + 1.93, (-2, 3.0, 8.0), (0, 9, -30), 57, -1, "ease-out")',
                  "power.in_hand(hit + 1.85, 1.2)   # it is still in them", "s.last_face(hit + 1.95, (X, 0, Z), until=hit + 2.7)   # and their face, with the sea still falling behind them"] if sea else ['s.beaten_shot(seen, "target", until=hit + 2.03)   # who won, in one picture: the beaten one large in front, the winner across the broken ground', face]
        else:
            L += [*wide, *(low if sea or blocks & {"rift", "hydra", "creature", "tornado", "swarm", "dissolve"} else ["s.last_look(hit + 1.6, C, 38, until=hit + 2.5)   # from above, down into the wound it left, with the caster small at its edge", face])]
    L += ["s.save()", ""]
    return "\n".join(L)


# --- the check ---------------------------------------------------------------------------------------------------------------
# What counts as an answer to a word: calls in the script. A thing may also be painted or modelled, so its own name in the script counts too.
ANSWERS = {
    "ball": r"\.(?:ball|sun|nucleus|fireball|water_drop|orb)\(|[\"']orb[\"']", "cuts": r"\.(?:cut|cut_body|sever|slash\w*|ink_slash|screen_cut|arc_cut|whirl|feathers|swing|cleave|energy_blade|finish)\((?!hit|quiet)|\.(?:slash_storm|screen_cut|ink_slash|arc_cut|energy_blade|swing|feathers|cleave)\(", "charge": r"\.(?:charge|aura|light_ribbons|whirlpool|nucleus|pull)\(",
    "creature": r"\.(?:creature|hydra)\(|dragon|serpent", "hydra": r"\.(?:creature|hydra)\(", "rift": r"\.(?:rift|domain|ground_portal|whirlpool|black_hole)\(", "dissolve": r"\.(?:blink|flurry|dissolve|assemble|unmake|shatter_body|turns_into|bursts)\(", "turns_into": r"\.(?:turns_into|bursts)\(", "web": r"\.(?:web|spider_web|cord|wrap|threads)\(", "launch": r"\.(?:launch|send_flying|flying_shot)\(", "slam": r"\.(?:smash|turns_into|bursts|finish|crater_pit|upheaval|chasm|ruin|blast)\(",
    "explosion": r"\.(?:explosion|finish|hit|blast|fireball|bursts)\(", "crystals": r"\.(?:crystals?|encase|turns_into|throws|treasure)\(", "swarm": r"\.(?:swarm|assemble|feathers)\(|wings", "seal": r"\.(?:seal|shatter_seal|hydra|creature)\(", "liquid": r"\.(?:liquid|pour|ball|water_drop|water_body)\(", "encase": r"\.(?:encase|shatter_body|shatter)\(",
    "gunfire": r"\.gunfire\(", "bullet_hit": r"\.(?:bullet_hit|gunfire|window_breaks|car_crash)\(", "window_breaks": r"\.window_breaks\(", "cut_open": r"\.(?:cut_open|door_blown)\(", "ray": r"\.(?:ray|beam|breath|throw|shaft|cut_open|beam_line)\(", "door_blown": r"\.(?:door_blown|cut_open)\(", "car_crash": r"\.car_crash\(", "station_explodes": r"\.station_explodes\(", "real_explosion": r"\.(?:real_explosion|station_explodes|car_explodes|door_blown|rocket|grenade)\(", "nitro": r"\.(?:nitro|backfire)\(", "scrape": r"\.(?:scrape|cut_open|car_crash|hot_sparks|real_explosion|car_explodes|door_blown|gunfire|backfire)\(", "money": r"\.money\(|cash|money", "rotor_wash": r"\.rotor_wash\(", "police_lights": r"\.police_lights\(", "hydrant": r"\.hydrant\(", "rocket": r"\.rocket\(", "grenade": r"\.grenade\(", "burning": r"\.(?:burning|station_explodes|fire_run|fire_jet|car_crash|cut_open|car_explodes|real_explosion|rocket|grenade)\(", "wreck": r"\.(?:wreck|hydrant|gone|car_explodes|car_crash|door_blown|station_explodes|window_breaks)\(",
    "burnout": r"\.(?:burnout|smoke)\(", "fog": r"\.(?:fog|smoke|burnout)\(", "shaft": r"\.(?:shaft|god_rays|light_beam)\(", "light_beam": r"\.(?:light_beam|god_rays|headlights|shaft|rays)\(",
    "unmake": r"\.(?:unmake|dissolve|sever)\(", "giant_hand": r"\.giant_hand\(", "drag_under": r"\.(?:drag_under|giant_hand|roots|wrap)\(", "dark_matter": r"\.dark_matter\(", "ground_portal": r"\.(?:void|ground_portal|drag_under)\(", "roots": r"\.(?:roots|drag_under)\(", "great_wave": r"\.(?:great_wave|heave)\(", "domain": r"\.(?:domain|rift)\(", "breath": r"\.(?:breath|throw)\(", "time_stop": r"\.(?:time_stop|freeze|hitstop)\(",
}


def named(ask: str, script: str) -> list[tuple[str, str]]:
    """The words of a sentence that nothing in the scene's script answers: [(word, what already is that thing)]. It reads calls, it cannot see the picture."""
    q, out = heard(ask), []
    code = "\n".join(l.split("#")[0] for l in script.splitlines() if "prompt=" not in l)
    for e in q["elements"]:
        if e["word"] in ("gold", "golden", "rain", "raining", "shower") and re.search(r"\.(?:turns_into|bursts|throws|rains|giant|heap)\(", code):  # gold coins, a rain of money: the thing itself is the answer
            continue
        if e["name"] == "shadow" and e["word"] in ("black", "dark", "void") and re.search(r"\.(?:black_hole|void|rift)\(", code):
            continue
        if e["name"] == "light" and re.search(r"\.(?:light_beam|god_rays|headlights|shaft)\(", code):
            continue
        if not re.search(rf"element\(\s*[\"']{e['name']}", code) and not re.search(rf"[\"'][\w-]*{re.escape(e['name'])}", code):
            out.append((e["word"], f's.element("{e["name"]}")'))
    return out + unanswered(spoken(ask), code) + [(t["word"], t["how"]) for t in q["things"] if not re.search(ANSWERS.get(t["block"], rf"\.{t['block']}\("), code)]


def seen(data: dict, fps=20, gone=True) -> dict[str, list[tuple[float, float]]]:
    """How large every person is in the film: {name: [(seconds, part of the picture's height)]}, 0 where the camera does not show them or they are gone. It knows places, not what stands in front of them. `gone=False` counts a place on after its
    person is hidden: a cocoon or a block of ice then stands for them."""
    from .curves import compile_curve, sample
    cam = next((l for l in data["layers"] if l["kind"] == "camera" and isinstance(l.get("position"), list)), None)
    if not cam:
        return {}
    keys = lambda v: compile_curve([{"t": q[0], "v": q[1] if isinstance(q[1], list) else [q[1]], "ease": q[2] if len(q) > 2 else "smooth"} for q in v], len(v[0][1]) if isinstance(v[0][1], list) else 1)
    eye, aim, fov = keys(cam["position"]), keys(cam["lookAt"]), keys(cam["fov"]) if isinstance(cam.get("fov"), list) else None
    marks = {m["id"]: m["time"] for m in data["markers"]}
    home = {b["id"]: b.get("offset", [0, 0, 0]) for b in data["bindings"] if b.get("parent") == "root"}
    out, end = {}, (data.get("preview") or {}).get("out") or data["durationSeconds"]
    for a in (data.get("preview") or {}).get("actors") or []:
        who = a.get("binding")
        if who not in home:
            continue
        ways = [(marks.get(l.get("startMarker"), 0.0) + l.get("offsetSeconds", 0.0), keys(l["keys"])) for l in data["layers"] if l["kind"] == "path" and l["binding"] == who]
        on, rows = a.get("visible", [0, 1e9]), []
        for i in range(int(end * fps)):
            t = i / fps
            p = list(home[who])
            for t0, w in ways:
                p = [x + y for x, y in zip(p, sample(w, max(0.0, t - t0)))]
            e, l, f = sample(eye, t), sample(aim, t), sample(fov, t)[0] if fov else 60
            d, r = [x - y for x, y in zip(l, e)], [x - y for x, y in zip(p, e)]
            n = math.hypot(*d) or 1.0
            z = sum(x * y for x, y in zip(d, r)) / n
            half = math.tan(math.radians(f) / 2)
            off = math.sqrt(max(0.0, sum(x * x for x in r) - z * z)) / (z * half) if z > 0.5 else 9.0
            rows.append((t, round(5.4 * a.get("scale", 1.0) / (2 * z * half), 3) if off < 1.5 and (not gone or on[0] <= t <= min(on[1], (a.get("eaten") or {"at": [0, 1e9]})["at"][1])) else 0.0))
        out[who] = rows
    return out


def _held(rows, a, b, size, fps=20) -> float:
    """For how many seconds between a and b somebody is at least so large."""
    return sum(1 for t, h in rows if a <= t <= b and h >= size) / fps


def check(data: dict, moving: set[str], markers: dict, script: str = "") -> list[dict]:
    """What strong effects have and whether this one has it: [{what, has, try}]. `moving` = the assets that are flipbooks, `script` = the text of scene.py. It counts parts; it cannot see."""
    L, T = [l for l in data["layers"] if l["kind"] not in ("camera", "path", "pose", "sound")], data["durationSeconds"]
    if realstart.is_real(data, script):
        asked = (data.get("request") or {}).get("prompt", "")
        return realstart.check(data, moving, markers, script, named(asked, script) if asked and asked != data.get("title") else [])
    begin = lambda l: markers.get(l.get("startMarker"), 0.0) + l.get("offsetSeconds", 0.0)
    until = lambda l: begin(l) + (l.get("durationSeconds") or max(l.get("lifetimeSeconds", [0.5]) if isinstance(l.get("lifetimeSeconds"), list) else [0.5]))
    hit = next((t for w in ("hit", "impact", "slam", "strike", "boom", "blast") for m, t in sorted(markers.items(), key=lambda q: q[1]) if w in m), None)
    starts = sorted(begin(l) for l in L)
    thick = lambda t: sum(1 for q in starts if t - 0.05 <= q < t + 0.45)
    if hit is not None:  # a flame that reaches them at "hit" and blows up half a second later: what counts is the moment everything lands
        top = max((q for q in starts if hit < q < hit + 1.6), key=thick, default=hit)
        hit = top + 0.05 if thick(top) > 1.6 * max(thick(hit), 6) else hit
    if hit is None:  # the moment most things begin at
        hit = max(starts, key=lambda t: sum(1 for q in starts if t <= q < t + 0.25), default=T / 2)
    alive = {"river", "strand", "swarm", "surface", "spine", "liquid", "ribbon"}
    lives = [l for l in L if l["kind"] in alive or l.get("asset") in moving or l.get("skin") in moving or l.get("scroll")]
    flat = [l for l in L if l["kind"] == "shape" and not l.get("asset") and not l.get("skin") and l.get("shape", "Block") in ("Block", "Cylinder", "Wedge")]
    burst = [l for l in L if hit - 0.05 <= begin(l) < hit + 0.45]
    before = [l for l in L if hit - 0.32 <= begin(l) < hit - 0.02]
    after = [l for l in L if until(l) > hit + 1.2 and l["kind"] not in ("post",)]
    cams = [l for l in data["layers"] if l["kind"] == "camera"]
    turns = sum(len(l.get("position", [])) if isinstance(l.get("position"), list) else 1 for l in cams)
    lights, kinds = [l for l in L if l["kind"] == "light"], {l["kind"] for l in burst}
    dim = any(l["kind"] == "post" and hit - 0.8 <= begin(l) <= hit for l in L)
    row = lambda what, has, fix: {"what": what, "has": bool(has), "try": fix}
    people, shells = seen(data), any(re.match(r"cocoon|wrap|encase|ice-block", l["id"]) for l in L)
    halves = any(l["id"].startswith("half-") for l in L)  # somebody who falls in two is still there to be seen
    if shells or halves:
        people = {w: [(t, max(h, k) if t < hit + (1.1 if halves else 0.05) else h) for (t, h), (_, k) in zip(q, seen(data, gone=False)[w])] for w, q in people.items()}
    took = {w: min((begin(l) for l in L if l["id"].startswith(f"{w}-drawn-")), default=hit) for w in people}   # a hole takes them before it bursts: then that is their moment
    near = {w: _held(q, took[w] - 0.9, took[w] + 1.1, 0.32) for w, q in people.items()}
    best = max(near, key=near.get, default=None)
    large = max((h for w, q in people.items() for t, h in q if took[w] - 0.9 <= t <= took[w] + 1.1), default=0.0)
    later = max((_held(q, hit + 0.25, hit + 3.0, 0.14) for q in people.values()), default=0.0)
    asked = (data.get("request") or {}).get("prompt", "")
    lost = named(asked, script) if script else []
    code = "\n".join(l.split("#")[0] for l in script.splitlines() if "prompt=" not in l)
    return [
        *([row("everything their sentence names is in the scene" + (": nothing here is \"" + '", "'.join(w for w, _ in lost) + '"' if lost else ""), not lost, "; ".join(h for _, h in lost))] if script and asked and asked != data.get("title") else []),
        *[row(f"the {f['name']} is used: \"{f['word']}\" calls for it, and nothing in the scene has it", False, f["line"].split("   #")[0] + (" (" + f["line"].split("   # ")[1] + ")" if "   # " in f["line"] else ""))
          for f in (features(asked)[0] if asked and asked != data.get("title") else []) if not any(l["kind"] in f["kinds"] for l in L) and not (script and re.search(f["used"], code) and not (f["kinds"] == ("liquid",)))],
        row(f"surfaces that move: simulated fluids, flipbooks, streams, swarms ({len(lives)} of {len(L)} layers)", len(lives) >= max(4, 0.12 * len(L)) or re.search(r"\.(?:turns_into|bursts|throws|drawn_in)\(", code), 'power = s.element("fire"), then power.cut / charge / hit; s.fluid with s.film; s.swarm; s.web; s.light_ribbons'),
        row("no bare blocks standing in for light, blood or threads" + (f" ({len(flat)} found)" if flat else ""), len(flat) <= 1, "s.cord and s.web for threads, power.trail for streams, s.breath and s.ray for beams"),
        row("something gathers before the hit", hit > 0.9 and any(begin(l) < hit - 0.8 for l in L), "power.charge(at, seconds, who), s.pull, s.light_ribbons, s.seal, s.whirlpool"),
        row("a quiet, dark breath right before the hit", dim and len(before) <= max(6, len(burst)), "s.dim(hit - 0.35, 0.35), one s.star, nothing else starting"),
        row(f"many different things in the first half second of the hit ({len(burst)} layers of {len(kinds)} kinds)", len(burst) >= 12 and len(kinds) >= 5, "power.finish(hit, where), or s.ink_frame, s.explosion, s.feathers, s.ring, s.rays, s.debris together"),
        row("a drawn or inverted impact frame", any(l["id"].startswith(("ink-frame", "invert", "impact")) or l.get("invert") for l in L) or any(l["kind"] == "post" and l.get("flash") for l in burst), "s.ink_frame(hit, where), once or twice in the whole film"),
        row(f"light that falls on the ground and the people ({len(lights)} lights)", len(lights) >= max(2, T / 2.5), "s.light(at, seconds, where, power, reach) with every big thing"),
        row("the ground is hurt", any(re.match(r"crater|slab|crust|chasm|scar|veins|spike|crack|debris|dent|pit|splash|ripple|foam|frost", l["id"]) or l["kind"] in ("debris", "fracture") for l in L if begin(l) >= hit - 0.1), "s.crater_pit, s.debris, s.veins, s.scar"),
        row(f"something goes on after it ({max(0.0, max((until(l) for l in after), default=hit) - hit):.1f} s)", len(after) >= 4 and T - hit >= 1.4, "leave 1.5 to 3 s: s.embers, s.mist, s.scar, a second smaller burst, s.last_look(hit + 1.5, where)"),
        row(f"a camera that directs ({turns} places in {T:g} s)", turns >= max(3, T / 2.2), "s.shot every 0.6 to 1.5 s, and s.cut one frame after the hit to a lower, wider place"),
        row("everybody who is seen is dressed", all(x.get("classic") or x.get("wears") or x.get("outfit") for x in [*(data.get("preview", {}).get("actors") or []), *([data["preview"]["character"]] if data.get("preview", {}).get("character") else [])] if x.get("visible", [0, 1])[1] > 0 and not (x.get("binding") or "").startswith("ghost")),
            's.look_of(outfit="swordsman"), s.victim(name, where, outfit="demon"): a real avatar with clothes, a face and hair'),
        *([row(f"the one who is hit is seen close while it happens (at most {large * 100:.0f} % of the picture's height, {near[best]:.1f} s of it large)", near[best] >= 0.3, f'end = s.hit_shot(hit, "{best}") and the wide shot only at `end`; or `power.send_flying("{best}", hit)` and `seen = s.flying_shot("{best}", hit)`: they are thrown at the camera before the burst; or a shot of your own in which they fill a third of the picture for 0.3 s'),
           row("we see what became of them", later >= 0.3 or any(re.match(r"half-|left-of|body-breaks|.*-drawn-", l["id"]) for l in L), f"after the hit show them once more for 0.4 s: falling in two (power.sever), eaten (power.unmake), thrown (power.send_flying), going under, or s.left_behind('{best}', hit + 0.2): something they wore falls and lies there")] if best else []),
        *([row(f"nothing is a flat picture that lies there like a sticker: {'; '.join(bad[:3])}", False, "s.dark_matter(at, seconds, where, 'hydra' | 'dragon' | 'hand' | 'man' | 'pool' | 'strokes', size) for a shadow or a thing, s.void for a hole one looks into, s.liquid for a pool; if it must stay a picture, put effects on it: s.motes, s.smoke, s.light over it, s.debris, and the same picture two or three times at different heights")] if (bad := stickers(data)) else []),
        *([row(f"nothing hangs in the air over the open ground, and nothing solid only fades away: {'; '.join(bad[:3])}", False, "let it end on its own: s.crystal and s.debris melt, shrink or sink by themselves (ending=); put marks on the ground before the crater opens")] if (bad := hanging(data)) else []),
        row("the picture shakes when it lands", any("shake" in l["id"] or l.get("shake") for l in data["layers"]), "s.shake(hit, 1.5, 0.7), s.punch(hit)"),
    ]


__all__ = ["GROUPS", "THINGS", "heard", "starter", "check", "features", "named", "pick"]
