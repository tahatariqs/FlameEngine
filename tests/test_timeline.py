"""The clock, curves and choreography, including the hard cases."""
import math

import numpy as np
import pytest

from flame import choreo
from flame.core import FlameError
from flame.curves import compile_curve, ease, value
from flame.timeline import Clock, sort_events, time_at


def ev(k, i, t, x=0.0, p=0):
    return {"k": k, "id": i, "t": t, "x": x, "p": p}


def fired(c, start, steps):
    out = c.begin(start)
    for d in steps:
        out += c.advance(d)
    return [(e["k"], e["id"], how, n) for e, how, n in out]


EV = sort_events([ev("marker", "hit", 0), ev("start", "sparks", 0, 0.45), ev("start", "dust", 0.08, 0.98), ev("end", "sparks", 0.45), ev("end", "dust", 0.98), ev("marker", "clear", 1.2)])


@pytest.mark.parametrize("fps", [7, 15, 30, 60, 144, 240])
def test_every_event_fires_once_at_any_frame_rate(fps):
    got = fired(Clock(EV, 1.2), 0, [1 / fps] * (2 * fps))
    assert [g[1] for g in got] == ["hit", "sparks", "dust", "sparks", "dust", "clear"]
    assert len(set(got)) == len(got)


def test_frame_times_that_add_up_short_keep_the_last_marker():
    c = Clock([ev("marker", "end", 0.7)], 0.7)
    c.begin(0)
    out = sum((c.advance(0.1) for _ in range(7)), [])
    assert [e["id"] for e, *_ in out] == ["end"] and c.done


def test_a_long_stall_skips_what_is_already_over():
    got = fired(Clock(EV, 1.2), 0, [5])
    assert ("start", "dust", "skip", 0) in got and ("marker", "clear", "fire", 0) in got


def test_joining_late_does_not_replay():
    got = fired(Clock(EV, 1.2), 0.6, [])
    assert ("start", "sparks", "skip", 0) in got and ("start", "dust", "fire", 0) in got


def test_exact_boundary_belongs_to_the_earlier_step():
    c = Clock(EV, 1.2)
    c.begin(0)
    assert [e["id"] for e, *_ in c.advance(0.08)] == ["dust"]
    assert c.advance(0) == []


def test_loops_repeat_half_open_and_stop_when_released():
    c = Clock(sort_events([ev("marker", "a", 0), ev("marker", "b", 1), ev("marker", "c", 2), ev("marker", "z", 3)]), 3, (1, 2))
    got = fired(c, 0, [0.5] * 9)
    assert [g[1] for g in got] == ["a", "b", "b", "b", "b"] and [g[3] for g in got] == [0, 0, 1, 2, 3]
    c.release()
    assert [e["id"] for e, *_ in c.advance(5)] == ["c", "z"] and c.done


def test_simultaneous_events_have_a_fixed_order():
    e = [ev("end", "x", 1), ev("stop", "x", 1), ev("start", "b", 1, p=1), ev("start", "a", 1), ev("marker", "m", 1)]
    want = ["m", "b", "a", "x", "x"]
    assert [x["id"] for x in sort_events(e)] == want == [x["id"] for x in sort_events(e[::-1])]


def test_marker_expressions():
    m = {"hit": 2.0, "hit-1": 5.0}
    assert time_at("hit-0.5", m, 0, "p") == 1.5 and time_at("hit+0.25", m, 0, "p") == 2.25 and time_at("hit-1", m, 0, "p") == 5.0 and time_at(0.5, m, 1, "p") == 1.5
    with pytest.raises(FlameError):
        time_at("miss+1", m, 0, "p")


def test_monotone_curve_never_turns_back():
    c = compile_curve([{"t": 0, "v": [0], "ease": "monotone"}, {"t": 1.4, "v": [360], "ease": "monotone"}, {"t": 2.4, "v": [720], "ease": "monotone"}, {"t": 3.0, "v": [1080], "ease": "monotone"}], 1)
    v = [value(c, t) for t in np.linspace(0, 3, 400)]
    assert np.all(np.diff(v) >= -1e-9) and [round(value(c, t), 6) for t in (0, 1.4, 2.4, 3.0)] == [0, 360, 720, 1080]


def test_eases_start_at_zero_and_end_at_one():
    for k in range(1, 8):  # 0 holds its value until the next key
        assert math.isclose(ease(k, 0), 0, abs_tol=1e-3) and math.isclose(ease(k, 1), 1, abs_tol=1e-9)


def test_ballistic_agrees_with_small_steps():
    v0, a, drag = np.array([3.0, 20, -4]), np.array([0, -60.0, 0]), 1.5
    p, v, dt = np.zeros(3), v0.copy(), 1e-4
    for _ in range(8000):
        v = v + (a - drag * math.log(2) * v) * dt
        p = p + v * dt
    assert np.allclose(choreo.ballistic(v0, a, drag, 0.8), p, atol=0.02)
    assert np.allclose(choreo.ballistic(v0, a, 0, 0.8), v0 * 0.8 + a * 0.32, atol=1e-9)
