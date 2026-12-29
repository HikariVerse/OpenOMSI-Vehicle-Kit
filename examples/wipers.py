"""Check a sampled two-blade sweep in glass coordinates.

Feed each blade's contact cells from an independent pose sweep. Cell IDs must
refer to the SAME fixed glass grid. The grid must carry physical projected
areas for coverage comparisons. This module does not read meshes or run rain.
"""
from math import isfinite


def positions(phase, delay):
    """Input is triangular 0 -> 1 -> 0. Return eased left and right progress."""
    if not 0 <= delay < 1 or not 0 <= phase <= 1:
        raise ValueError("bad phase or delay")

    def ease(x):
        x = min(1, max(0, x))
        return x * x * (3 - 2 * x)

    return ease(phase / (1 - delay)), ease((phase - delay) / (1 - delay))


def coverage(areas, left, right):
    """Projected m². Count a cell once per blade, even across many poses."""
    left, right = set(left), set(right)
    if not (left | right) <= areas.keys():
        raise ValueError("contact outside the glass grid")
    if any(not isfinite(w) or w <= 0 for w in areas.values()):
        raise ValueError("expected positive finite cell areas")

    def area(cells):
        return sum(areas[c] for c in cells)

    return {"left": area(left), "right": area(right), "shared": area(left & right),
            "swept": area(left | right), "untouched": area(areas.keys() - (left | right))}


def crossings(start, end, contacts):
    """Ordered contacts in one monotonic leg. Exclude start, include end.

    contacts maps blade name to phase(s) at ONE glass cell. Split time steps
    crossing a reversal at the turning point. Skip paused intervals.
    """
    if not (0 <= start <= 1 and 0 <= end <= 1):
        raise ValueError("phase outside stroke")
    events = []
    for blade, phases in contacts.items():
        for phase in set(phases):
            if not 0 <= phase <= 1:
                raise ValueError("invalid contact phase")
            if start < phase <= end or end <= phase < start:
                events.append((phase, blade))
    return sorted(events, reverse=end < start)


def gap(a0, a1, b0, b1, radius_a=0., radius_b=0.):
    """Signed clearance of two 3D capsules at ONE simultaneous pose.

    Constrained closest points on two segments lie on a boundary (endpoint
    projected onto the other segment) or at the interior line-line minimum.
    Negative means penetration. Zero-length centre lines are allowed.
    """
    if any(len(p) != 3 or not all(map(isfinite, p)) for p in (a0, a1, b0, b1)):
        raise ValueError("expected finite xyz triples")
    if not all(isfinite(r) and r >= 0 for r in (radius_a, radius_b)):
        raise ValueError("invalid capsule radius")

    def sub(p, q):
        return tuple(x - y for x, y in zip(p, q))

    def dot(p, q):
        return sum(x * y for x, y in zip(p, q))

    def clamp(n, d):
        return min(1, max(0, n / d)) if d else 0

    u, v, w = sub(a1, a0), sub(b1, b0), sub(a0, b0)
    a, b, c = dot(u, u), dot(u, v), dot(v, v)
    d, e = dot(u, w), dot(v, w)
    pairs = [(s, clamp(e + b * s, c)) for s in (0, 1)]
    pairs += [(clamp(b * t - d, a), t) for t in (0, 1)]
    det = a * c - b * b
    if det > 0:
        s, t = (b * e - c * d) / det, (a * e - b * d) / det
        if 0 <= s <= 1 and 0 <= t <= 1:
            pairs.append((s, t))

    def squared(s, t):
        return sum((x + s * y - t * z) ** 2 for x, y, z in zip(w, u, v))

    return min(squared(*pair) for pair in pairs) ** .5 - radius_a - radius_b
