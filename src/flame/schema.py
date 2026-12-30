"""The authoring contract. `flame schema` exports it as JSON Schema (docs/effect.schema.json)."""
from __future__ import annotations

from . import SCHEMA_VERSION
from .curves import EASES

ID = {"type": "string", "pattern": "^[a-z][a-z0-9]*(-[a-z0-9]+)*$", "maxLength": 64}
TEXT = {"type": "string", "maxLength": 4000}
BOOL = {"type": "boolean"}
HEX = {"type": "string", "pattern": "^#[0-9a-fA-F]{6}$"}


def num(lo=-1e5, hi=1e5):
    return {"type": "number", "minimum": lo, "maximum": hi}


def integer(lo, hi):
    return {"type": "integer", "minimum": lo, "maximum": hi}


def arr(item, lo, hi=None):
    return {"type": "array", "items": item, "minItems": lo, "maxItems": hi or lo}


def obj(props, required=()):
    return {"type": "object", "properties": props, "required": list(required), "additionalProperties": False}


VEC3 = arr(num(), 3)
TIME = {"anyOf": [num(-60, 600), {"type": "string", "maxLength": 80}]}
EASE = {"enum": [*EASES, "monotone"]}


def key(value):
    return {"anyOf": [
        {"type": "array", "prefixItems": [TIME, value, EASE], "minItems": 2, "maxItems": 3, "items": False},
        obj({"t": TIME, "v": value, "ease": EASE,
             "in": {"anyOf": [num(), arr(num(), 1, 3)]}, "out": {"anyOf": [num(), arr(num(), 1, 3)]}}, ["t", "v"])]}


def track(value, most=64):
    """A constant, or keys [[time, value, ease], ...]. Times are seconds from layer start, or marker offsets."""
    return {"anyOf": [value, {"type": "array", "items": key(value), "minItems": 1, "maxItems": most}]}


def life_keys(value):
    """Curve over a particle's normalized life."""
    return {"anyOf": [value, {"type": "array", "minItems": 2, "maxItems": 20, "items": {
        "type": "array", "prefixItems": [num(0, 1), value], "minItems": 2, "maxItems": 2, "items": False}}]}


N01, POS = num(0, 1), num(0, 2048)
RANGE = lambda lo, hi: {"anyOf": [num(lo, hi), arr(num(lo, hi), 2)]}

COMMON = {
    "id": ID, "kind": {"type": "string"}, "label": TEXT, "note": TEXT, "enabled": BOOL,
    "binding": ID, "space": {"enum": ["world", "local"]}, "offset": VEC3, "rotation": VEC3,
    "startMarker": ID, "cutMarker": ID, "offsetSeconds": num(-60, 600), "durationSeconds": num(0.001, 600),
    "endMarker": ID, "endOffsetSeconds": num(-60, 600),
    "priority": integer(-100, 100), "importance": integer(0, 10), "flash": BOOL,
    "modes": {"type": "array", "items": {"enum": ["cinematic", "gameplay"]}, "minItems": 1, "maxItems": 2},
    "preset": ID, "sunken": num(0, 500), "hold": {"type": "array", "items": arr(num(0, 600), 2), "minItems": 1, "maxItems": 12},
}

EMISSION = {
    "asset": ID, "color": life_keys(HEX), "lifetimeSeconds": RANGE(0.02, 20), "speed": RANGE(-500, 500),
    "spreadDegrees": arr(num(0, 180), 2), "drag": num(0, 50), "acceleration": VEC3, "size": life_keys(num(0, 200)),
    "opacity": life_keys(N01), "squash": life_keys(num(-3, 3)), "rotationDegrees": RANGE(-360, 360),
    "rotationSpeed": RANGE(-2000, 2000), "lightEmission": N01, "lightInfluence": N01, "brightness": num(0, 20),
    "velocityInheritance": N01, "zOffset": num(-20, 20),
    "orientation": {"enum": ["FacingCamera", "FacingCameraWorldUp", "VelocityParallel", "VelocityPerpendicular"]},
    "emitter": obj({"shape": {"enum": ["Box", "Sphere", "Cylinder", "Disc"]}, "size": VEC3, "partial": N01,
                    "surface": BOOL, "inward": BOOL}, ["shape", "size"]),
}

BALLISTIC = {
    "speed": RANGE(0, 500), "spreadDegrees": num(0, 180), "gravity": num(-500, 500), "drag": num(0, 50),
    "spin": RANGE(0, 3000), "staggerSeconds": num(0, 5), "lifetimeSeconds": RANGE(0.05, 30), "floor": num(-500, 500),
    "outward": num(0, 1), "fadeFraction": N01, "hole": arr(num(-1000, 1000), 4, 5), "ending": {"enum": ["shrink", "melt", "sink"]}, "hang": BOOL,
}
SURFACE = {"material": {"enum": ["Neon", "SmoothPlastic", "Basalt", "Slate", "Rock", "Glass", "ClearGlass", "Ice", "Metal", "ForceField",
                                 "CrackedLava", "Granite", "DiamondPlate", "Wood", "WoodPlanks", "Concrete", "Plaster", "Fabric", "Leather", "Ground", "Grass", "Mud", "Plastic"]}}
COLOR_T, SCALAR_T = track(HEX), track(num())
PLAIN = {"type": "string", "maxLength": 40000}
PACKED = {"pts": PLAIN, "low": VEC3, "span": VEC3}  # written by flame.points: places as short text

KINDS: dict[str, tuple[dict, list[str]]] = {
    "burst": ({**EMISSION, "count": integer(0, 400)}, ["count"]),
    "stream": ({**EMISSION, "rate": track(num(0, 400))}, ["rate", "durationSeconds|endMarker"]),
    "card": ({"asset": ID, "blend": {"enum": ["additive", "alpha"]}, "faceCamera": BOOL,
              "size": track({"anyOf": [POS, arr(POS, 2)]}), "opacity": track(N01), "color": COLOR_T,
              "spin": SCALAR_T, "move": track(VEC3), "brightness": track(num(0, 20)), "zOffset": num(-20, 20), "play": SCALAR_T, "axial": BOOL, "pick": BOOL, "lit": N01},
             ["asset", "size", "durationSeconds|endMarker"]),
    "shape": ({"opensFloor": num(0, 500), "opensLength": num(0, 1000), "edgeGlow": track(num(0, 20)), "edgeColor": COLOR_T, "edgeWidth": num(0.0005, 20), "asset": ID, "shape": {"enum": ["Ball", "Block", "Cylinder", "Wedge"]}, **SURFACE,
               "size": track({"anyOf": [POS, VEC3]}), "opacity": track(N01), "color": COLOR_T, "spin": SCALAR_T,
               "spinAxis": VEC3, "move": track(VEC3), "castShadow": BOOL, "skin": ID, "blend": {"enum": ["alpha", "additive"]}, "brightness": track(num(0, 20)), "scroll": track(arr(num(), 2)), "play": SCALAR_T, "faceCamera": BOOL}, ["size", "durationSeconds|endMarker"]),
    "orbit": ({"edgeGlow": track(num(0, 20)), "edgeColor": COLOR_T, "edgeWidth": num(0.0005, 20), "count": integer(1, 80), "asset": ID, "shape": {"enum": ["Ball", "Block", "Wedge"]}, **SURFACE,
               "radiusRange": arr(num(0.1, 500), 2), "heightJitter": num(0, 50), "sizeRange": arr(num(0.02, 50), 2),
               "delayRange": arr(num(0, 10), 2), "groundDrop": num(-200, 200), "groundSpread": num(0, 200),
               "vanishRadius": num(0, 100), "angularSpread": arr(num(0.1, 5), 2), "stretch": num(0.1, 20), "tumble": RANGE(0, 2000),
               "lift": track(num(0, 1)), "radius": track(num(0, 20)), "angle": SCALAR_T, "lag": track(num(0, 1)),
               "opacity": track(N01), "color": COLOR_T, "tint": arr(HEX, 1, 6), "skin": ID, "keepShape": BOOL, "variants": {"type": "array", "items": ID, "maxItems": 6}},
              ["count", "radiusRange", "sizeRange", "durationSeconds|endMarker"]),
    "debris": ({"edgeGlow": track(num(0, 20)), "edgeColor": COLOR_T, "edgeWidth": num(0.0005, 20), "count": integer(1, 80), "asset": ID, "shape": {"enum": ["Ball", "Block", "Wedge"]}, **SURFACE, **BALLISTIC,
                "sizeRange": arr(num(0.02, 50), 2), "originRadius": num(0, 200), "stretch": num(0.1, 20),
                "color": COLOR_T, "tint": arr(HEX, 1, 6), "direction": VEC3, "skin": ID, "keepShape": BOOL, "variants": {"type": "array", "items": ID, "maxItems": 6}},
               ["count", "sizeRange", "speed", "lifetimeSeconds"]),
    "fracture": ({"edgeGlow": track(num(0, 20)), "edgeColor": COLOR_T, "edgeWidth": num(0.0005, 20), "molten": BOOL, "asset": ID, **SURFACE, **BALLISTIC, "separate": num(0, 200), "keepWhole": {"type": "array", "items": ID, "maxItems": 64},
                  "color": COLOR_T, "seamColor": COLOR_T, "pieceLimit": integer(1, 64), "scale": num(0.01, 100),
                  "secondaryDelaySeconds": num(0, 10), "holdSeconds": num(0, 60), "skin": ID, "seamSkin": ID, "open": track(num(0, 500)), "hinge": SCALAR_T,
                  "crackSeconds": num(0, 60), "seamGlow": track(num(0, 20)), "crackDirection": VEC3, "hingeAxis": VEC3}, ["asset", "lifetimeSeconds"]),
    "bolt": ({"to": {"anyOf": [ID, VEC3]}, "fromRadius": num(0, 100), "segments": integer(2, 64), "roughness": num(0, 2),
              "scales": integer(1, 6), "branches": integer(0, 12), "branchDepth": integer(0, 3), "branchLength": num(0, 1),
              "branchAngleDegrees": num(0, 120), "attraction": N01, "strands": integer(1, 8), "strandSpread": num(0, 360),
              "variants": integer(1, 8), "restrikeRate": num(0, 30), "bow": num(-3, 3), "width": track(num(0, 20)),
              "haloWidth": num(0, 40), "haloOpacity": N01, "color": COLOR_T, "haloColor": COLOR_T,
              "opacity": track(N01), "reveal": track(N01), "asset": ID, "jitter": num(0, 5), "sweep": SCALAR_T},
             ["to", "durationSeconds|endMarker"]),
    "ribbon": ({"asset": ID, "path": {"enum": ["auto", "mesh", "beams"]}, "length": num(0.1, 200), "width": track(num(0, 100)),
                "segments": integer(4, 64), "across": integer(1, 12), "tiles": num(0.05, 20), "taper": N01,
                "heading": VEC3, "curl": SCALAR_T, "curlBias": num(0, 4), "roll": SCALAR_T, "twist": SCALAR_T,
                "waveDegrees": num(0, 120), "waves": num(0, 6), "sway": num(0, 90), "ripple": num(0, 3), "ripples": num(0, 12),
                "shapePhase": SCALAR_T, "flow": SCALAR_T, "tear": track(num(0, 2)), "tearGap": num(0, 50),
                "tearTwist": num(-1080, 1080), "drift": track(VEC3), "reveal": track(N01), "opacity": track(N01),
                "color": COLOR_T, "rimColor": COLOR_T, "rimWidth": num(0, 5), "blend": {"enum": ["additive", "alpha"]},
                "brightness": num(0, 20)},
               ["length", "width", "durationSeconds|endMarker"]),
    "surface": ({"asset": ID, "accent": ID, "path": {"enum": ["auto", "mesh", "beams"]}, "segments": integer(4, 160), "across": integer(2, 64),
                 "poses": {"type": "object", "minProperties": 1, "propertyNames": ID, "additionalProperties": arr(arr(VEC3, 3, 14), 2, 6)},
                 "pose": {"type": "array", "minItems": 1, "maxItems": 40, "items": {"type": "array", "prefixItems": [TIME, ID, EASE], "minItems": 2, "maxItems": 3, "items": False}},
                 "folds": {"type": "array", "maxItems": 8, "items": obj({"amount": num(-50, 50), "along": num(-20, 20), "across": num(-20, 20), "skew": num(-20, 20), "speed": num(-20, 20),
                           "phase": num(-10, 10), "sharp": num(0, 1), "direction": VEC3}, ["amount", "along", "across", "direction"])},
                 "pins": {"type": "array", "maxItems": 12, "items": arr(num(-1, 2), 3)},
                 "strain": obj({"from": arr(num(0, 1), 2), "to": arr(num(0, 1), 2), "width": num(0.005, 1), "lift": VEC3}, ["from", "to", "width"]),
                 "seams": obj({"roughness": num(0, 0.2), "stretch": arr(num(0.05, 20), 2), "edgeColor": HEX, "edgeSeconds": num(0.01, 10)}),
                 "patches": {"type": "array", "maxItems": 14, "items": obj({"id": ID, "at": arr(num(-0.5, 1.5), 2), "from": arr(num(0, 1), 2), "release": TIME, "delay": num(0, 5), "drift": VEC3,
                             "axis": VEC3, "spin": num(-1000, 1000), "peel": num(-10, 10), "settle": num(0, 20), "fade": arr(num(0, 60), 2),
                             "pull": obj({"to": VEC3, "after": num(0, 20), "seconds": num(0.05, 20)}, ["to", "after", "seconds"])}, ["id", "at", "release"])},
                 "shapePhase": SCALAR_T, "flow": SCALAR_T, "spread": track(num(0.001, 1)), "tension": track(num(0, 2)), "opacity": track(N01), "color": COLOR_T,
                 "accentColor": COLOR_T, "accentBrightness": track(num(0, 20)), "accentTiles": arr(num(0.05, 20), 2), "brightness": num(0, 20), "rimWidth": num(0, 1), "rimColor": COLOR_T,
                 "glass": num(0, 1), "foldGlow": track(num(0, 20)), "burn": track(num(0, 3)), "burnColor": COLOR_T, "burnFrom": arr(num(0, 1), 2)},
                ["asset", "poses", "pose", "durationSeconds|endMarker"]),
    "spine": ({"asset": ID, "skin": ID, "finSkin": ID, "bellySkin": ID, "mouthSkin": ID, "path": {"type": "array", "items": VEC3, "minItems": 3, "maxItems": 40}, "side": {"anyOf": [VEC3, {"const": "up"}]}, "length": num(1, 1000), "segments": integer(4, 80),
               "travel": track(num(-2000, 2000)), "jaw": track(num(-30, 120)), "headTurn": track(VEC3), "roll": SCALAR_T, "sway": SCALAR_T, "swayAmount": num(0, 20), "swayWaves": num(0, 6),
               "finLag": num(0, 2), "heaveAmount": num(0, 20), "heaveWaves": num(0, 6), "inked": BOOL, "drag": num(0, 2), "dragLimit": num(0, 100), "finGlow": num(0, 5),
               "shapes": {"type": "object", "minProperties": 2, "propertyNames": ID, "additionalProperties": {"type": "array", "items": VEC3, "minItems": 3, "maxItems": 40}},
               "shapeKeys": {"type": "array", "minItems": 1, "maxItems": 40, "items": {"type": "array", "prefixItems": [TIME, ID, EASE], "minItems": 2, "maxItems": 3, "items": False}},
               "whiskers": {"type": "array", "maxItems": 8, "items": obj({"at": VEC3, "dir": VEC3, "bend": VEC3, "length": num(0.1, 500), "lag": num(0, 2), "curl": num(0, 2), "waves": num(0, 6), "speed": num(-10, 10), "phase": num(-10, 10), "width": num(0.01, 20), "jaw": BOOL}, ["at", "dir", "length"])},
               "hideColor": HEX, "markGlow": track(num(0, 20)), "markColor": COLOR_T, "mouthGlow": track(num(0, 20)), "mouthColor": COLOR_T, "pulse": SCALAR_T, "pulseWidth": num(0.1, 100), "pulseSwell": num(0, 2), "pulseColor": COLOR_T, "pulseStrength": track(num(0, 20)), "opacity": track(N01), "color": COLOR_T},
              ["asset", "path|shapes", "length", "travel", "durationSeconds|endMarker"]),
    "highlight": ({"color": COLOR_T, "outline": COLOR_T, "opacity": track(N01), "outlineOpacity": track(N01)}, ["binding", "durationSeconds|endMarker"]),
    "wreck": ({"burnt": track(N01), "heat": track(num(0, 20)), "move": track(VEC3), "turn": track(VEC3), "soot": arr(HEX, 1, 6), "gone": BOOL, "shatter": BOOL, "dent": num(0, 4), "crush": arr(num(-1, 1), 4, 5), "swap": ID,
               "loose": {"type": "array", "maxItems": 24, "items": obj({"names": {"type": "array", "items": TEXT, "minItems": 1, "maxItems": 12}, "move": track(VEC3, 400), "turn": track(VEC3, 400), "gone": BOOL}, ["names"])}},
              ["binding", "durationSeconds|endMarker"]),
    "trail": ({"to": ID, "asset": ID, "color": life_keys(HEX), "opacity": life_keys(N01), "widthScale": life_keys(num(0, 10)),
               "trailSeconds": num(0.02, 20), "minLength": num(0, 10), "blend": {"enum": ["additive", "alpha"]},
               "brightness": num(0, 20), "faceCamera": BOOL}, ["to", "trailSeconds", "durationSeconds|endMarker"]),
    "strand": ({"to": {"anyOf": [ID, VEC3]}, "asset": ID, "width": track(num(0, 400)), "taper": arr(num(0, 8), 2), "point": arr(N01, 2), "flare": num(0, 8), "tile": num(0.05, 400), "flow": num(-200, 200), "phase": num(-100, 100),
                "sag": track(num(-60, 60)), "bow": num(-60, 60), "sway": num(0, 30), "swayRate": num(0, 20), "pluck": track(num(0, 10)), "spiral": VEC3, "reveal": track(N01), "loose": track(N01), "cutAt": N01, "pieces": integer(2, 24),
                "opacity": track(N01), "color": COLOR_T, "brightness": num(0, 20), "blend": {"enum": ["additive", "alpha"]}, "lit": N01, "zOffset": num(-20, 20)}, ["to", "asset", "durationSeconds|endMarker"]),
    "river": ({"asset": ID, "wear": {"type": "array", "items": ID, "maxItems": 6}, "width": track(num(0, 100)), "widthScale": life_keys(num(0, 10)), "opacity": life_keys(N01), "color": life_keys(HEX), "lifeSeconds": num(0.05, 10),
               "tile": num(0.05, 400), "flow": num(-200, 200), "phase": num(-100, 100), "drift": VEC3, "sway": num(0, 30), "tipSeconds": num(0, 5), "pieces": integer(3, 24), "brightness": num(0, 20), "blend": {"enum": ["additive", "alpha"]}, "lit": N01, "zOffset": num(-20, 20)},
              ["asset", "lifeSeconds", "durationSeconds|endMarker"]),
    "swarm": ({"asset": ID, "count": integer(8, 4000), "forms": {"type": "object", "minProperties": 1, "maxProperties": 12, "propertyNames": ID, "additionalProperties": {"anyOf": [
                   obj({"kind": {"const": "points"}, **PACKED, "mid": VEC3, "spin": num(-3000, 3000), "axis": VEC3}, ["kind", "pts", "low", "span"]),
                   obj({"kind": {"const": "body"}, **PACKED, "part": PLAIN, "binding": ID}, ["kind", "pts", "low", "span", "part", "binding"]),
                   obj({"kind": {"const": "along"}, **PACKED, "path": {"type": "array", "items": VEC3, "minItems": 3, "maxItems": 40}, "side": VEC3, "length": num(0.1, 2000), "wrap": BOOL, "sway": num(0, 50), "waves": num(0, 10), "speed": num(-10, 10)}, ["kind", "pts", "low", "span", "path", "length"]),
                   obj({"kind": {"const": "scatter"}, "reach": num(0, 2000), "lift": num(-500, 500), "fall": num(-500, 500), "out": num(0, 10)}, ["kind", "reach"])]}},
               "shapeKeys": {"type": "array", "minItems": 1, "maxItems": 40, "items": obj({"at": TIME, "form": ID, "seconds": num(0, 60), "stagger": num(0, 0.95), "order": {"enum": ["random", "rise", "fall", "out", "in", "head", "tail", "left", "right"]}, "ease": EASE,
                             "bundle": N01, "coil": num(0, 200), "ropes": integer(1, 40), "turns": num(-20, 20), "stir": num(0, 100), "bow": num(-300, 300)}, ["at", "form"])},
               "travel": track(num(-3000, 3000)), "alive": num(0, 20), "grain": num(0.05, 500), "appear": num(0, 20), "vanish": num(0, 20), "sizeRange": arr(num(0.005, 20), 2), "size": track(num(0, 20)), "stretch": num(0, 1), "longest": num(1, 60),
               "color": COLOR_T, "hotColor": COLOR_T, "hotSpeed": num(0.1, 2000), "tint": arr(HEX, 1, 6), "opacity": track(N01), "brightness": track(num(0, 20)), "twinkle": N01}, ["forms", "shapeKeys", "count", "durationSeconds|endMarker"]),
    "chain": ({"to": ID, "links": integer(3, 60), "linkSize": VEC3, **SURFACE, "ringRadius": num(0.1, 100), "ringTurns": num(0, 6),
               "arc": num(-50, 50), "ringShare": num(0.05, 0.95), "reveal": track(N01), "slack": track(num(0, 2)),
               "tighten": track(num(0.05, 4)), "scatter": track(num(0, 1)), "color": COLOR_T, "opacity": track(N01)},
              ["to", "links", "durationSeconds|endMarker"]),
    "light": ({"brightness": track(num(0, 100)), "range": track(num(0, 60)), "color": COLOR_T, "shadows": BOOL},
              ["brightness", "range", "durationSeconds|endMarker"]),
    "post": ({"brightness": track(num(-1, 1)), "contrast": track(num(-1, 1)), "saturation": track(num(-1, 1)),
              "tint": COLOR_T, "zoom": track(num(0, 1)), "split": track(num(0, 0.2)), "exposure": track(num(0, 8))}, ["durationSeconds|endMarker"]),
    "volume": ({"asset": ID, "mode": {"enum": ["trail", "flow", "fog", "beam"]}, "flow": ID, "count": integer(4, 400), "lifeSeconds": num(0.1, 30), "pieceSize": arr(num(0.05, 200), 2), "reach": num(0.1, 500), "area": VEC3, "follow": BOOL,
                "launch": VEC3, "scatter": num(0, 4), "spread": num(0, 100), "drag": num(0, 50), "rise": num(-100, 100), "wind": VEC3, "swirl": num(0, 50), "grain": num(0.1, 500), "floor": num(-500, 500), "shadow": num(0, 10), "thins": num(0, 0.99), "burst": BOOL, "swell": num(0.2, 60),
                "shadeColor": HEX, "heatSeconds": num(0, 30), "sunlit": N01, "body": N01, "rate": track(N01), "size": track(num(0, 20)), "opacity": track(N01), "color": COLOR_T, "glow": track(num(0, 20)), "glowColor": COLOR_T,
                "lamps": {"type": "array", "maxItems": 6, "items": obj({"binding": ID, "offset": VEC3, "toward": VEC3, "to": ID, "color": HEX, "power": track(num(0, 50)), "range": num(0.5, 1000), "cone": num(1, 180), "bars": num(0, 60), "dims": num(0, 5)}, ["range"])}},
               ["asset", "mode", "count", "pieceSize", "durationSeconds|endMarker"]),
    "liquid": ({"asset": ID, "size": num(0.05, 500), "facets": {"enum": ["flat", "cubes"]}, "tear": num(0, 2), "time": track(num(0, 60)), "opacity": track(N01), "foam": num(0, 3), "glow": track(num(0, 10)), "deepColor": COLOR_T, "midColor": COLOR_T, "lightColor": COLOR_T, "foamColor": COLOR_T, "glowColor": COLOR_T},
               ["asset", "durationSeconds|endMarker"]),
    "lens": ({"shape": {"enum": ["hole", "front"]}, "radius": track(num(0, 500)), "strength": track(num(-3, 3)), "width": track(num(0.01, 100)), "twist": track(num(-20, 20))}, ["radius", "strength", "durationSeconds|endMarker"]),
    "camera": ({"position": track(VEC3, 6000), "lookAt": track(VEC3, 6000), "fov": track(num(5, 110), 6000), "weight": track(N01),
                "shake": track(num(0, 5), 6000), "shakeTurn": track(num(0, 15)), "roll": track(num(), 6000), "collide": BOOL, "handheld": num(0, 6)}, ["durationSeconds|endMarker"]),
    "pose": ({"clip": ID, "weight": track(N01), "rate": num(0.05, 10), "mask": {"type": "array", "items": TEXT, "maxItems": 40},
              "additive": BOOL}, ["clip"]),
    "reach": ({"chain": {"enum": ["left-hand", "right-hand", "left-foot", "right-foot"]}, "to": {"anyOf": [ID, VEC3]},
               "pole": VEC3, "weight": track(N01)}, ["chain", "to", "durationSeconds|endMarker"]),
    "path": ({"keys": {"type": "array", "minItems": 2, "maxItems": 6000, "items": key(VEC3)}, "from": ID, "bank": num(-5, 5),
              "face": BOOL, "turn": track(VEC3, 6000), "hoverAmount": track(num(0, 5)), "hover": obj({"move": VEC3, "turn": VEC3, "seconds": num(0.1, 60), "phase": num(-100, 100)}, ["move", "seconds"])}, ["keys", "durationSeconds|endMarker"]),
    "spring": ({"stiffness": num(1, 2000), "damping": num(0.05, 4), "limitDegrees": num(0, 120),
                "joints": {"type": "array", "items": TEXT, "minItems": 1, "maxItems": 40}},
               ["joints", "durationSeconds|endMarker"]),
}
VFX_KINDS = ["burst", "stream", "card", "shape", "orbit", "debris", "fracture", "bolt", "ribbon", "surface", "spine", "highlight", "wreck", "trail", "strand", "river", "swarm", "chain", "liquid", "volume", "lens", "light", "post"]
MOTION_KINDS = ["pose", "reach", "path", "spring"]
EMITTERS = {"burst", "stream"}
BASE_KINDS = (*MOTION_KINDS, "camera")  # what the base plays by itself; every other kind is drawn by Flame FX
BALLISTIC_KINDS = {"debris", "fracture"}
# Kinds whose end time is derived when the author does not give one.
SELF_TIMED = {"burst", "debris", "fracture", "pose"}

BINDING = obj({"id": ID, "kind": {"enum": ["transform", "attachment", "character", "rig", "target", "camera", "prop"]},
               "label": TEXT, "required": BOOL, "follow": {"enum": ["continuous", "once"]},
               "onMissing": {"enum": ["cancel", "freeze", "fade", "fallback"]}, "fallback": VEC3, "allowDrive": BOOL,
               "part": TEXT, "parent": ID, "offset": VEC3, "rotation": VEC3}, ["id", "kind"])
ASSET = obj({"id": ID, "label": TEXT, "recipe": ID, "resolution": integer(16, 2048), "params": {"type": "object"},
             "source": TEXT, "hollow": arr(num(-1, 2), 3), "brush": obj({"soft": num(0, 1), "pixels": integer(0, 256), "facets": integer(0, 128), "cubes": integer(0, 128)}, []), "palette": arr(HEX, 2, 8), "values": {"type": "object", "maxProperties": 40, "additionalProperties": num()}, "origin": TEXT, "license": TEXT, "quality": {"type": "object"}, "fallback": TEXT}, ["id"])
MARKER = {"anyOf": [obj({"id": ID, "label": TEXT, "time": num(0, 600)}, ["id", "time"]),
                    obj({"id": ID, "label": TEXT, "after": ID, "offsetSeconds": num(-600, 600)}, ["id", "after"])]}
REQUEST = obj({"prompt": {"type": "string", "maxLength": 20000}, "keep": {"type": "array", "items": TEXT, "maxItems": 40},
               "references": {"type": "array", "items": TEXT, "maxItems": 20}, "traits": {"type": "array", "items": TEXT, "maxItems": 20},
               "assumptions": {"type": "array", "items": TEXT, "maxItems": 40}, "palette": {"type": "object"}, "hardware": TEXT})
SCENE = obj({k: TEXT for k in ("firstShape", "anticipation", "mainImpact", "quietBefore", "aftermath", "viewers", "assets")})


def layer_schema(kind: str) -> dict:
    props, req = KINDS[kind]
    s = obj({**COMMON, **props}, ["id", "kind"])
    s["properties"]["kind"] = {"const": kind}
    s["x-needs"] = req
    return s


def effect_schema() -> dict:
    tier = {"type": "object", "additionalProperties": {"type": "object"}}
    top = obj({
        "$schema": TEXT, "schemaVersion": {"const": SCHEMA_VERSION}, "id": ID, "title": TEXT, "seed": integer(0, 2**31 - 1),
        "durationSeconds": num(0.01, 120), "request": REQUEST, "scene": SCENE,
        "rhythm": obj({"beatSeconds": num(0.05, 5)}, ["beatSeconds"]),
        "loop": obj({"from": ID, "to": ID}, ["from", "to"]),
        "anchor": ID, "locks": {"type": "array", "items": TEXT, "maxItems": 100},
        "bindings": {"type": "array", "items": BINDING, "maxItems": 2000},
        "assets": {"type": "array", "items": ASSET, "maxItems": 200},
        "markers": {"type": "array", "items": MARKER, "minItems": 1, "maxItems": 200},
        "layers": {"type": "array", "items": {"type": "object"}, "minItems": 1, "maxItems": 4000},
        "quality": obj({t: tier for t in ("low", "medium", "high", "emergency")}),
        "preview": {"type": "object"}, "auditExceptions": {"type": "object"},
    }, ["schemaVersion", "id", "seed", "durationSeconds", "markers", "layers"])
    return {"$schema": "https://json-schema.org/draft/2020-12/schema", "title": f"Flame effect v{SCHEMA_VERSION}", **top}


def published_schema() -> dict:
    s = effect_schema()
    s["properties"]["layers"]["items"] = {"oneOf": [layer_schema(k) for k in KINDS]}
    return s
