"""Data directory initialization."""

from .config import MEAL_DATA_DIR, MEAL_SKILL_DIR


def init_data_dir(force: bool = False) -> dict[str, str]:
    """Create the data directory structure.

    Args:
        force: If True, recreates even if directory exists (doesn't delete data files).

    Returns:
        Dict with status information.
    """
    if MEAL_DATA_DIR.exists() and not force:
        return {
            "status": "exists",
            "path": str(MEAL_DATA_DIR),
            "message": f"Data directory already exists at {MEAL_DATA_DIR}",
        }

    MEAL_DATA_DIR.mkdir(parents=True, exist_ok=True)
    MEAL_SKILL_DIR.mkdir(parents=True, exist_ok=True)

    return {
        "status": "created",
        "path": str(MEAL_DATA_DIR),
        "message": f"Data directory created at {MEAL_DATA_DIR}",
    }