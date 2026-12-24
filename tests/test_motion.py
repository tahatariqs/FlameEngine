"""Poses, feet, reaching and the clips that ship with the examples."""
import json

import numpy as np
import pytest
from conftest import SHOW

from flame import motion
from flame.xform import CF

CLIPS = sorted(p.stem for p in (SHOW / "clips").glob("*.json"))


def clip(n):
    return motion.compile_clip(motion.load_clip(SHOW, n))


@pytest.mark.parametrize("name", CLIPS)
def test_clips_have_no_technical_faults(name):
    errors = [d for d in motion.clip_report(clip(name)) if d.severity == "error"]
    assert not errors, errors


@pytest.mark.parametrize("name", [c for c in CLIPS if json.loads((SHOW / "clips" / f"{c}.json").read_text()).get("contacts")])
def test_planted_feet_do_not_slide(name):
    c = clip(name)
    for k in c["contacts"]:
        ts = np.linspace(k["from"], k["to"], 40)
        ts = ts[[motion.contact_weight(k, t) > 0.999 for t in ts]]
        if len(ts) < 2:
            continue
        end = motion.CHAINS[k["limb"]][2]
        p = np.array([motion.forward(motion.solve_clip(c, t))[1][end].p for t in ts])
        assert np.ptp(p, axis=0).max() < 0.03, (name, k["limb"])


def test_reach_hits_or_points_and_never_breaks():
    J, P = motion.forward({})
    shoulder = J["LeftShoulder"].p
    near = shoulder + np.array([-0.3, -0.4, -0.9])
    pose = motion.solve_limb({}, "left-hand", CF(near), 1)
    assert np.linalg.norm(motion.forward(pose)[1]["LeftWrist"].p - near) < 0.15
    far = shoulder + np.array([0, 0, -50.0])
    P = motion.forward(motion.solve_limb({}, "left-hand", CF(far), 1))[1]
    d = P["LeftWrist"].p - shoulder
    assert np.isfinite(d).all() and d[2] < -0.9 * np.linalg.norm(d)
    P = motion.forward(motion.solve_limb({}, "left-hand", CF(shoulder), 1))[1]
    assert all(np.isfinite(c.p).all() for c in P.values())


def test_body_sizes_match_between_preview_and_studio():
    import re
    from conftest import ROOT
    from flame.stage import R15_SIZES
    text = (ROOT / "studio/harness/Stage.luau").read_text()
    for joint, part, *size in re.findall(r"(\w+) = \{ \"(\w+)\", ([\d.]+), ([\d.]+), ([\d.]+) \}", text):
        assert motion.PART[joint] == part and np.allclose([float(x) for x in size], R15_SIZES[joint], atol=0.011), joint
