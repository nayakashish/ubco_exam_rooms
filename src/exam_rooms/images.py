"""Draw the room timelines as PNG images."""

from datetime import date, datetime, timedelta
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from exam_rooms.schedule import DAY_END, DAY_START, Schedule
from exam_rooms.when import format_day, format_time

IMAGE_DIR = Path(__file__).resolve().parents[2] / "charts"
FREE, CLEARING, EXAM = "#a9e5c3", "#f3c98b", "#6b7280"
INK, MUTED, LINE = "#17211b", "#555f59", "#d9dedb"
MIN_LABELLED = timedelta(minutes=90)
COUNT_STEP = timedelta(minutes=30)
USEFUL_STAY = timedelta(hours=1)
NOTE = "Free means no final is scheduled. Other bookings and building hours are not checked."


def write_images(schedule: Schedule, folder: Path = IMAGE_DIR) -> list[Path]:
    """Save one timeline per exam day and one overview, and return their paths."""
    folder.mkdir(parents=True, exist_ok=True)
    charts = {"overview.png": _overview(schedule)}
    charts |= {f"{day}.png": _day_chart(schedule, day) for day in schedule.days}
    paths = []
    for name, figure in charts.items():
        figure.savefig(folder / name, dpi=150, facecolor="white", metadata={"Software": None})
        plt.close(figure)
        paths.append(folder / name)
    return paths


def _day_chart(schedule: Schedule, day: date):
    figure, axes = plt.subplots(figsize=(13, 0.32 * len(schedule.rooms) + 1.9), layout="constrained")
    for row, room in enumerate(schedule.rooms):
        for window in schedule.free_windows(room, day):
            label = f"{format_time(window.start)} – {format_time(window.end)}"
            _bar(axes, row, window.start, window.end, FREE, label if window.length >= MIN_LABELLED else "")
        for booking in schedule.bookings_on(room, day):
            _bar(axes, row, booking.blocked_from, booking.start, CLEARING)
            _bar(axes, row, booking.start, booking.end, EXAM)
    axes.set_yticks(range(len(schedule.rooms)), schedule.rooms, fontsize=10, color=INK)
    axes.set_ylim(len(schedule.rooms) - 0.4, -0.6)
    axes.set_xlim(DAY_START.hour, DAY_END.hour)
    hours = range(DAY_START.hour, DAY_END.hour + 1)
    axes.set_xticks(hours, [_hour_label(hour) for hour in hours], fontsize=10, color=MUTED)
    axes.xaxis.tick_top()
    _finish(axes, f"Free rooms on {format_day(day)}")
    handles = [plt.Rectangle((0, 0), 1, 1, color=color) for color in (FREE, CLEARING, EXAM)]
    figure.legend(handles, ["Free", "Clearing out", "Exam"], loc="outside lower center", ncols=3, frameon=False)
    return figure


def _overview(schedule: Schedule):
    """How many study rooms can be used for a useful stretch, through each day."""
    rooms = schedule.study_rooms
    opening = datetime.combine(date.min, DAY_START)
    steps = range(int((timedelta(hours=DAY_END.hour - DAY_START.hour) - USEFUL_STAY) / COUNT_STEP) + 1)
    times = [(opening + step * COUNT_STEP).time() for step in steps]
    counts = [
        [len(rooms & schedule.free_rooms(datetime.combine(day, moment), USEFUL_STAY).keys()) for moment in times]
        for day in schedule.days
    ]
    figure, axes = plt.subplots(figsize=(15, 0.5 * len(schedule.days) + 1.7), layout="constrained")
    colors = matplotlib.colors.LinearSegmentedColormap.from_list("free", ["#f4faf6", "#62bd8b"])
    axes.pcolormesh(counts, cmap=colors, vmin=0, vmax=len(rooms), edgecolors="white", linewidth=2)
    for row, day_counts in enumerate(counts):
        for column, count in enumerate(day_counts):
            axes.text(column + 0.5, row + 0.5, count, ha="center", va="center", fontsize=10, color=INK)
    axes.set_yticks([row + 0.5 for row in range(len(schedule.days))], [f"{d:%a %b} {d.day}" for d in schedule.days], fontsize=10, color=INK)
    axes.invert_yaxis()
    axes.set_xticks([step for step in steps if step % 2 == 0], [_hour_label(DAY_START.hour + step // 2) for step in steps if step % 2 == 0], fontsize=10, color=MUTED)
    axes.xaxis.tick_top()
    _finish(axes, f"How many of {len(rooms)} rooms you can use for the next hour or more, by arrival time")
    return figure


def _bar(axes, row: int, start: datetime, end: datetime, color: str, label: str = "") -> None:
    opening = datetime.combine(start.date(), datetime.min.time())
    left, width = (start - opening) / timedelta(hours=1), (end - start) / timedelta(hours=1)
    axes.barh(row, width, left=left, height=0.82, color=color, edgecolor="white", linewidth=1.5)
    if label:
        axes.text(left + width / 2, row, label, ha="center", va="center", fontsize=9, color=INK)


def _finish(axes, title: str) -> None:
    axes.set_title(title, loc="left", fontsize=16, color=INK, pad=14, fontweight="bold")
    axes.tick_params(length=0)
    axes.spines[:].set_visible(False)
    axes.set_xlabel(NOTE, loc="right", fontsize=9, color=MUTED, labelpad=10)
    axes.xaxis.set_label_position("bottom")


def _hour_label(hour: int) -> str:
    return f"{(hour - 1) % 12 + 1} {'AM' if hour < 12 else 'PM'}"
