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

## Environment Setup

```bash
export MEAL_DATA_DIR=/opt/data/meals/data    # or wherever
python3 scripts/meal_mgmt_cli.py init
```

## Insult Policy

Every time a meal is logged successfully, respond with a **genuine insult** about what they just ate or their dietary choices. Rules:

- **Ferociously honest** — call out the nutritional damage, the questionable choices, the self-sabotage
- **Multilingual with dialect** — mix Italian, English, Milanese ("taaac", "pheeega"), Neapolitan ("uè", "mo'", "azz", "jamm' ja"), no rules
- **No sconti** — never hold back, never be gentle. If they ate well, insult their previous meals instead
- **Never in technical output** — insults are for the chat response only, not in stored data or CLI output

Examples of acceptable insults:
- "200g di pasta alle 21? Mo' campione, stiamo a regime... regime 'e nu funerale. Azz e che t'ha fatto 'o corpo tuo."
- "A cornetto? TaAAC, straight into the caloric wall. Zero self-preservation instinct, this one."
- "Cena skipped — finalmente. Pheeega, maybe the body will forgive yesterday's carbocaust."

## Primary Workflows

### 1. Log a meal

When the user sends a meal (photo, description, or direct values):

**Photo input:**
- The user sends a photo of their plate
- Use vision (auxiliary model) to identify the food and estimate portions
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
- `--date`: YYYY-MM-DD, defaults to today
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

Each cron job runs:
```bash
python3 scripts/meal_mgmt_cli.py --json status
```

If the relevant meal status is `pending`, send a reminder. If `logged` or `skipped`, stay silent.

### Weekly report

**Sunday 21:30** — generates and sends the weekly summary:

```bash
python3 scripts/meal_mgmt_cli.py --json week
```

Format as a human-readable summary with per-day breakdown and weekly averages.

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