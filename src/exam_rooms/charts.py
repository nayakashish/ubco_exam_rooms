"""Build one HTML page of free-room timelines, readable offline and on a phone."""

from datetime import date, datetime, timedelta
from html import escape
from pathlib import Path

from exam_rooms.schedule import DAY_END, DAY_START, Schedule
from exam_rooms.when import format_day, format_length, format_time

CHART_FILE = Path(__file__).resolve().parents[2] / "charts" / "rooms.html"
TEMPLATE = Path(__file__).with_name("charts_template.html")
DAY_HOURS = DAY_END.hour - DAY_START.hour
MIN_LABELLED = timedelta(minutes=90)


def build_page(schedule: Schedule, data: dict) -> str:
    fetched = datetime.fromisoformat(data["fetched_at"])
    buffer = next((b.buffer for bookings in schedule.bookings.values() for b in bookings), timedelta())
    values = {
        "title": escape(data["title"]),
        "fetched": f"{format_day(fetched.date())} at {format_time(fetched)}",
        "source": escape(data["source"]),
        "buffer": format_length(buffer),
        "nav": "".join(f'<a href="#{day}">{day:%a} {day.day}</a>' for day in schedule.days),
        "overview": _overview(schedule),
        "days": "".join(_day_section(schedule, day) for day in schedule.days),
    }
    page = TEMPLATE.read_text()
    for name, value in values.items():
        page = page.replace("{{" + name + "}}", value)
    return page


def write_page(schedule: Schedule, data: dict, path: Path = CHART_FILE) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(build_page(schedule, data))
    return path


def _overview(schedule: Schedule) -> str:
    head = "".join(f'<a href="#{day}">{day:%a}<br>{day.day}</a>' for day in schedule.days)
    rows = "".join(
        f'<div class="room">{escape(room)}</div>'
        + "".join(f'<div class="track">{_bars(schedule, room, day, labels=False)}</div>' for day in schedule.days)
        for room in schedule.rooms
    )
    return f'<div class="overview" style="--days:{len(schedule.days)}"><div></div>{head}{rows}</div>'


def _day_section(schedule: Schedule, day: date) -> str:
    ticks = "".join(
        f'<span style="left:{hour / DAY_HOURS:.3%}">{(DAY_START.hour + hour - 1) % 12 + 1}</span>'
        for hour in range(DAY_HOURS + 1)
    )
    rows = "".join(
        f'<div class="room">{escape(room)}</div><div class="track">{_bars(schedule, room, day)}</div>'
        for room in schedule.rooms
    )
    table = "".join(
        f"<tr><th>{escape(room)}</th><td>"
        + ", ".join(_range(w.start, w.end) for w in schedule.free_windows(room, day))
        + "</td></tr>"
        for room in schedule.rooms
    )
    return (
        f'<section id="{day}"><h2>{format_day(day)}</h2>'
        f'<div class="scroll"><div class="day"><div></div><div class="ticks">{ticks}</div>{rows}</div></div>'
        f"<details><summary>Free times as a table</summary><table>{table}</table></details></section>"
    )


def _bars(schedule: Schedule, room: str, day: date, labels: bool = True) -> str:
    bars = []
    for window in schedule.free_windows(room, day):
        text = _range(window.start, window.end)
        label = text if labels and window.length >= MIN_LABELLED else ""
        bars.append(_bar("free", window.start, window.end, f"{room} free {text}", label))
    for booking in schedule.bookings_on(room, day):
        courses = ", ".join(booking.courses)
        exam = f"{room} exam {_range(booking.start, booking.end)}: {courses}"
        bars.append(_bar("clearing", booking.blocked_from, booking.start, f"{room} clearing out before exam", ""))
        bars.append(_bar("exam", booking.start, booking.end, exam, ""))
    return "".join(bars)


def _bar(kind: str, start: datetime, end: datetime, tip: str, label: str) -> str:
    opening = datetime.combine(start.date(), DAY_START)
    left = (start - opening) / timedelta(hours=DAY_HOURS)
    width = (end - start) / timedelta(hours=DAY_HOURS)
    return (
        f'<i class="{kind}" style="left:{left:.3%};width:{width:.3%}" data-tip="{escape(tip)}">'
        f"{escape(label)}</i>"
    )


def _range(start: datetime, end: datetime) -> str:
    return f"{format_time(start)}–{format_time(end)}"
