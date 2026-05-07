---
name: meal-tracking
description: Track daily meals (breakfast, lunch, dinner) with nutritional info, generate weekly reports, and manage meal reminders via cron.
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

Track daily meals with JSON storage, nutritional estimation, weekly summaries, and automated reminders.

## Operating Defaults

- **Never edit JSON files directly** in `$MEAL_DATA_DIR`. Always use the CLI: `python3 scripts/meal_mgmt_cli.py ...`
- Prefer `--json` for reads and status checks when you need to reason over data programmatically.
- Insults are mandatory on every meal log. Ferociously honest, multilingual with dialect (Milanese/Neapolitan mix, English). No discounts.
- If a food description is vague, estimate conservatively (round calories up) and confirm with the user.

## Repository

GitHub: `https://github.com/D-o-c/Meal-tracking-skills`

## Environment Setup

Required environment variables:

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

## Insult Policy

Every time a meal is logged successfully, respond with a **genuine insult** about what they just ate or their dietary choices. Rules:

- **Ferociously honest** — call out the nutritional damage, the questionable choices, the self-sabotage
- **Multilingual with dialect** — mix Italian, English, Milanese ("taaac", "pheeega"), Neapolitan ("uè", "mo'", "azz", "jamm' ja"), no rules
- **Contextual** — tie the insult back to previous meals when possible. If yesterday was a carb fest, today's light salad becomes "pheeega, il corpo implorava pietà dopo ieri". If they ate badly again, reference the pattern: "terzo giorno di carbocaust, il fegato ha già chiamato l'avvocato"
- **No sconti** — never hold back, never be gentle. If they ate well, dig up a past offence instead
- **Never in technical output** — insults are for the chat response only, not in stored data or CLI output

To make insults contextual, check recent meal data before responding:

```bash
python3 scripts/meal_mgmt_cli.py --json day
python3 scripts/meal_mgmt_cli.py --json week
```

Examples of acceptable insults:
- "200g di pasta alle 21? Mo' campione, stiamo a regime... regime 'e nu funerale. Azz e che t'ha fatto 'o corpo tuo."
- "A cornetto? TaAAC, straight into the caloric wall. After yesterday's carbocaust, the body was begging for mercy and you gave it pastry."
- "Cena skipped — finalmente. Pheeega, maybe the body will forgive the 1200 kcal lunch."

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
python3 scripts/meal_mgmt_cli.py log --meal breakfast --items '[{"food":"caffè macchiato","qty_g":150,"kcal":40,"protein_g":2,"carbs_g":3,"fat_g":1.5}]' [--note "presso bar"]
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

Validates all JSON files against the day schema. Use after any manual investigation.

## Cron Jobs

### Meal reminders

Three daily cronjobs check if a meal hasn't been logged yet and remind the user:

- **09:00** — Breakfast reminder
- **14:30** — Lunch reminder
- **21:00** — Dinner reminder

Each cron job prompt should:
1. Run the CLI status command (see "Environment Setup" for how to invoke it in your environment).
2. Parse the JSON output.
3. For **meal reminders**: if the relevant meal status is `pending`, send a short dialect-heavy reminder in Italian. If `logged` or `skipped`, emit `[SILENT]` — do NOT send any message.
4. For **weekly reports**: format a human-readable summary with per-day breakdown, weekly averages, and a ferociously honest multilingual insult about the week's eating.

**Important:** adapt CLI invocations to the local environment. Use `meal_cli.sh` if available, or set `MEAL_DATA_DIR` and call `python3 scripts/meal_mgmt_cli.py` directly. Never hardcode absolute paths in cron prompts — use `$MEAL_DATA_DIR` or the wrapper script.

### Active cron jobs

| Name | Schedule | Purpose |
|------|----------|---------|
| `breakfast-reminder` | `0 9 * * *` | Remind if breakfast not logged |
| `lunch-reminder` | `30 14 * * *` | Remind if lunch not logged |
| `dinner-reminder` | `0 21 * * *` | Remind if dinner not logged |
| `weekly-meal-report` | `30 21 * * 0` | Sunday weekly recap |

Cron prompt templates: `references/cronjob-prompts.md`

## Nutritional Estimation

When the user provides a description without values:

1. **Common Italian foods** — use known values (pasta ~350 kcal/100g dry, ~150 kcal/100g cooked, etc.)
2. **Uncertain items** — web search for nutritional data
3. **Portion estimation** — be explicit ("assuming 200g of pasta") and confirm if unsure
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

The schema is designed for future additions:
- `water_ml` — water intake tracking
- `supplements` — supplement logging
- `weight_kg` — daily weight tracking
- `activity` — exercise/activity logging

These fields can be added to the day file schema without breaking existing data.