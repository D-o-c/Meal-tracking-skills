#!/usr/bin/env bash
# Wrapper for meal_mgmt_cli.py — sets up environment and calls the CLI
#
# This script auto-detects:
#   MEAL_DATA_DIR from env, or falls back to ~/.meal_mgmt/data
#   MEAL_TIMEZONE from env, or falls back to Europe/Rome
#   Python: tries the venv inside the skill directory first, then system python3
#
# Usage:
#   ./meal_cli.sh <command> [options]
#   ./meal_cli.sh --json status
#   ./meal_cli.sh log --meal breakfast --items '[...]'

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

# Data directory: env var > default
export MEAL_DATA_DIR="${MEAL_DATA_DIR:-$HOME/.meal_mgmt/data}"
export MEAL_TIMEZONE="${MEAL_TIMEZONE:-Europe/Rome}"

# Find python3 with jsonschema
# 1. Try venv inside the skill directory
SKILL_VENV="$SCRIPT_DIR/../.venv/bin/python3"
# 2. Try a project-level venv
PROJ_VENV="$SCRIPT_DIR/../../.venv/bin/python3"

if [ -x "$SKILL_VENV" ]; then
    PYTHON="$SKILL_VENV"
elif [ -x "$PROJ_VENV" ]; then
    PYTHON="$PROJ_VENV"
else
    # Fall back to system python3 — jsonschema must be installed
    PYTHON="$(command -v python3)"
fi

exec "$PYTHON" "$SCRIPT_DIR/meal_mgmt_cli.py" "$@"