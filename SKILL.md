---
name: meal-tracking
description: Track daily meals with nutritional info and generate weekly reports. General food tracking tool.
requires:
  env:
    - MEAL_DATA_DIR
  bins:
    - python3
optional_env:
  - MEAL_SKILL_DIR
  - MEAL_TIMEZONE
---

# Meal Tracking Skill

General food tracking tool. Track daily meals with JSON storage, nutritional estimation, and weekly summaries.

## Operating Defaults

- **Never edit JSON files directly** in `$MEAL_DATA_DIR`. Always use the CLI: `python3 scripts/meal_mgmt_cli.py ...`
- Prefer `--json` for reads and status checks when you need to reason over data programmatically.
- If a food description is vague, estimate conservatively and confirm with the user.

## Repository

GitHub: `https://github.com/D-o-c/Meal-tracking-skills`

## Environment Setup

| Variable | Purpose | Default |
|----------|---------|---------|
| `MEAL_DATA_DIR` | Directory for daily JSON files | `~/.meal_mgmt/data` |
| `MEAL_TIMEZONE` | Timezone for date defaults | `Europe/Rome` |
| `MEAL_SKILL_DIR` | Skill root directory | auto-detected from CLI script location |

Python dependency: `jsonschema` (see `scripts/requirements.txt`).

**First-time setup:**

```bash
# Set environment variables (or rely on defaults)
export MEAL_DATA_DIR=~/.meal_mgmt/data

# Install dependency
pip install -r scripts/requirements.txt

# Initialize data directory
python3 scripts/meal_mgmt_cli.py init
```

**Using the wrapper script** (auto-detects venv and sets env vars):

```bash
./scripts/meal_cli.sh init
./scripts/meal_cli.sh --json status
```

The wrapper script (`scripts/meal_cli.sh`) auto-detects:
- `MEAL_DATA_DIR` from env, or falls back to `~/.meal_mgmt/data`
- `MEAL_TIMEZONE` from env, or falls back to `Europe/Rome`
- Python: tries `.venv` inside the skill directory first, then a project-level `.venv`, then system `python3`

## Primary Workflows

### 1. Log a meal

When the user sends a meal (photo, description, or direct values):

**Photo input:**
- The user sends a photo of their plate
- Analyze the image with vision to identify the food and estimate portions
- Confirm or adjust with the user, then log

**Description input:**
- Parse the description into food items
- Estimate nutritional values (kcal, protein, carbs, fat) per item using knowledge or web search
- If vague, confirm portion size before logging
- Log with CLI

**Direct values input:**
- The user provides exact kcal/protein/carbs/fat
- Log directly, no estimation needed

```bash
python3 scripts/meal_mgmt_cli.py log --meal breakfast --items '[{"food":"coffee with milk","qty_g":150,"kcal":40,"protein_g":2,"carbs_g":3,"fat_g":1.5}]' [--note "at the café"]
```

- `--meal`: breakfast|lunch|dinner
- `--date`: YYYY-MM-DD, defaults to today (in configured timezone)
- `--items`: JSON array of food items
- `--note`: optional free text

Items are **appended** to existing meals. If the user logs breakfast twice, items accumulate and totals recalculate.

### 2. Skip a meal

```bash
python3 scripts/meal_mgmt_cli.py skip --meal lunch [--date 2026-05-08]
```

Sets status to `skipped`, clears items and totals. Zero pressure.

### 3. Check today's status

```bash
python3 scripts/meal_mgmt_cli.py status [--date 2026-05-08]
python3 scripts/meal_mgmt_cli.py --json status
```

### 4. Full day detail

```bash
python3 scripts/meal_mgmt_cli.py day [--date 2026-05-08]
```

### 5. Weekly summary

```bash
python3 scripts/meal_mgmt_cli.py week [--date 2026-05-08]
```

The date can be any day in the target week. Returns per-day totals, meal statuses, and weekly averages.

### 6. Validate data integrity

```bash
python3 scripts/meal_mgmt_cli.py validate
```

Validates all JSON files against the day schema.

## Reminder Integration

This skill does not manage reminders — that's the agent's responsibility. The CLI provides data; the agent decides when and how to nudge.

Typical pattern:

| Meal | Check |
|------|-------|
| Breakfast | `status --json` → if breakfast `pending`, remind |
| Lunch | same, check lunch |
| Dinner | same, check dinner |
| Weekly report | `week --json` → format and send |

## Nutritional Estimation

When the user provides a description without values:

1. **Known foods** — use standard nutritional data
2. **Uncertain items** — web search for nutritional data
3. **Portion estimation** — be explicit and confirm if unsure
4. **Round up on doubt** — better to overestimate calories than underestimate

## Data Model

Each day is stored as `$MEAL_DATA_DIR/YYYY-MM-DD.json`:

```json
{
  "date": "2026-05-08",
  "meals": {
    "breakfast": {
      "status": "logged",
      "items": [{"food": "...", "qty_g": 0, "kcal": 0, "protein_g": 0, "carbs_g": 0, "fat_g": 0}],
      "totals": {"kcal": 0, "protein_g": 0, "carbs_g": 0, "fat_g": 0},
      "note": ""
    },
    "lunch": { "status": "pending", "items": [], "totals": {...}, "note": "" },
    "dinner": { "status": "pending", "items": [], "totals": {...}, "note": "" }
  }
}
```

Status values: `logged` | `skipped` | `pending`

## Extensibility

The schema supports future additions:
- `water_ml` — water intake tracking
- `supplements` — supplement logging
- `weight_kg` — daily weight tracking
- `activity` — exercise/activity logging