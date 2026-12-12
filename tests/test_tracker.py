import pytest

from tracker.geometry import centroid, iou
from tracker.tracker import Track, Tracker
from tracker.zones import LineCounter, side_of_line


def box_at(cx, cy, size=20):
    return (cx - size / 2, cy - size / 2, cx + size / 2, cy + size / 2)


def moving(start, vel, n):
    return [box_at(start[0] + vel[0] * i, start[1] + vel[1] * i) for i in range(n)]


def test_iou_known_values():
    assert iou((0, 0, 10, 10), (0, 0, 10, 10)) == pytest.approx(1.0)
    assert iou((0, 0, 10, 10), (20, 20, 30, 30)) == 0.0
    assert iou((0, 0, 10, 10), (5, 0, 15, 10)) == pytest.approx(50 / 150)


def test_object_keeps_one_id_while_moving():
    t = Tracker()
    ids = set()
    for frame in moving((100, 100), (8, 0), 10):
        out = t.update([frame])
        ids.update(tr.id for tr in out)
    assert ids == {1}


def test_one_frame_false_detection_is_never_reported():
    t = Tracker()
    assert t.update([box_at(50, 50)]) == []  # tentative: seen once
    for _ in range(3):
        assert t.update([]) == []


def test_two_objects_get_distinct_stable_ids():
    t = Tracker()
    a = moving((50, 50), (5, 0), 8)
    b = moving((50, 200), (-5, 0), 8)
    seen = {}
    for fa, fb in zip(a, b):
        for tr in t.update([fa, fb]):
            seen.setdefault(tr.id, []).append(tr.box)
    assert len(seen) == 2


def test_occlusion_within_max_age_keeps_the_same_id():
    t = Tracker(max_age=5)
    path = moving((100, 100), (6, 0), 8)
    occluded = {3, 4}  # two frames with no detection
    ids = set()
    for i, frame in enumerate(path):
        out = t.update([] if i in occluded else [frame])
        ids.update(tr.id for tr in out)
    assert ids == {1}


def test_track_is_retired_after_max_age():
    t = Tracker(max_age=2)
    for frame in moving((100, 100), (6, 0), 4):
        t.update([frame])
    for _ in range(3):
        t.update([])
    assert t.tracks == []


def test_side_of_line_is_signed_and_zero_on_the_line():
    line = ((0, 0), (10, 0))
    assert side_of_line(line, (5, 3)) == -side_of_line(line, (5, -3))
    assert side_of_line(line, (5, 0)) == 0


def test_line_counter_counts_a_crossing_once_even_if_it_crosses_back():
    # Checked on one track's trail directly: constant-velocity tracking cannot follow an abrupt reversal
    # (documented in the README), so the crossing rule is tested where it actually lives.
    counter = LineCounter(((100, 0), (100, 400)))  # vertical line at x=100
    xs = [40, 60, 80, 120, 140, 120, 100, 80, 60, 120, 140]  # crosses right, back left, right again
    track = Track(id=7, box=box_at(xs[0], 200), trail=[(x, 200.0) for x in xs])
    for i in range(1, len(xs) + 1):
        track.trail = [(x, 200.0) for x in xs[:i]]
        counter.observe([track])
    assert counter.count == 1


def test_a_track_moving_straight_across_the_line_is_counted():
    tracker = Tracker()
    counter = LineCounter(((100, 0), (100, 400)))
    for frame in moving((40, 200), (15, 0), 10):
        counter.observe(tracker.update([frame]))
    assert counter.count == 1


def test_line_counter_ignores_objects_that_never_cross():
    t = Tracker()
    counter = LineCounter(((100, 0), (100, 400)))
    for frame in moving((20, 200), (5, 0), 8):
        counter.observe(t.update([frame]))
    assert counter.count == 0
