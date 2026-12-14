# exam-rooms

Find rooms to study in on campus during UBC Okanagan finals. It reads the
[official exam schedule](https://students.ok.ubc.ca/courses-money-enrolment/exams/exam-schedule/)
and works out when each exam room is empty.

<p align="center">
  <img src="screenshots/dashboard.png" width="100%" alt="The page showing five library rooms free this afternoon, with when to leave each one">
</p>
<p align="center">
  <img src="screenshots/dashboard_filtered.png" width="54%" alt="Results for one building on Monday at 11 AM, with a note that an exam just ended">
  <img src="screenshots/whole_day.png" width="43.6%" alt="Timeline of every room for a whole day, showing free, clearing out and exam times">
</p>

The app doesn't guarantee availability as rooms may be booked outside of the exam schedule page or closed for other reasons.
Currently built for W26T1 and untested if the `check again` button works with newly posted exam schedules.

## Setup

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
```

## The page

```sh
exam-rooms serve
```

This runs a small FastAPI server and prints the address, normally <http://localhost:8000>. Open it yourself; nothing opens on its own. To use a different port, pass `--port`, e.g. `exam-rooms serve --port 9000`.

- Pick a day, an arrival time, how long you need, and a building.
- Each room shows when you have to leave, and another room to try if it is locked.
- "Use this room" keeps a leave-by countdown at the top. It counts your own exams too, and can swap rooms if you find it locked.
- "My exams" finds a room before your exam, or a room to write an online exam in.
- Star the rooms you like and hide the ones that are locked. Choices stay in your browser.

**On a phone:** send yourself `charts/rooms.html`. It is the same page with the schedule built in, and needs no
server. Open it in your phone's browser, since a file preview may not run it. On a shared network (like tailscale), `exam-rooms serve --host 0.0.0.0` also lets other devices reach your laptop,
but campus Wi-Fi may block that.

## The command line

```sh
exam-rooms                          # asks for a day and time
exam-rooms free                     # free right now
exam-rooms free mon 2:45pm          # free at a day and time
exam-rooms free "dec 15" 2:30pm --for 2 --building LIB
exam-rooms room LIB 305             # one room, every exam day
exam-rooms charts                   # write the images and the offline page, and say where
exam-rooms update                   # download the latest schedule, then do the same
```

## The image charts

`charts/overview.png` counts the rooms you can use for an hour or more at each time.
`charts/2026-12-14.png` and the others show every room for one day.

## How free time is worked out

- An exam takes 2 hours 30 minutes.
- A room stops counting as free 20 minutes before an exam. Change this with
  `--buffer`, which goes before the command: `exam-rooms --buffer 10 free`.
- The day runs from 8 AM to 10 PM.
- Online exams are ignored. The gym is only in the daily images.

## Limits

- Only rooms used for finals are known. Other rooms on campus are not listed.
- Free means no final is scheduled. Other bookings, locked doors and building hours are not checked.
- The schedule is a saved copy in `data/exams.json`. Exam details can change, so run `exam-rooms update` now and then.

## Tests

```sh
pytest
node --test tests/logic.test.js    # the page's search logic, needs Node
```
