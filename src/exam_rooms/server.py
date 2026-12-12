"""Serve the interactive page."""

from datetime import timedelta

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse

from exam_rooms import scrape
from exam_rooms.page import build_page, page_data
from exam_rooms.schedule import DEFAULT_BUFFER, Schedule


def create_app(buffer: timedelta = DEFAULT_BUFFER) -> FastAPI:
    app = FastAPI(title="Exam rooms")

    def to_page_data(saved: dict) -> dict:
        return page_data(Schedule(saved["exams"], buffer), saved)

    @app.get("/", response_class=HTMLResponse, summary="The interactive page")
    def index() -> str:
        return build_page(to_page_data(scrape.load()), live=True)

    @app.get("/api/schedule", summary="Free times and exams for every room and day")
    def schedule() -> dict:
        return to_page_data(scrape.load())

    @app.post("/api/update", summary="Download the latest exam schedule")
    def update() -> dict:
        try:
            return to_page_data(scrape.update())
        except scrape.ScheduleError as error:
            raise HTTPException(503, "The exam schedule could not be downloaded.") from error

    return app
