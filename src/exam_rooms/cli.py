"""Command line interface."""

import argparse
import sys
from datetime import date, datetime, timedelta

from exam_rooms import scrape
from exam_rooms.schedule import DAY_END, DAY_START, DEFAULT_BUFFER, Schedule
from exam_rooms.when import format_day, format_length, format_time, parse_day, parse_time

STALE_AFTER = timedelta(days=2)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="exam-rooms",
        description="Find rooms to study in during UBCO finals. Run with no command to be asked for a day and time.",
    )
    parser.add_argument(
        "--buffer",
        type=int,
        default=int(DEFAULT_BUFFER.total_seconds() // 60),
        metavar="MIN",
        help="minutes before an exam that the room stops being usable (default: %(default)s)",
    )
    commands = parser.add_subparsers(dest="command")

    free = commands.add_parser("free", help="list the rooms free at a day and time")
    free.add_argument("day", nargs="?", default="today", help="today, tomorrow, sat, 'dec 15', 2026-12-15")
    free.add_argument("time", nargs="?", default="now", help="now, 2pm, 2:30pm, 14:30")
    free.add_argument("--for", dest="stay", type=float, default=0, metavar="HOURS", help="only rooms free this long")
    free.add_argument("--building", metavar="CODE", help="only this building, such as LIB or EME")

    room = commands.add_parser("room", help="show when one room is free, for every exam day")
    room.add_argument("name", nargs="+", help="such as LIB 305")

    serve = commands.add_parser("serve", help="run the interactive page")
    serve.add_argument("--host", default="127.0.0.1", help="0.0.0.0 lets other devices on the network connect")
    serve.add_argument("--port", type=int, default=8000)

    commands.add_parser("charts", help="write the image charts and an offline copy of the page")
    commands.add_parser("update", help="download the latest exam schedule and rebuild the charts")
    return parser


def show_free(schedule: Schedule, at: datetime, stay: timedelta, building: str | None) -> None:
    if at.date() not in schedule.days:
        first, last = schedule.days[0], schedule.days[-1]
        raise ValueError(
            f"{format_day(at.date())} has no exams in the schedule. It covers {format_day(first)} to {format_day(last)}."
        )
    if not DAY_START <= at.time() < DAY_END:
        raise ValueError(f"Pick a time from {DAY_START:%H:%M} up to {DAY_END:%H:%M}.")
    rooms = [r for r in schedule.rooms if r in schedule.study_rooms]
    if building:
        rooms = [r for r in rooms if r.split()[0] == building.upper()]
        if not rooms:
            raise ValueError(f"No exam rooms in building '{building}'.")
    free = {r: w for r, w in schedule.free_rooms(at, stay).items() if r in rooms}

    wanted = f" for at least {format_length(stay)}" if stay else ""
    print(f"\n{format_day(at.date())} at {format_time(at)}: {len(free)} of {len(rooms)} rooms free{wanted}\n")
    if free:
        print(f"  {'Room':<10}{'Free until':<14}Time left")
    for room, window in free.items():
        until = "end of day" if window.end.time() == DAY_END else format_time(window.end)
        print(f"  {room:<10}{until:<14}{format_length(window.end - at)}")


def show_room(schedule: Schedule, name: str) -> None:
    wanted = name.upper().replace(" ", "")
    room = next((r for r in schedule.rooms if r.replace(" ", "") == wanted), None)
    if room is None:
        raise ValueError(f"'{name}' is not in the exam schedule. Rooms: {', '.join(schedule.rooms)}")
    print(f"\n{room} is free:\n")
    for day in schedule.days:
        windows = schedule.free_windows(room, day)
        times = ", ".join(f"{format_time(w.start)} to {format_time(w.end)}" for w in windows)
        print(f"  {day:%a %b} {day.day}  {times}")


def ask(question: str, parse):
    while True:
        try:
            return parse(input(question))
        except ValueError as error:
            print(error)


def ask_when(now: datetime) -> datetime:
    day: date = ask("Day (today, tomorrow, sat, dec 15) [today]: ", lambda text: parse_day(text, now.date()))
    return datetime.combine(day, ask("Time (now, 2pm, 14:30) [now]: ", lambda text: parse_time(text, now.time())))


def write_charts(schedule: Schedule, data: dict) -> None:
    from exam_rooms import images, page

    paths = images.write_images(schedule)
    print(f"Images: {paths[0].parent} ({len(paths)} PNG files)")
    print(f"Offline page: {page.write_page(page.page_data(schedule, data))}")


def serve(args: argparse.Namespace) -> None:
    import uvicorn

    from exam_rooms.server import create_app

    print(f"Open http://localhost:{args.port} in your browser. Press Ctrl+C to stop.")
    uvicorn.run(create_app(timedelta(minutes=args.buffer)), host=args.host, port=args.port, log_level="warning")


def show_footer(data: dict, now: datetime) -> None:
    fetched = datetime.fromisoformat(data["fetched_at"])
    print(f"\nSchedule checked {format_day(fetched.date())}. Other bookings and building hours are not included.")
    if now - fetched > STALE_AFTER:
        print("Exam details may have changed. Run 'exam-rooms update' to refresh.")


def run(args: argparse.Namespace, now: datetime) -> None:
    if args.buffer < 0:
        raise ValueError("--buffer cannot be negative.")
    data = scrape.update() if args.command == "update" else scrape.load()
    schedule = Schedule(data["exams"], timedelta(minutes=args.buffer))

    if args.command == "serve":
        serve(args)
    elif args.command in ("charts", "update"):
        if args.command == "update":
            print(f"Saved {len(data['exams'])} exams.")
        write_charts(schedule, data)
    elif args.command == "room":
        show_room(schedule, " ".join(args.name))
        show_footer(data, now)
    elif args.command == "free":
        at = datetime.combine(parse_day(args.day, now.date()), parse_time(args.time, now.time()))
        show_free(schedule, at, timedelta(hours=args.stay), args.building)
        show_footer(data, now)
    else:
        show_free(schedule, ask_when(now), timedelta(0), None)
        show_footer(data, now)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        run(args, datetime.now())
    except (ValueError, scrape.ScheduleError) as error:
        print(error, file=sys.stderr)
        return 1
    except (EOFError, KeyboardInterrupt):
        print()
        return 130
    return 0
