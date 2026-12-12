from datetime import date, datetime, timedelta

import pytest

from exam_rooms.schedule import Schedule

DAY = date(2026, 12, 14)


def exam(room, start, course="X 100"):
    return {"course": course, "start": f"2026-12-14T{start}", "room": room}


def at(hour, minute=0):
    return datetime(2026, 12, 14, hour, minute)


@pytest.fixture
def schedule():
    return Schedule([
        exam("LIB 305", "08:30"),
        exam("LIB 305", "12:00", "A 1"),
        exam("LIB 305", "12:00", "B 2"),
        exam("ART 366", "19:00"),
        exam("ONLINE EXAM", "15:30"),
    ])


def test_windows_allow_for_exam_length_and_buffer(schedule):
    windows = [(w.start, w.end) for w in schedule.free_windows("LIB 305", DAY)]
    assert windows == [(at(8), at(8, 10)), (at(11), at(11, 40)), (at(14, 30), at(22))]


def test_sections_sharing_a_room_are_one_booking(schedule):
    assert schedule.bookings_on("LIB 305", DAY)[1].courses == ("A 1", "B 2")


def test_online_exams_are_not_rooms(schedule):
    assert schedule.rooms == ["ART 366", "LIB 305"]


@pytest.mark.parametrize("moment, free", [
    (at(11, 39), True),
    (at(11, 40), False),
    (at(14, 29), False),
    (at(14, 30), True),
])
def test_free_at_the_edges_of_an_exam(schedule, moment, free):
    assert ("LIB 305" in schedule.free_rooms(moment)) is free


def test_stay_drops_rooms_that_fill_too_soon(schedule):
    assert list(schedule.free_rooms(at(16), timedelta(hours=3))) == ["LIB 305"]


def test_longest_free_first(schedule):
    assert list(schedule.free_rooms(at(16))) == ["LIB 305", "ART 366"]


def test_buffer_can_change():
    windows = Schedule([exam("LIB 305", "12:00")], timedelta(minutes=10)).free_windows("LIB 305", DAY)
    assert windows[0].end == at(11, 50)
