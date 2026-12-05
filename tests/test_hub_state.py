"""The hub's own state, for measurement mode (hub_state.py)."""

from __future__ import annotations

import datetime as dt
import json

from custom_components.ferroamp_control.hub_state import GRACE, StopWatch, parse_state

T0 = dt.datetime(2026, 12, 4, 15, 15, tzinfo=dt.UTC)


def ehub(state):
    return json.dumps({"soc": {"val": "93.0"}, "state": {"val": state}})


def test_the_state_is_read_from_the_ehub_message():
    assert parse_state(ehub("4097")) == 4097
    assert parse_state(ehub("0")) == 0
    assert parse_state(ehub("0.0")) == 0
    assert parse_state(ehub("4097").encode()) == 4097
    for bad in (ehub("x"), ehub(None), ehub("-1"), ehub("1.5"), json.dumps({"soc": {}}),
                "not json", json.dumps([1]), ehub("nan")):
        assert parse_state(bad) is None, bad


def test_stopped_raises_the_issue_after_the_grace_and_running_clears_it():
    watch = StopWatch()
    assert watch.stopped is None
    assert watch.observe(4101, T0) is True           # first reading: running
    assert watch.observe(4097, T0) is False          # running still: nothing to write
    assert watch.observe(0, T0) is True and watch.stopped and watch.since == T0
    assert watch.observe(0, T0 + GRACE - dt.timedelta(seconds=1)) is False
    assert watch.observe(0, T0 + GRACE) is True and watch.raised
    assert watch.observe(0, T0 + 2 * GRACE) is False
    assert watch.observe(3328, T0 + 3 * GRACE) is True
    assert not watch.stopped and not watch.raised and watch.since is None


def test_a_message_without_a_state_changes_nothing():
    watch = StopWatch()
    watch.observe(0, T0)
    assert watch.observe(None, T0 + 2 * GRACE) is False
    assert watch.since == T0 and not watch.raised
