#!/usr/bin/env python3
"""Meal management CLI — track daily meals with JSON storage.

Usage:
    python3 scripts/meal_mgmt_cli.py <command> [options]

Commands: init, log, skip, status, day, week, validate

All commands support --json for machine-readable output.
Errors go to stderr, results to stdout.
Exit codes: 0 success, 1 error, 2 validation failure.
"""

import argparse
import json
import sys
from datetime import date, datetime
from pathlib import Path

# Ensure the package is importable when running from the scripts directory
sys.path.insert(0, str(Path(__file__).resolve().parent))

from meal_mgmt.config import MEAL_DATA_DIR, TIMEZONE, MEAL_NAMES
from meal_mgmt.init import init_data_dir
from meal_mgmt.store import (
    load_day,
    log_meal,
    skip_meal,
    validate_all_files,
    get_or_create_day,
)
from meal_mgmt.report import generate_weekly_report, format_day_status


# ── Helpers ────────────────────────────────────────────────────────────────

def _today() -> date:
    """Return today's date in the configured timezone."""
    return datetime.now(TIMEZONE).date()


def _parse_date(date_str: str | None) -> date:
    """Parse a date string or default to today."""
    if date_str is None:
        return _today()
    return date.fromisoformat(date_str)


def _output(data, use_json: bool, formatter=None):
    """Print result. If use_json, dump JSON; otherwise use formatter or str."""
    if use_json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
    elif formatter:
        print(formatter(data))
    else:
        print(data if isinstance(data, str) else json.dumps(data, indent=2, ensure_ascii=False))


def _err(msg: str):
    """Print error to stderr."""
    print(f"Error: {msg}", file=sys.stderr)


def _format_status(data: dict) -> str:
    """Human-readable status output."""
    lines = [f"📅 Meals for {data['date']}"]
    for meal_name in MEAL_NAMES:
        m = data["meals"][meal_name]
        status = m["status"]
        line = f"  {meal_name.capitalize():10s} {status}"
        if status == "logged" and "totals" in m:
            t = m["totals"]
            line += f"  ({t['kcal']} kcal, P:{t['protein_g']}g, C:{t['carbs_g']}g, F:{t['fat_g']}g)"
        print(line)  # noqa: intentional – writing to stdout for human output
    # This return is unused; we print directly for human mode
    return ""


def _format_day(data: dict) -> str:
    """Human-readable full day detail."""
    lines = [f"📅 Full day detail for {data['date']}", ""]
    for meal_name in MEAL_NAMES:
        m = data["meals"][meal_name]
        lines.append(f"  {meal_name.capitalize()} — {m['status']}")
        if m["status"] == "logged" and m["items"]:
            for item in m["items"]:
                lines.append(
                    f"    • {item['food']} ({item['qty_g']}g) "
                    f"{item['kcal']} kcal | P:{item['protein_g']}g C:{item['carbs_g']}g F:{item['fat_g']}g"
                )
            t = m["totals"]
            lines.append(
                f"    Totals: {t['kcal']} kcal | P:{t['protein_g']}g C:{t['carbs_g']}g F:{t['fat_g']}g"
            )
        if m.get("note"):
            lines.append(f"    Note: {m['note']}")
        lines.append("")
    return "\n".join(lines)


def _format_week(report: dict) -> str:
    """Human-readable weekly summary."""
    lines = [
        f"📊 Weekly summary: {report['week_start']} → {report['week_end']}",
        "",
    ]
    for iso, day_info in report["days"].items():
        marker = "✅" if day_info["has_data"] else "⬜"
        day_line = f"  {marker} {day_info['day_name']:9s} {iso}"
        if day_info["has_data"] and day_info["totals"]:
            t = day_info["totals"]
            day_line += f"  {t['kcal']} kcal | P:{t['protein_g']}g C:{t['carbs_g']}g F:{t['fat_g']}g"
        meals_str = " | ".join(
            f"{k[:1].upper()}:{v[:1].upper()}" for k, v in day_info["meal_statuses"].items()
        )
        day_line += f"  [{meals_str}]"
        lines.append(day_line)

    lines.append("")
    avg = report["averages"]
    lines.append(f"  Daily averages: {avg['kcal']} kcal | P:{avg['protein_g']}g C:{avg['carbs_g']}g F:{avg['fat_g']}g")
    s = report["summary"]
    lines.append(f"  Data: {s['days_with_data']} days with data, {s['days_no_data']} days no data")
    return "\n".join(lines)


# ── Command handlers ───────────────────────────────────────────────────────

def cmd_init(args):
    """Initialize the data directory."""
    result = init_data_dir(force=args.force)
    _output(result, args.json)
    return 0


def cmd_log(args):
    """Log a meal."""
    try:
        items = json.loads(args.items)
    except json.JSONDecodeError as e:
        _err(f"Invalid JSON for --items: {e}")
        return 1

    if not isinstance(items, list):
        _err("--items must be a JSON array of food items")
        return 1

    try:
        day_date = _parse_date(args.date)
        result = log_meal(day_date, args.meal, items, note=args.note)
    except ValueError as e:
        _err(str(e))
        return 1
    except Exception as e:
        _err(str(e))
        return 1

    if args.json:
        _output(result, True)
    else:
        meal_data = result["meals"][args.meal]
        t = meal_data["totals"]
        print(f"✅ Logged {args.meal} for {day_date.isoformat()}: "
              f"{len(meal_data['items'])} items, {t['kcal']} kcal")

    return 0


def cmd_skip(args):
    """Skip a meal."""
    try:
        day_date = _parse_date(args.date)
        result = skip_meal(day_date, args.meal)
    except ValueError as e:
        _err(str(e))
        return 1
    except Exception as e:
        _err(str(e))
        return 1

    if args.json:
        _output(result, True)
    else:
        print(f"⏭  Skipped {args.meal} for {day_date.isoformat()}")

    return 0


def cmd_status(args):
    """Show today's meals at a glance."""
    day_date = _parse_date(args.date)
    day_data = load_day(day_date)

    if day_data is None:
        if args.json:
            _output({"date": day_date.isoformat(), "meals": {name: {"status": "no_data"} for name in MEAL_NAMES}}, True)
        else:
            print(f"No meal data for {day_date.isoformat()}")
        return 0

    status_data = format_day_status(day_data)

    if args.json:
        _output(status_data, True)
    else:
        _format_status(status_data)

    return 0


def cmd_day(args):
    """Show full day detail."""
    day_date = _parse_date(args.date)
    day_data = load_day(day_date)

    if day_data is None:
        if args.json:
            _output({"date": day_date.isoformat(), "error": "no data"}, True)
        else:
            print(f"No meal data for {day_date.isoformat()}")
        return 0

    if args.json:
        _output(day_data, True)
    else:
        print(_format_day(day_data))

    return 0


def cmd_week(args):
    """Show weekly summary."""
    day_date = _parse_date(args.date)
    try:
        report = generate_weekly_report(day_date)
    except Exception as e:
        _err(str(e))
        return 1

    if args.json:
        _output(report, True)
    else:
        print(_format_week(report))

    return 0


def cmd_validate(args):
    """Validate all day files."""
    issues = validate_all_files()

    if issues:
        for issue in issues:
            _err(f"  {issue['file']}: {issue['error']}")

        if args.json:
            _output({"valid": False, "issues": issues, "count": len(issues)}, True)
        else:
            print(f"❌ {len(issues)} file(s) have validation issues")

        return 2

    if args.json:
        _output({"valid": True, "issues": [], "count": 0}, True)
    else:
        print("✅ All files are valid")

    return 0


# ── Argument parsing ───────────────────────────────────────────────────────

def build_parser():
    parser = argparse.ArgumentParser(
        prog="meal_mgmt_cli",
        description="Track daily meals with JSON storage",
    )
    parser.add_argument("--json", action="store_true", help="Output as JSON")

    sub = parser.add_subparsers(dest="command", required=True)

    # init
    p_init = sub.add_parser("init", help="Initialize data directory")
    p_init.add_argument("--force", action="store_true", help="Recreate even if exists")

    # log
    p_log = sub.add_parser("log", help="Log a meal")
    p_log.add_argument("--meal", required=True, choices=list(MEAL_NAMES), help="Meal name")
    p_log.add_argument("--date", default=None, help="Date (YYYY-MM-DD), default today")
    p_log.add_argument("--items", required=True, help="JSON array of food items")
    p_log.add_argument("--note", default=None, help="Free-text note")

    # skip
    p_skip = sub.add_parser("skip", help="Skip a meal")
    p_skip.add_argument("--meal", required=True, choices=list(MEAL_NAMES), help="Meal name")
    p_skip.add_argument("--date", default=None, help="Date (YYYY-MM-DD), default today")

    # status
    p_status = sub.add_parser("status", help="Today's meals at a glance")
    p_status.add_argument("--date", default=None, help="Date (YYYY-MM-DD), default today")

    # day
    p_day = sub.add_parser("day", help="Full day detail")
    p_day.add_argument("--date", default=None, help="Date (YYYY-MM-DD), default today")

    # week
    p_week = sub.add_parser("week", help="Weekly summary")
    p_week.add_argument("--date", default=None, help="Date in the week (YYYY-MM-DD), default today")

    # validate
    sub.add_parser("validate", help="Validate all day files against schema")

    return parser


# ── Main ───────────────────────────────────────────────────────────────────

COMMANDS = {
    "init": cmd_init,
    "log": cmd_log,
    "skip": cmd_skip,
    "status": cmd_status,
    "day": cmd_day,
    "week": cmd_week,
    "validate": cmd_validate,
}


def main():
    parser = build_parser()
    args = parser.parse_args()

    handler = COMMANDS.get(args.command)
    if handler is None:
        parser.print_help()
        sys.exit(1)

    try:
        rc = handler(args)
    except KeyboardInterrupt:
        sys.exit(1)
    except Exception as e:
        _err(f"Unexpected error: {e}")
        sys.exit(1)

    sys.exit(rc if isinstance(rc, int) else 0)


if __name__ == "__main__":
    main()