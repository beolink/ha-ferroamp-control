"""Whether the EnergyHub has stopped in measurement mode, from its own ExtAPI.

Some EnergyHubs now and then stop by themselves: the portal's operating
state (Driftläge) then reads Mätläge (measurement) instead of Körläge
(running), the hub only measures, and the battery and the solar stand still
until the owner starts the system again in the Ferroamp portal or app.
EMS's commands are still answered, but nothing moves.

The hub says so on ``<base>/data/ehub`` (every second): its ``state``
field, documented only as "bit values, State of the system", read 0 through
the four hours a live system stood in Mätläge (2026-12-04) and 4097 to 4101
while it ran, as it does at night with the battery idle. So a state of 0 is
taken for measurement mode. The driver cannot start the system (the ExtAPI
has no such command): it tells, with a problem sensor and, where the owner
turned it on, a Repairs issue once it has lasted the grace time.

Pure: the runtime feeds it every ehub message and acts on the answer.
"""

from __future__ import annotations

import datetime as dt
import json
from dataclasses import dataclass

#: The ehub state while the system stands stopped in measurement mode.
STOPPED_STATE = 0
#: How long the hub must read stopped before the issue is raised: a hub that
#: passes through 0 (a restart, an update) is not stuck in it.
GRACE = dt.timedelta(minutes=5)


def parse_state(payload: str | bytes) -> int | None:
    """The ``state`` of an ehub message ({"state": {"val": "4097"}, ...}),
    None where it has none or it is not a whole number."""
    try:
        data = json.loads(payload)
        value = (data.get("state") or {}).get("val")
        number = float(value)
    except (ValueError, TypeError, AttributeError):
        return None
    if number != number or number < 0 or number != int(number):
        return None
    return int(number)


@dataclass
class StopWatch:
    """The hub's state as the ehub messages give it: the last one (``state``),
    since when it has read stopped (``since``), and whether the issue
    stands (``raised``)."""

    state: int | None = None
    since: dt.datetime | None = None
    raised: bool = False

    @property
    def stopped(self) -> bool | None:
        return None if self.state is None else self.state == STOPPED_STATE

    def observe(self, state: int | None, now: dt.datetime) -> bool:
        """One ehub message. Returns whether what the sensor or the issue
        shows changed (the stopped reading, or the issue standing), so the
        runtime writes nothing on the other messages of every second."""
        if state is None:
            return False
        before = (self.stopped, self.raised)
        self.state = state
        if state != STOPPED_STATE:
            self.since = None
            self.raised = False
        else:
            if self.since is None:
                self.since = now
            self.raised = now - self.since >= GRACE
        return (self.stopped, self.raised) != before
