import pytest

from exam_rooms import cli, images, page, scrape

DATA = {
    "title": "Finals", "source": "https://example.com", "fetched_at": "2026-12-12T09:00",
    "exams": [
        {"course": "A 1", "start": "2026-12-14T12:00", "room": "LIB 305"},
        {"course": "B <2>", "start": "2026-12-14T19:00", "room": "ART 366"},
        {"course": "C 3", "start": "2026-12-14T19:00", "room": "GYM"},
    ],
}


@pytest.fixture(autouse=True)
def saved_schedule(monkeypatch):
    monkeypatch.setattr(scrape, "load", lambda: DATA)


def test_free_lists_rooms(capsys):
    assert cli.main(["free", "2026-12-14", "1pm"]) == 0
    out = capsys.readouterr().out
    assert "1 of 2 rooms free" in out
    assert "ART 366" in out and "LIB 305" not in out and "GYM" not in out


def test_building_filter(capsys):
    assert cli.main(["free", "2026-12-14", "4pm", "--building", "lib"]) == 0
    out = capsys.readouterr().out
    assert "LIB 305" in out and "ART 366" not in out


def test_interactive(capsys, monkeypatch):
    answers = iter(["nope", "2026-12-14", "1", "1pm"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    assert cli.main([]) == 0
    assert "ART 366" in capsys.readouterr().out


def test_room(capsys):
    assert cli.main(["room", "lib305"]) == 0
    assert "8:00 AM to 11:40 AM, 2:30 PM to 10:00 PM" in capsys.readouterr().out


@pytest.mark.parametrize("argv, message", [
    (["free", "2026-12-25", "1pm"], "no exams"),
    (["free", "2026-12-14", "11pm"], "Pick a time"),
    (["free", "2026-12-14", "1pm", "--building", "ZZZ"], "No exam rooms"),
    (["room", "LIB 999"], "not in the exam schedule"),
])
def test_errors_are_readable(capsys, argv, message):
    assert cli.main(argv) == 1
    assert message in capsys.readouterr().err


def test_charts_writes_files_and_says_where(capsys, tmp_path, monkeypatch):
    monkeypatch.setattr(images.write_images, "__defaults__", (tmp_path,))
    monkeypatch.setattr(page.write_page, "__defaults__", (tmp_path / "rooms.html",))
    assert cli.main(["charts"]) == 0
    assert sorted(path.name for path in tmp_path.iterdir()) == ["2026-12-14.png", "overview.png", "rooms.html"]
    out = capsys.readouterr().out
    assert str(tmp_path) in out and "rooms.html" in out
