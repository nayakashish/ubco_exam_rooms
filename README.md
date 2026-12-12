# exam-rooms

Find rooms to study in on campus during UBC Okanagan finals. It reads the
[official exam schedule](https://students.ok.ubc.ca/courses-money-enrolment/exams/exam-schedule/)
and works out when each exam room is empty.

## Setup

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
```

## Use

```sh
exam-rooms                          # asks for a day and time
exam-rooms free                     # free right now
exam-rooms free mon 2:45pm          # free at a day and time
exam-rooms free "dec 15" 2:30pm --for 2 --building LIB
exam-rooms room LIB 305             # one room, every exam day
exam-rooms charts --open            # timelines for all rooms and days
exam-rooms update                   # download the latest schedule, rebuild charts
```

The charts are one file, `charts/rooms.html`. It works offline, so you can send it to your phone.

## How free time is worked out

- An exam takes 2 hours 30 minutes.
- A room stops counting as free 20 minutes before an exam. Change this with
  `--buffer`, which goes before the command: `exam-rooms --buffer 10 free`.
- The day runs from 8 AM to 10 PM.
- Online exams are ignored. The gym is in the charts but not in the `free` list.

## Limits

- Only rooms used for finals are known. Other rooms on campus are not listed.
- Free means no final is scheduled. Other bookings, locked doors and building hours are not checked.
- The schedule is a saved copy in `data/exams.json`. Exam details can change, so run `exam-rooms update` now and then.

## Tests

```sh
pytest
```
