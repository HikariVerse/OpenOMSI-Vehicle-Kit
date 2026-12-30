"""Independent teaching models. No engine, map, artwork or vehicle source required."""
from dataclasses import dataclass, field
from math import atan2, degrees
import re


@dataclass
class Entries:
    """Input routes contain only validated directions, with unmodified HOF rows.
    target is the resolved GetBusstopIndex (including -1), None disables TT.
    Calls are ordered as panel input, then player frame. Bind with a known target.
    """
    routes: dict
    route: int = 1
    target: int = -1
    pos: int = field(init=False, default=0)
    latched: int = field(init=False)
    pending: bool = field(init=False, default=False)
    mic: bool = field(init=False, default=False)

    def __post_init__(self):
        if not self.routes.get(self.route):
            raise ValueError("no active HOF rows")
        self.latch()

    def latch(self):
        self.latched = self.target
        self.pending = False

    def replay(self):
        rows = self.routes[self.route]
        if not self.pos:
            return []
        raw = rows[self.pos]
        if not raw:
            return []
        if self.pos == len(rows) - 1 and not raw.endswith("_#terminus"):
            raw += "_#terminus"
        return [raw]  # requests only, no file IO

    def advance(self, silent=False):
        self.pos += 1
        if self.pos >= len(self.routes[self.route]):
            self.pos = 0
            if self.route in (1, 2) and self.routes.get(3 - self.route):
                self.route = 3 - self.route
        return [] if silent else self.replay()

    def panel(self, action):
        """Caller has already checked power, editing mode and valid service."""
        if action == "repeat":
            return self.replay()
        if action == "back":
            if self.pos:
                self.pos -= 1
                self.latch()
            return []
        if action not in ("forward", "silent"):
            raise ValueError(action)
        calls = self.advance(action == "silent")
        self.latch()
        return calls

    def frame(self, target=None, pressed=False, power=True):
        calls = []
        on = bool(pressed and power)
        if target is not None:
            if self.pending:
                calls += self.advance()
                self.latch()
            self.target = target
            self.pending = target != self.latched
        if on and not self.mic:
            calls += self.advance()
        self.mic = on
        return calls


PROVINCES = "津冀川吉鄂黑赣沪闽青京鲁辽蒙宁桂贵渝琼晋苏陕云藏皖湘粤豫浙甘新"
ALIASES = dict(zip("abcdefghiIjklmnoOpqrstuvwx,yz[]", PROVINCES, strict=True))


def plate(ident, number):
    """Return prefix and serial or None. This is a display convention only."""
    for source in (ident, number):
        source = source.strip(" ")
        if len(source) > 16:
            continue
        txt = re.sub(r"[ 　.·•-]", "", source)
        if not 5 <= len(txt) <= 8:
            continue
        head, body = "粤B", txt
        if txt.startswith("样车EV") and len(txt) >= 7:
            head, body = txt[:2], txt[2:]
        elif len(txt) >= 7:
            province = ALIASES.get(txt[0], txt[0])
            if province in PROVINCES:
                head, body = province + txt[1], txt[2:]
            elif len(txt) == 7:
                head, body = "粤" + txt[0], txt[1:]
            else:
                continue
        elif (len(txt) == 6 and re.fullmatch("[A-Za-z]", txt[0])
              and txt[0].upper() not in "DF" and txt[-1].upper() not in "DF"
              and not txt.startswith("EV")):
            head, body = "粤" + txt[0], txt[1:]
        if (head == "样车" or re.fullmatch("[A-Za-z]", head[1])) and re.fullmatch("[A-Za-z0-9]{5,6}", body):
            return head.upper(), body.upper()
    return None


def needle(seconds, pressure):
    u = min(1., max(0., 2 * seconds))
    return pressure * u * u * (3 - 2 * u)


def blade_angle(dx, dz):
    """Acute inclination of the projected blade relative to the horizontal."""
    if not (dx or dz):
        raise ValueError("coincident endpoints")
    return degrees(atan2(abs(dz), abs(dx)))


@dataclass
class Display:
    """Track mandatory texture invalidations only. Normal dirty draws are omitted."""
    last: float = 0.
    ai: bool = False
    active: bool = False
    level: int = -1

    def frame(self, time, dt, level, power, motor, ai=False):
        resume = self.ai or abs(time - self.last) > max(dt, 0.) + .75
        self.ai = ai
        if ai:
            self.active = False
            return False, False, False
        self.last = time
        rebuild = power and (resume or not self.active or level != self.level)
        self.active = power
        if rebuild:
            self.level = level
        return power, power and motor, rebuild
