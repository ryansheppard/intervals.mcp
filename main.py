import os
from typing import Any

import httpx
from fastmcp import FastMCP

ATHLETE_ID = os.environ["INTERVALS_ATHLETE_ID"]
API_KEY = os.environ["INTERVALS_API_KEY"]
BASE_URL = "https://intervals.icu/api/v1"

mcp = FastMCP("intervals")


def _client() -> httpx.Client:
    return httpx.Client(auth=("API_KEY", API_KEY), base_url=BASE_URL)


def _get(path: str, params: dict[str, Any] | None = None) -> Any:
    with _client() as client:
        r = client.get(path, params=params)
        r.raise_for_status()
        return r.json()


@mcp.tool()
def get_athlete() -> dict:
    """Get athlete profile including sport zones and thresholds."""
    return _get(f"/athlete/{ATHLETE_ID}")


@mcp.tool()
def get_activities(
    oldest: str | None = None,
    newest: str | None = None,
    sport_type: str | None = None,
) -> list:
    """List activities with optional filters. Each activity's gear field is enriched with full gear details.

    Args:
        oldest: Start date in YYYY-MM-DD format (inclusive).
        newest: End date in YYYY-MM-DD format (inclusive).
        sport_type: Filter by sport type (e.g. 'Ride', 'Run', 'Swim').
    """
    params: dict[str, Any] = {}
    if oldest:
        params["oldest"] = oldest
    if newest:
        params["newest"] = newest
    activities = _get(f"/athlete/{ATHLETE_ID}/activities", params)
    if sport_type:
        activities = [a for a in activities if a.get("type") == sport_type]

    gear_by_id = {g["id"]: g for g in _get(f"/athlete/{ATHLETE_ID}/gear")}
    for activity in activities:
        if gear_id := (activity.get("gear") or {}).get("id"):
            activity["gear"] = gear_by_id.get(gear_id)

    return activities


@mcp.tool()
def get_activity_detail(activity_id: str) -> dict:
    """Get full detail for a single activity including laps and intervals.

    Args:
        activity_id: The activity ID (visible in the intervals.icu URL).
    """
    return _get(f"/activity/{activity_id}")


@mcp.tool()
def get_fitness(
    oldest: str | None = None,
    newest: str | None = None,
) -> list:
    """Get CTL/ATL/TSB fitness time series.

    Args:
        oldest: Start date in YYYY-MM-DD format (inclusive).
        newest: End date in YYYY-MM-DD format (inclusive).
    """
    params: dict[str, Any] = {}
    if oldest:
        params["oldest"] = oldest
    if newest:
        params["newest"] = newest
    return _get(f"/athlete/{ATHLETE_ID}/wellness", params)


@mcp.tool()
def get_wellness(
    oldest: str | None = None,
    newest: str | None = None,
) -> list:
    """Get wellness data including HRV, resting HR, sleep, and fatigue scores.

    Args:
        oldest: Start date in YYYY-MM-DD format (inclusive).
        newest: End date in YYYY-MM-DD format (inclusive).
    """
    params: dict[str, Any] = {}
    if oldest:
        params["oldest"] = oldest
    if newest:
        params["newest"] = newest
    return _get(f"/athlete/{ATHLETE_ID}/wellness", params)


@mcp.tool()
def get_activity_notes(activity_id: str) -> list:
    """Get athlete notes/messages for a single activity.

    Args:
        activity_id: The activity ID (visible in the intervals.icu URL).
    """
    return _get(f"/activity/{activity_id}/messages")


@mcp.tool()
def get_events(
    oldest: str | None = None,
    newest: str | None = None,
) -> list:
    """Get planned workouts and races from the calendar.

    Args:
        oldest: Start date in YYYY-MM-DD format (inclusive).
        newest: End date in YYYY-MM-DD format (inclusive).
    """
    params: dict[str, Any] = {}
    if oldest:
        params["oldest"] = oldest
    if newest:
        params["newest"] = newest
    return _get(f"/athlete/{ATHLETE_ID}/events", params)


@mcp.prompt()
def weekly_review() -> str:
    """Weekly training recap covering activities, compliance, fitness trends, wellness, and the week ahead."""
    return (
        "Pull my intervals.icu data and give me a full weekly training recap:\n"
        "1. Activity recap with key metrics (distance, NP, avg HR, decoupling, load) for each session — also fetch notes via get_activity_notes for each activity and include any athlete comments. For outdoor activities (Run, TrailRun, Ride, GravelRide, Ski, etc.), also pull weather conditions (temperature, wind, humidity, description) from get_activity_detail and include them in the session summary.\n"
        "2. Planned vs actual compliance using get_events\n"
        "3. CTL/ATL/TSB trend and what it means for the week ahead\n"
        "4. HRV and sleep summary — any patterns worth noting\n"
        "5. Upcoming week plan from get_events and any flags or sequencing concerns\n\n"
        "Use today's date to determine the past 7 days automatically."
    )


def main():
    host = os.environ.get("MCP_HOST", "0.0.0.0")
    port = int(os.environ.get("MCP_PORT", "8000"))
    mcp.run(transport="http", host=host, port=port)


if __name__ == "__main__":
    main()
