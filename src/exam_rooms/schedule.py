"""Work out when each room is booked and when it is free."""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

EXAM_LENGTH = timedelta(hours=2, minutes=30)
DEFAULT_BUFFER = timedelta(minutes=20)
DAY_START = time(8, 0)
DAY_END = time(22, 0)
NOT_STUDY_ROOMS = {"GYM"}


@dataclass(frozen=True)
class Booking:
    """A room in use: cleared out from `blocked_from`, exam from `start` to `end`."""

    start: datetime
    courses: tuple[str, ...]
    buffer: timedelta = DEFAULT_BUFFER

    @property
    def blocked_from(self) -> datetime:
        return self.start - self.buffer

    @property
    def end(self) -> datetime:
        return self.start + EXAM_LENGTH


@dataclass(frozen=True)
class Window:
    start: datetime
    end: datetime

    @property
    def length(self) -> timedelta:
        return self.end - self.start


class Schedule:
    def __init__(self, exams: list[dict], buffer: timedelta = DEFAULT_BUFFER):
        courses: dict[str, dict[datetime, list[str]]] = {}
        starts = set()
        for exam in exams:
            start = datetime.fromisoformat(exam["start"])
            starts.add(start)
            if _is_physical(exam["room"]):
                courses.setdefault(exam["room"], {}).setdefault(start, []).append(exam["course"])
        self.bookings = {
            room: [Booking(start, tuple(names), buffer) for start, names in sorted(by_start.items())]
            for room, by_start in sorted(courses.items())
        }
        self.days: list[date] = sorted({start.date() for start in starts})

    @property
    def rooms(self) -> list[str]:
        return list(self.bookings)

    @property
    def study_rooms(self) -> set[str]:
        return set(self.rooms) - NOT_STUDY_ROOMS

    def bookings_on(self, room: str, day: date) -> list[Booking]:
        return [b for b in self.bookings[room] if b.start.date() == day]

    def free_windows(self, room: str, day: date) -> list[Window]:
        """Gaps between bookings from DAY_START to DAY_END."""
        windows = []
        cursor = datetime.combine(day, DAY_START)
        for booking in self.bookings_on(room, day):
            if booking.blocked_from > cursor:
                windows.append(Window(cursor, booking.blocked_from))
            cursor = max(cursor, booking.end)
        closing = datetime.combine(day, DAY_END)
        if closing > cursor:
            windows.append(Window(cursor, closing))
        return windows

    def free_rooms(self, at: datetime, stay: timedelta = timedelta(0)) -> dict[str, Window]:
        """Rooms free at `at` for at least `stay`, longest remaining time first."""
        free = {}
        for room in self.rooms:
            for window in self.free_windows(room, at.date()):
                if window.start <= at < window.end and window.end - at >= stay:
                    free[room] = window
        return dict(sorted(free.items(), key=lambda item: (-item[1].end.timestamp(), item[0])))


def _is_physical(room: str) -> bool:
    return bool(room) and "ONLINE" not in room.upper()
