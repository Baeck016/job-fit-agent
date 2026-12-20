"""Unit tests for the agent's tools. No LLM or running API needed: requests is mocked."""
from unittest.mock import MagicMock, patch

import requests

import tools


def fake_response(status=200, payload=None, text=""):
    response = MagicMock()
    response.status_code = status
    response.json.return_value = payload
    response.text = text
    return response


@patch("tools.requests.get")
def test_rank_jobs_sends_limit_and_applied_flag(mock_get):
    mock_get.return_value = fake_response(payload=[{"jobId": "eclipse-grad-python", "score": 0.67}])

    result = tools.rank_jobs.invoke({"limit": 5})

    assert result[0]["score"] == 0.67
    args, kwargs = mock_get.call_args
    assert args[0].endswith("/fit")
    assert kwargs["params"] == {"limit": 5, "includeApplied": "false"}


@patch("tools.requests.get")
def test_skill_gaps_calls_gaps_endpoint(mock_get):
    mock_get.return_value = fake_response(payload=[{"skill": "Docker", "impact": 4.0}])

    tools.skill_gaps.invoke({"limit": 3})

    args, kwargs = mock_get.call_args
    assert args[0].endswith("/gaps")
    assert kwargs["params"] == {"limit": 3}


@patch("tools.requests.get")
def test_unknown_job_returns_not_found(mock_get):
    mock_get.return_value = fake_response(status=404)

    assert tools.job_fit.invoke({"job_id": "missing"}) == {"error": "Not found"}


@patch("tools.requests.get")
def test_api_error_is_reported_not_raised(mock_get):
    mock_get.return_value = fake_response(status=400, text="limit must be between 1 and 100")

    assert "400" in tools.rank_jobs.invoke({"limit": 500})["error"]


@patch("tools.requests.get", side_effect=requests.ConnectionError())
def test_unreachable_api_gives_readable_error(_mock_get):
    assert tools.get_profile.invoke({}) == {"error": "Job-fit API is unreachable: ConnectionError"}
