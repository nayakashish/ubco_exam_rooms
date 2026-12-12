"""Read days and times the way people type them, and print them back."""

import re
from datetime import date, datetime, time, timedelta

WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def parse_day(text: str, today: date) -> date:
    """Accept today, tomorrow, sat, dec 15, 15 or 2026-12-15."""
    text = text.strip().lower()
    if text in ("", "today"):
        return today
    if text == "tomorrow":
        return today + timedelta(days=1)
    if len(text) >= 3 and any(name.startswith(text[:3]) for name in WEEKDAYS) and text.isalpha():
        return today + timedelta(days=(WEEKDAYS.index(text[:3]) - today.weekday()) % 7)
    try:
        if text.isdigit():
            return today.replace(day=int(text))
        if re.fullmatch(r"\d{4}-\d{1,2}-\d{1,2}", text):
            return datetime.strptime(text, "%Y-%m-%d").date()
        month, day = text.split()
        return datetime.strptime(f"{month[:3]} {day} {today.year}", "%b %d %Y").date()
    except ValueError:
        raise ValueError(
            f"Could not read the day '{text}'. Try today, tomorrow, sat, 'dec 15' or 2026-12-15."
        ) from None


def parse_time(text: str, now: time) -> time:
    """Accept now, 2pm, 2:30pm or 14:30. Hours 1 to 7 need am or pm."""
    text = text.strip().lower().replace(" ", "")
    if text in ("", "now"):
        return now.replace(second=0, microsecond=0)
    match = re.fullmatch(r"(\d{1,2})(?::(\d{2}))?(am|pm)?", text)
    if match:
        hour, minute, half = int(match[1]), int(match[2] or 0), match[3]
        if half is None and 1 <= hour <= 7:
            raise ValueError(f"'{text}' could be morning or afternoon. Add am or pm.")
        if half is None or 1 <= hour <= 12:
            if half:
                hour = hour % 12 + (12 if half == "pm" else 0)
            if hour < 24 and minute < 60:
                return time(hour, minute)
    raise ValueError(f"Could not read the time '{text}'. Try now, 2pm, 2:30pm or 14:30.")


def format_time(moment: datetime) -> str:
    return moment.strftime("%I:%M %p").lstrip("0")


def format_day(day: date) -> str:
    return f"{day:%A, %B} {day.day}"


def format_length(length: timedelta) -> str:
    hours, minutes = divmod(int(length.total_seconds()) // 60, 60)
    return " ".join(part for part in (f"{hours}h" if hours else "", f"{minutes}m" if minutes else "") if part) or "0m"
