"""Tools the agent can call. Each one wraps a REST call to the Java job-fit API.

Kept separate from agent.py so they can be unit-tested without an LLM.
"""
import os

import requests
from langchain_core.tools import tool

API_URL = os.getenv("JOBFIT_API_URL", "http://localhost:8080/api")
TIMEOUT_SECONDS = 10


def _get(path: str, params: dict | None = None):
    """GET an API path and return parsed JSON, or a short error message the LLM can read."""
    try:
        response = requests.get(f"{API_URL}{path}", params=params, timeout=TIMEOUT_SECONDS)
    except requests.RequestException as exc:
        return {"error": f"Job-fit API is unreachable: {exc.__class__.__name__}"}
    if response.status_code == 404:
        return {"error": "Not found"}
    if response.status_code >= 400:
        return {"error": f"Job-fit API returned {response.status_code}: {response.text[:200]}"}
    return response.json()


@tool
def rank_jobs(limit: int = 10, include_applied: bool = False):
    """Rank saved jobs by how well I fit them, best first.

    Each result has a score (0 to 1), matched and missing must-have and nice-to-have skills,
    weak skills, and blockers such as a required language or years of experience.

    Args:
        limit: how many jobs to return, 1 to 100.
        include_applied: include jobs I have already applied to.
    """
    return _get("/fit", {"limit": limit, "includeApplied": str(include_applied).lower()})


@tool
def job_fit(job_id: str):
    """My fit for one job: score, matched and missing skills, weak skills and blockers."""
    return _get(f"/jobs/{job_id}/fit")


@tool
def skill_gaps(limit: int = 8):
    """Skills that would lift my fit the most across all saved jobs, biggest impact first.

    Each has my current level, how many jobs ask for it, a quick project to build it, and days needed.
    """
    return _get("/gaps", {"limit": limit})


@tool
def search_jobs(skill: str):
    """Saved jobs that ask for a skill, e.g. "Docker" or "MongoDB"."""
    return _get("/jobs", {"skill": skill})


@tool
def get_profile():
    """My profile: skills with level and evidence, languages, years of experience, target roles."""
    return _get("/profile")


ALL_TOOLS = [rank_jobs, job_fit, skill_gaps, search_jobs, get_profile]
