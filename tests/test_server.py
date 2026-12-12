import pytest
from fastapi.testclient import TestClient

from exam_rooms import scrape
from exam_rooms.server import create_app

DATA = {
    "title": "Finals", "source": "https://example.com", "fetched_at": "2026-12-12T09:00",
    "exams": [
        {"course": "A </script>", "start": "2026-12-14T12:00", "room": "LIB 305"},
        {"course": "B 2", "start": "2026-12-14T19:00", "room": "GYM"},
    ],
}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(scrape, "load", lambda: DATA)
    return TestClient(create_app())


def test_schedule_has_free_times_in_minutes(client):
    data = client.get("/api/schedule").json()
    assert data["rooms"] == ["LIB 305"]
    day = data["days"]["2026-12-14"]["LIB 305"]
    assert day["free"] == [[480, 700], [870, 1320]]
    assert day["exams"][0]["blocked"] == 700


def test_page_is_complete_and_escapes_data(client):
    page = client.get("/").text
    assert "A \\u003c/script>" in page and "A </script>" not in page
    assert '"live": true' in page
    assert not any(marker in page for marker in ("/*STYLE*/", "/*LOGIC*/", "/*PAGE*/", "/*DATA*/"))


def test_update_returns_the_new_schedule(client, monkeypatch):
    monkeypatch.setattr(scrape, "update", lambda: {**DATA, "fetched_at": "2026-12-13T09:00"})
    assert client.post("/api/update").json()["fetchedAt"] == "2026-12-13T09:00"


def test_failed_update_is_503(client, monkeypatch):
    def fail():
        raise scrape.ScheduleError("secret detail")

    monkeypatch.setattr(scrape, "update", fail)
    response = client.post("/api/update")
    assert response.status_code == 503
    assert "secret" not in response.text
