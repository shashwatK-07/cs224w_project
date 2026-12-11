"""Game-clock helpers. Times are in tenths of a second from the opening tip, matching GameRotation."""
from __future__ import annotations

import re

REG_LEN = 7200   # 12 minutes
OT_LEN = 3000    # 5 minutes
_CLOCK = re.compile(r"PT(\d+)M(\d+(?:\.\d+)?)S")


def period_len(period: int) -> int:
    return REG_LEN if period <= 4 else OT_LEN


def period_start(period: int) -> int:
    return (period - 1) * REG_LEN if period <= 4 else 4 * REG_LEN + (period - 5) * OT_LEN


def clock_tenths(clock: str) -> int:
    m = _CLOCK.match(clock)
    if not m:
        raise ValueError(f"bad clock {clock!r}")
    return round((int(m.group(1)) * 60 + float(m.group(2))) * 10)


def game_time(period: int, clock: str) -> int:
    """Elapsed tenths of a second since the start of the game."""
    return period_start(period) + period_len(period) - clock_tenths(clock)
