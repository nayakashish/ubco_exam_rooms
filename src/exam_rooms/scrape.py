"""Download the UBCO exam schedule and save it as JSON."""

import json
from datetime import datetime
from pathlib import Path

import requests
from bs4 import BeautifulSoup

SCHEDULE_URL = "https://students.ok.ubc.ca/courses-money-enrolment/exams/exam-schedule/"
DATA_FILE = Path(__file__).resolve().parents[2] / "data" / "exams.json"


class ScheduleError(Exception):
    """The exam schedule could not be downloaded or understood."""


def fetch_html(url: str = SCHEDULE_URL) -> str:
    try:
        response = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
        response.raise_for_status()
    except requests.RequestException as error:
        raise ScheduleError(f"Could not download the exam schedule: {error}") from error
    return response.text


def parse_html(html: str) -> dict:
    """Return the schedule title and one entry per table row."""
    section = BeautifulSoup(html, "html.parser").find(id="exams")
    rows = section.select("tbody tr") if section else []
    exams = [_parse_row(row) for row in rows]
    if not exams:
        raise ScheduleError("No exams found on the page. It may be empty or have a new layout.")
    heading = section.find("h2")
    return {"title": heading.get_text(strip=True) if heading else "Final Exams", "exams": exams}


def _parse_row(row) -> dict:
    cells = [" ".join(cell.get_text().split()) for cell in row.find_all("td")]
    try:
        course, when, room = cells[:3]
        start = datetime.strptime(when, "%B %d, %Y %I:%M%p")
    except ValueError as error:
        raise ScheduleError(f"Unexpected row in the exam table: {cells}") from error
    return {"course": course, "start": start.isoformat(timespec="minutes"), "room": room}


def update(path: Path = DATA_FILE) -> dict:
    """Download the current schedule and replace the saved copy."""
    data = {
        "source": SCHEDULE_URL,
        "fetched_at": datetime.now().isoformat(timespec="minutes"),
        **parse_html(fetch_html()),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1) + "\n")
    return data


def load(path: Path = DATA_FILE) -> dict:
    """Read the saved schedule, downloading it first if there is none."""
    return json.loads(path.read_text()) if path.exists() else update(path)
