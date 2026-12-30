"""Route matching and historical physical-stop experiments. Use handover.Entries for B7/B8.

Input indices are zero-based physical stops, already stripped of confirmed TT
padding. Instantiate a fresh cursor when the active service changes.
"""
from dataclasses import dataclass
from math import isfinite


def match_route(routes, terminus_row, stops):
    """Choose a unique HOF route from candidates for the SAME line.

    routes yields (route_index, terminus_row, raw_stop_ids). Empty TT or tied
    best scores leave the TT authoritative without borrowing HOF stop order.
    """
    if not stops or terminus_row < 0:
        return None
    scores = {}
    for index, row, ids in routes:
        if index < 0 or row != terminus_row or not ids:
            continue
        score = (4 * bool(stops[0] and stops[0] == ids[0])
                 + 2 * bool(stops[-1] and stops[-1] == ids[-1])
                 + (len(stops) == len(ids)))
        scores[index] = score
    best = max(scores.values(), default=None)
    winners = [i for i, s in scores.items() if s == best]
    return winners[0] if len(winners) == 1 else None


def paired_events(ids, tt_count=None):
    """Recognise complete event pairs in the two documented arrangements.

    This reference is deliberately stricter than the historical two-pair
    probe. Inconsistent tails are left to the caller for review. Each result
    item is (preannouncement, arrival), including the special first stop.
    """
    n = len(ids)
    offset = 3 if n % 2 else 2
    if n < offset + 4 or not all(ids):
        return None
    physical = (n + 1) // 2
    if tt_count is not None and physical != tt_count:
        return None
    for suffix in ("1", " arr"):
        if not all(ids[i] + suffix == ids[i + 1] for i in range(offset, n, 2)):
            continue
        result = [(ids[1], None)]
        if offset == 3:
            if not ids[2].endswith(suffix) or ids[2] == suffix:
                continue
            result.append((ids[2][:-len(suffix)], ids[2]))
        result.extend((ids[i], ids[i + 1]) for i in range(offset, n, 2))
        return result
    return None


@dataclass
class ForwardKey:
    """Convert held cp_microphone and pulse IBIS_vor to discrete commands."""
    held: bool = False
    ready_at: float = 0
    last_time: float = 0

    def accept(self, event, now):
        if not isfinite(now) or now < self.last_time:
            raise ValueError("use a monotonic simulation clock in seconds")
        self.last_time = now
        if event == "cp_microphone_off":
            self.held = False
            return False
        if event == "cp_microphone":
            if self.held:
                return False
            self.held = True
        elif event != "IBIS_vor":
            raise ValueError("unexpected event")
        if now < self.ready_at:
            return False
        self.ready_at = now + 0.15
        return True


class Cursor:
    """One scheduled service. Audio events must be deduplicated separately."""

    def __init__(self, count, actual=0):
        if not isinstance(count, int) or count <= 0:
            raise ValueError("no physical stop list")
        self.count = count
        self._check(actual)
        self.actual = actual
        self.manual = None

    def _check(self, stop):
        if not isinstance(stop, int) or not 0 <= stop < self.count:
            raise ValueError("stop out of range")

    @property
    def current(self):
        return self.actual if self.manual is None else self.manual

    def correct(self, stop):
        self._check(stop)
        self.manual = None if stop == self.actual else stop

    def advance(self):
        if self.current + 1 == self.count:
            return False
        self.correct(self.current + 1)
        return True

    def timetable(self, actual):
        self._check(actual)
        if self.manual is not None and actual != self.actual:
            if actual < self.actual or self.manual < self.actual or actual >= self.manual:
                self.sync()
        self.actual = actual

    def sync(self):
        self.manual = None
