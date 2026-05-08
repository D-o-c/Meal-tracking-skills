"""JSON schemas for day file validation."""

DAY_FILE_SCHEMA = {
    "type": "object",
    "required": ["date", "meals"],
    "additionalProperties": False,
    "properties": {
        "date": {
            "type": "string",
            "pattern": r"^\d{4}-\d{2}-\d{2}$",
        },
        "meals": {
            "type": "object",
            "required": ["breakfast", "lunch", "dinner", "snack"],
            "additionalProperties": False,
            "properties": {
                "breakfast": {"$ref": "#/$defs/meal"},
                "lunch": {"$ref": "#/$defs/meal"},
                "dinner": {"$ref": "#/$defs/meal"},
                "snack": {"$ref": "#/$defs/meal"},
            },
        },
    },
    "$defs": {
        "meal": {
            "type": "object",
            "required": ["status", "items", "totals", "note"],
            "additionalProperties": False,
            "properties": {
                "status": {
                    "type": "string",
                    "enum": ["logged", "skipped", "pending"],
                },
                "items": {
                    "type": "array",
                    "items": {"$ref": "#/$defs/food_item"},
                },
                "totals": {"$ref": "#/$defs/nutrient_totals"},
                "note": {"type": "string"},
            },
        },
        "food_item": {
            "type": "object",
            "required": ["food", "qty_g", "kcal", "protein_g", "carbs_g", "fat_g"],
            "additionalProperties": False,
            "properties": {
                "food": {"type": "string"},
                "qty_g": {"type": "number", "minimum": 0},
                "kcal": {"type": "number", "minimum": 0},
                "protein_g": {"type": "number", "minimum": 0},
                "carbs_g": {"type": "number", "minimum": 0},
                "fat_g": {"type": "number", "minimum": 0},
            },
        },
        "nutrient_totals": {
            "type": "object",
            "required": ["kcal", "protein_g", "carbs_g", "fat_g"],
            "additionalProperties": False,
            "properties": {
                "kcal": {"type": "number", "minimum": 0},
                "protein_g": {"type": "number", "minimum": 0},
                "carbs_g": {"type": "number", "minimum": 0},
                "fat_g": {"type": "number", "minimum": 0},
            },
        },
    },
}

FOOD_ITEM_SCHEMA = DAY_FILE_SCHEMA["$defs"]["food_item"]