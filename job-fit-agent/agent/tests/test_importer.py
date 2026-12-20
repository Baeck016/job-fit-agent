"""Tests for the importer. Online sources are mocked, and --dry-run means no database is touched."""
import json
from unittest.mock import patch

import importer

REMOTIVE_RESPONSE = {"jobs": [{
    "id": 123, "title": "Junior Backend Engineer", "company_name": "Acme", "url": "https://remotive.com/jobs/123",
    "candidate_required_location": "Worldwide", "job_type": "full_time",
    "description": "<p>Python and Docker required.</p><p>Kubernetes is a plus.</p>"}]}


@patch("importer.requests.get")
def test_remotive_jobs_keep_source_and_link(mock_get):
    mock_get.return_value.json.return_value = REMOTIVE_RESPONSE

    jobs = importer.from_remotive("python", 5, importer.load_skills())

    assert jobs[0]["_id"] == "remotive-123"
    assert jobs[0]["source"] == "remotive"
    assert jobs[0]["url"] == "https://remotive.com/jobs/123"
    assert jobs[0]["mustHave"] == ["Python", "Docker"]
    assert jobs[0]["niceToHave"] == ["Kubernetes"]


@patch("importer.requests.get")
def test_arbeitnow_filters_by_search(mock_get):
    mock_get.return_value.json.return_value = {"data": [
        {"slug": "a", "title": "Python Developer", "company_name": "X", "location": "Berlin",
         "url": "https://arbeitnow.com/a", "description": "Python", "job_types": []},
        {"slug": "b", "title": "Sales Manager", "company_name": "Y", "location": "Munich",
         "url": "https://arbeitnow.com/b", "description": "Sales", "job_types": []}]}

    jobs = importer.from_arbeitnow("python", 10, importer.load_skills())

    assert [j["_id"] for j in jobs] == ["arbeitnow-a"]


def test_text_dry_run_prints_job(tmp_path, capsys):
    ad = tmp_path / "ad.txt"
    ad.write_text("We need Python and MongoDB. Docker is an advantage. Fresh graduates welcome.", encoding="utf-8")

    importer.main(["--dry-run", "text", "--file", str(ad), "--title", "Graduate Engineer", "--company", "Acme HK"])

    job = json.loads(capsys.readouterr().out)[0]
    assert job["_id"] == "acme-hk-graduate-engineer"
    assert job["mustHave"] == ["Python", "MongoDB"]
    assert job["niceToHave"] == ["Docker"]
    assert job["minYears"] == 0
