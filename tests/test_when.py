from datetime import date, time, timedelta

import pytest

from exam_rooms.when import format_length, parse_day, parse_time

SATURDAY = date(2026, 12, 12)


@pytest.mark.parametrize("text, day", [
    ("today", 12), ("", 12), ("tomorrow", 13), ("sat", 12), ("Monday", 14),
    ("dec 15", 15), ("December 15", 15), ("15", 15), ("2026-12-15", 15),
])
def test_days(text, day):
    assert parse_day(text, SATURDAY) == date(2026, 12, day)


@pytest.mark.parametrize("text", ["someday", "dec 40", "32", "satsuma 4"])
def test_bad_days(text):
    with pytest.raises(ValueError, match="Could not read the day"):
        parse_day(text, SATURDAY)


@pytest.mark.parametrize("text, expected", [
    ("now", time(9, 41)), ("2pm", time(14)), ("2:30 PM", time(14, 30)),
    ("14:30", time(14, 30)), ("10", time(10)), ("12pm", time(12)), ("12am", time(0)),
])
def test_times(text, expected):
    assert parse_time(text, time(9, 41, 30)) == expected


@pytest.mark.parametrize("text", ["2", "2:30", "25:00", "13pm", "10:75", "noonish"])
def test_bad_times(text):
    with pytest.raises(ValueError):
        parse_time(text, time(9, 41))


def test_lengths():
    assert format_length(timedelta(minutes=40)) == "40m"
    assert format_length(timedelta(hours=2)) == "2h"
    assert format_length(timedelta(hours=7, minutes=30)) == "7h 30m"
