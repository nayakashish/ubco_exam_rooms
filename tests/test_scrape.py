import pytest
import requests

from exam_rooms import scrape

PAGE = """<div id="exams"><h2>2026 Winter Term 1 Final Exams</h2><table>
<thead><tr><th>Course Name</th><th>Exam Day and Time</th></tr></thead><tbody>
<tr><td>COSC_O 111.001</td><td>December 14, 2026  7:00PM</td><td> LIB 305 </td><td></td></tr>
</tbody></table></div>"""


def test_parses_rows():
    data = scrape.parse_html(PAGE)
    assert data["title"] == "2026 Winter Term 1 Final Exams"
    assert data["exams"] == [{"course": "COSC_O 111.001", "start": "2026-12-14T19:00", "room": "LIB 305"}]


@pytest.mark.parametrize("html", ["<html></html>", '<div id="exams"></div>', PAGE.replace("December", "Smarch")])
def test_rejects_unexpected_pages(html):
    with pytest.raises(scrape.ScheduleError):
        scrape.parse_html(html)


def test_failed_download_keeps_saved_copy(tmp_path, monkeypatch):
    def fail(*args, **kwargs):
        raise requests.ConnectionError("offline")

    monkeypatch.setattr(scrape.requests, "get", fail)
    saved = tmp_path / "exams.json"
    saved.write_text("{}")
    with pytest.raises(scrape.ScheduleError):
        scrape.update(saved)
    assert saved.read_text() == "{}"
