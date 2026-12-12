"""Counting objects that cross a virtual line. Each object is counted once, however often it crosses back."""
from __future__ import annotations

from .tracker import Track

Point = tuple[float, float]


def side_of_line(line: tuple[Point, Point], p: Point) -> int:
    (x1, y1), (x2, y2) = line
    cross = (x2 - x1) * (p[1] - y1) - (y2 - y1) * (p[0] - x1)
    return (cross > 0) - (cross < 0)


class LineCounter:
    def __init__(self, line: tuple[Point, Point]) -> None:
        self.line = line
        self._last_side: dict[int, int] = {}
        self._counted: set[int] = set()
        self.count = 0

    def observe(self, tracks: list[Track]) -> int:
        for t in tracks:
            s = side_of_line(self.line, t.trail[-1])
            if s == 0:
                continue
            prev = self._last_side.get(t.id)
            if prev is not None and prev != s and t.id not in self._counted:
                self._counted.add(t.id)
                self.count += 1
            self._last_side[t.id] = s
        return self.count
