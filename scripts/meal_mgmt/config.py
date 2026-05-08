"""Configuration for meal tracking skill."""

import os
from pathlib import Path
from zoneinfo import ZoneInfo

# Data directory for daily JSON files
MEAL_DATA_DIR = Path(os.environ.get("MEAL_DATA_DIR", os.path.expanduser("~/.meal_mgmt/data")))

# Skill directory (for schemas, templates, etc.)
MEAL_SKILL_DIR = Path(os.environ.get("MEAL_SKILL_DIR", os.path.expanduser("~/.meal_mgmt")))

# Timezone for date defaults
_timezone_name = os.environ.get("MEAL_TIMEZONE", "Europe/Rome")
TIMEZONE = ZoneInfo(_timezone_name)

# Valid meal names and statuses
MEAL_NAMES = ("breakfast", "lunch", "dinner", "snack")
VALID_STATUSES = ("logged", "skipped", "pending")

# Nutrient keys used in totals
TOTAL_KEYS = ("kcal", "protein_g", "carbs_g", "fat_g")