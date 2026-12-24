"""The brief's follow-up note on the black hole, written as an ordinary edit. Used by the tests and the evidence page."""

LOCKS = ["layers.disk-outer", "layers.disk-inner", "layers.shot", "layers.brace", "markers.release"]
NOTE = ("Keep the blue disk, camera path, character pose and impact time. Increase the apparent size of the black core. Make the debris orbit more slowly at first "
        "and get pulled in faster near the end. Add one final violet fork half a beat before release. Keep the explosion readable on a phone.")


def black_hole_note(d: dict) -> None:
    by = {l["id"]: l for l in d["layers"]}
    grow = lambda v, k: [round(x * k, 3) for x in v] if isinstance(v, list) else round(v * k, 3)
    # The dark ball and the bright line around it grow together, so the edge stays sharp.
    for lid, hold in (("core", ("open+0.55", "orbit", "collapse")), ("rim", ("open+0.55", "orbit", "collapse"))):
        by[lid]["size"] = [[k[0], grow(k[1], 1.2), *k[2:]] if k[0] in hold else k for k in by[lid]["size"]]
    # Same total turn and the same arrival, spent later: about a third less before the collapse, the rest during it.
    by["stones"]["angle"] = [["open", 0, "ease-in"], ["collapse", 310, "linear"], ["still", 760, "ease-in"]]
    by["stones"]["radius"] = [["open", 1.2], ["orbit+0.5", 1.04], ["collapse", 0.92, "ease-in"], ["still-0.02", 0.05]]
    half = d["rhythm"]["beatSeconds"] / 2
    last = {k: v for k, v in by["forks-a"].items() if k not in ("sweep", "endOffsetSeconds")}
    last |= {"id": "fork-last", "startMarker": "release", "offsetSeconds": -half, "endMarker": "release", "strands": 1, "branches": 2, "fromRadius": 9, "restrikeRate": 0,
             "width": [["release-%g" % half, 0.3], ["release", 0.1]], "reveal": [["release-%g" % half, 0], ["release-%g" % (half - 0.08), 1, "ease-out"]],
             "opacity": [["release-%g" % half, 1], ["release-0.08", 0.9], ["release", 0]], "importance": 8}
    d["layers"].insert(d["layers"].index(by["forks-a"]) + 1, last)


SWORD_LOCKS = ["layers.sword", "layers.spiral", "layers.dial", "layers.strike-camera", "markers.impact"]
SWORD_NOTE = "The strike feels weak. Add more energy along the blade and a stronger ground response. Leave the existing sword shape and camera path alone."


def sword_note(d: dict) -> None:
    by = {l["id"]: l for l in d["layers"]}
    # Energy along the blade: thicker, busier strands that swell into the strike.
    by["blade-energy"].update(strands=3, branches=2, restrikeRate=12, haloOpacity=0.42, width=[["spin", 0.14], ["spin+1.8", 0.2], ["impact-0.2", 0.38, "ease-in"]],
                              opacity=[["spin", 0], ["spin+0.4", 0.6], ["impact-0.4", 1], ["impact-0.2", 0]])
    # Ground: a wider crack and ring, more and heavier stone, thicker dust, and a second slower ring under the dust.
    by["floor-cracks"]["size"] = [["impact", [5, 5], "expo-out"], ["impact+0.3", [27, 27]]]
    by["floor-ring"]["size"] = [[0, [4, 4], "expo-out"], [0.6, [46, 46]]]
    by["stone"].update(count=28, sizeRange=[0.4, 2.0], speed=[18, 40])
    by["stone-dust"].update(count=30, speed=[13, 25], size=[[0, 2], [1, 7]])
    late = {**by["floor-ring"], "id": "floor-ring-late", "offsetSeconds": 0.12, "durationSeconds": 0.8, "opacity": [[0, 0.6], [0.8, 0]], "size": [[0, [3, 3], "ease-out"], [0.8, [30, 30]]], "brightness": 1.2, "importance": 4}
    d["layers"].insert(d["layers"].index(by["floor-ring"]) + 1, late)
