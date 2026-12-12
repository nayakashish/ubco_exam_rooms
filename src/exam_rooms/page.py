"""Build the interactive page as one self-contained HTML file."""

import json
from datetime import date, datetime
from pathlib import Path

from exam_rooms.schedule import DAY_END, DAY_START, Schedule

PAGE_FILE = Path(__file__).resolve().parents[2] / "charts" / "rooms.html"
STATIC = Path(__file__).with_name("static")


def page_data(schedule: Schedule, saved: dict) -> dict:
    """Everything the page needs. Times are minutes after midnight."""
    rooms = [room for room in schedule.rooms if room in schedule.study_rooms]
    return {
        "title": saved["title"],
        "source": saved["source"],
        "fetchedAt": saved["fetched_at"],
        "dayStart": _minutes(DAY_START),
        "dayEnd": _minutes(DAY_END),
        "rooms": rooms,
        "exams": saved["exams"],
        "days": {str(day): {room: _room_day(schedule, room, day) for room in rooms} for day in schedule.days},
    }


def build_page(data: dict, live: bool) -> str:
    """Inline the styles, scripts and data. `live` pages can ask the server for a newer schedule."""
    embedded = json.dumps({**data, "live": live}).replace("<", "\\u003c")
    page = (STATIC / "page.html").read_text()
    for marker, text in {
        "/*STYLE*/": (STATIC / "page.css").read_text(),
        "/*LOGIC*/": (STATIC / "logic.js").read_text(),
        "/*PAGE*/": (STATIC / "page.js").read_text(),
        "/*DATA*/": embedded,
    }.items():
        page = page.replace(marker, text)
    return page


def write_page(data: dict, path: Path = PAGE_FILE) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(build_page(data, live=False))
    return path


def _room_day(schedule: Schedule, room: str, day: date) -> dict:
    return {
        "free": [[_minutes(w.start), _minutes(w.end)] for w in schedule.free_windows(room, day)],
        "exams": [
            {"blocked": _minutes(b.blocked_from), "start": _minutes(b.start), "end": _minutes(b.end), "courses": b.courses}
            for b in schedule.bookings_on(room, day)
        ],
    }


def _minutes(moment) -> int:
    return moment.hour * 60 + moment.minute
