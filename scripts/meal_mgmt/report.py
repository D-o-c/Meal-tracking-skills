"""Weekly summary generation."""

from datetime import date, timedelta
from typing import Any

from .config import MEAL_NAMES, MEAL_DATA_DIR, TOTAL_KEYS


def _iso_week_start(day: date) -> date:
    """Return Monday of the ISO week containing `day`."""
    # ISO weekday: Monday=1 .. Sunday=7
    return day - timedelta(days=day.weekday())


def generate_weekly_report(day_in_week: date) -> dict[str, Any]:
    """Generate a weekly summary for the Mon-Sun week containing `day_in_week`.

    Returns a dict with:
      - week_start: ISO date string of Monday
      - week_end: ISO date string of Sunday
      - days: dict keyed by ISO date string
      - averages: per-nutrient weekly averages (over days with data)
      - summary: {days_with_data, days_no_data}
    """
    import json

    monday = _iso_week_start(day_in_week)
    sunday = monday + timedelta(days=6)

    days: dict[str, Any] = {}
    days_with_data = 0
    days_no_data = 0

    week_totals = {k: 0.0 for k in TOTAL_KEYS}

    for offset in range(7):
        d = monday + timedelta(days=offset)
        iso = d.isoformat()
        filepath = MEAL_DATA_DIR / f"{iso}.json"

        if filepath.exists():
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)

            day_total = {k: 0.0 for k in TOTAL_KEYS}
            meal_statuses = {}

            for meal_name in MEAL_NAMES:
                meal = data["meals"][meal_name]
                meal_statuses[meal_name] = meal["status"]
                for k in TOTAL_KEYS:
                    day_total[k] += meal["totals"].get(k, 0)

            for k in TOTAL_KEYS:
                week_totals[k] += day_total[k]

            days[iso] = {
                "date": iso,
                "day_name": d.strftime("%A"),
                "has_data": True,
                "totals": {k: round(v, 2) for k, v in day_total.items()},
                "meal_statuses": meal_statuses,
            }
            days_with_data += 1
        else:
            meal_statuses = {name: "no_data" for name in MEAL_NAMES}
            days[iso] = {
                "date": iso,
                "day_name": d.strftime("%A"),
                "has_data": False,
                "totals": None,
                "meal_statuses": meal_statuses,
            }
            days_no_data += 1

    averages = {}
    if days_with_data > 0:
        averages = {k: round(week_totals[k] / days_with_data, 2) for k in TOTAL_KEYS}
    else:
        averages = {k: 0 for k in TOTAL_KEYS}

    return {
        "week_start": monday.isoformat(),
        "week_end": sunday.isoformat(),
        "days": days,
        "averages": averages,
        "summary": {
            "days_with_data": days_with_data,
            "days_no_data": days_no_data,
        },
    }


def format_day_status(day_data: dict[str, Any]) -> dict[str, Any]:
    """Format a day's data for the status command (concise view)."""
    result = {"date": day_data["date"], "meals": {}}
    for meal_name in MEAL_NAMES:
        meal = day_data["meals"][meal_name]
        entry: dict[str, Any] = {"status": meal["status"]}
        if meal["status"] == "logged":
            entry["totals"] = meal["totals"]
            entry["item_count"] = len(meal["items"])
        result["meals"][meal_name] = entry
    return result