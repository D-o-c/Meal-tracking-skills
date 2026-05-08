"""CRUD operations on daily JSON meal files."""

import json
from datetime import date
from pathlib import Path
from typing import Any

import jsonschema

from .config import MEAL_DATA_DIR, MEAL_NAMES, TOTAL_KEYS, VALID_STATUSES
from .schemas import DAY_FILE_SCHEMA, FOOD_ITEM_SCHEMA


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _day_filepath(day_date: date) -> Path:
    return MEAL_DATA_DIR / f"{day_date.isoformat()}.json"


def _empty_meal() -> dict[str, Any]:
    return {
        "status": "pending",
        "items": [],
        "totals": {k: 0 for k in TOTAL_KEYS},
        "note": "",
    }


def _empty_day(day_date: date) -> dict[str, Any]:
    return {
        "date": day_date.isoformat(),
        "meals": {name: _empty_meal() for name in MEAL_NAMES},
    }


def _validate_day(data: dict[str, Any]) -> None:
    """Validate a day dict against the schema. Raises jsonschema.ValidationError."""
    jsonschema.validate(instance=data, schema=DAY_FILE_SCHEMA)


def _validate_items(items: list[dict[str, Any]]) -> None:
    """Validate each food item against the food_item schema."""
    for item in items:
        jsonschema.validate(instance=item, schema=FOOD_ITEM_SCHEMA)


def _calc_totals(items: list[dict[str, Any]]) -> dict[str, float]:
    """Sum nutrient totals from a list of food items."""
    totals = {k: 0.0 for k in TOTAL_KEYS}
    for item in items:
        for key in TOTAL_KEYS:
            totals[key] += float(item.get(key, 0))
    # Round to reasonable precision
    return {k: round(v, 2) for k, v in totals.items()}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def _migrate_day(data: dict[str, Any]) -> dict[str, Any]:
    """Ensure all meal keys exist. Adds missing meals as empty (backward compat)."""
    for name in MEAL_NAMES:
        if name not in data.get("meals", {}):
            data.setdefault("meals", {})[name] = _empty_meal()
    return data


def load_day(day_date: date) -> dict[str, Any] | None:
    """Load a day file. Returns None if file doesn't exist.
    Automatically migrates files missing new meal keys."""
    path = _day_filepath(day_date)
    if not path.exists():
        return None
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return _migrate_day(data)


def save_day(data: dict[str, Any]) -> None:
    """Validate and save a day file. Raises on validation failure."""
    _validate_day(data)
    path = _day_filepath(date.fromisoformat(data["date"]))
    MEAL_DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def get_or_create_day(day_date: date) -> dict[str, Any]:
    """Load an existing day file, or create a blank one."""
    data = load_day(day_date)
    if data is not None:
        return data
    data = _empty_day(day_date)
    save_day(data)
    return data


def log_meal(day_date: date, meal: str, items: list[dict[str, Any]], note: str | None = None) -> dict[str, Any]:
    """Log items into a meal. Appends if already logged, recalculates totals."""
    if meal not in MEAL_NAMES:
        raise ValueError(f"Invalid meal '{meal}'. Must be one of: {', '.join(MEAL_NAMES)}")
    _validate_items(items)

    day = get_or_create_day(day_date)
    meal_data = day["meals"][meal]

    # Append items (don't replace)
    meal_data["items"].extend(items)
    meal_data["totals"] = _calc_totals(meal_data["items"])
    meal_data["status"] = "logged"

    if note is not None:
        meal_data["note"] = note

    save_day(day)
    return day


def skip_meal(day_date: date, meal: str) -> dict[str, Any]:
    """Mark a meal as skipped, clear items and totals."""
    if meal not in MEAL_NAMES:
        raise ValueError(f"Invalid meal '{meal}'. Must be one of: {', '.join(MEAL_NAMES)}")

    day = get_or_create_day(day_date)
    meal_data = day["meals"][meal]
    meal_data["status"] = "skipped"
    meal_data["items"] = []
    meal_data["totals"] = {k: 0 for k in TOTAL_KEYS}
    meal_data["note"] = ""

    save_day(day)
    return day


def validate_all_files() -> list[dict[str, str]]:
    """Validate all JSON files in the data directory. Returns list of issues."""
    issues = []
    if not MEAL_DATA_DIR.exists():
        return issues

    for path in sorted(MEAL_DATA_DIR.glob("*.json")):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            jsonschema.validate(instance=data, schema=DAY_FILE_SCHEMA)
        except json.JSONDecodeError as e:
            issues.append({"file": path.name, "error": f"Invalid JSON: {e}"})
        except jsonschema.ValidationError as e:
            issues.append({"file": path.name, "error": f"Schema validation: {e.message}"})
        except Exception as e:
            issues.append({"file": path.name, "error": str(e)})

    return issues