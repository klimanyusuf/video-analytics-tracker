"""Single-camera multi-object tracker.

Association: greedy matching on IoU between constant-velocity predictions and new detections.
Lifecycle: a track is tentative until seen in two frames, is coasted through up to max_age missed frames
(occlusion), and is then retired. Only confirmed tracks seen in the current frame are reported, so a
one-frame false detection never shows up as an object.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .geometry import centroid, iou

Box = tuple[float, float, float, float]


@dataclass
class Track:
    id: int
    box: Box
    velocity: tuple[float, float] = (0.0, 0.0)
    hits: int = 1
    misses: int = 0
    trail: list[tuple[float, float]] = field(default_factory=list)

    @property
    def confirmed(self) -> bool:
        return self.hits >= 2

    def predicted(self) -> Box:
        vx, vy = self.velocity
        x1, y1, x2, y2 = self.box
        return (x1 + vx, y1 + vy, x2 + vx, y2 + vy)


class Tracker:
    def __init__(self, iou_threshold: float = 0.3, max_age: int = 5) -> None:
        self.iou_threshold = iou_threshold
        self.max_age = max_age
        self.tracks: list[Track] = []
        self._next_id = 1

    def update(self, detections: list[Box]) -> list[Track]:
        predictions = [t.predicted() for t in self.tracks]
        candidates = []
        for ti, p in enumerate(predictions):
            pc = centroid(p)
            gate = max(p[2] - p[0], p[3] - p[1])  # a fast object can move about one box per frame
            for di, d in enumerate(detections):
                overlap = iou(p, d)
                dc = centroid(d)
                dist = ((pc[0] - dc[0]) ** 2 + (pc[1] - dc[1]) ** 2) ** 0.5
                if overlap >= self.iou_threshold or dist <= gate:
                    candidates.append((overlap, -dist, ti, di))
        candidates.sort(reverse=True)  # best overlap first, then nearest
        matched_tracks: set[int] = set()
        matched_dets: set[int] = set()
        for _, _, ti, di in candidates:
            if ti in matched_tracks or di in matched_dets:
                continue
            matched_tracks.add(ti)
            matched_dets.add(di)
            track = self.tracks[ti]
            old_c, new_c = centroid(track.box), centroid(detections[di])
            track.velocity = (new_c[0] - old_c[0], new_c[1] - old_c[1])
            track.box = detections[di]
            track.hits += 1
            track.misses = 0
            track.trail.append(new_c)

        for ti, track in enumerate(self.tracks):
            if ti not in matched_tracks:
                track.misses += 1
                track.box = track.predicted()  # coast through occlusion

        for di, det in enumerate(detections):
            if di not in matched_dets:
                self.tracks.append(Track(self._next_id, det, trail=[centroid(det)]))
                self._next_id += 1

        self.tracks = [t for t in self.tracks if t.misses <= self.max_age]
        return [t for t in self.tracks if t.confirmed and t.misses == 0]
