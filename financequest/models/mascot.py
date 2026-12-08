"""Persistent mascot data and daily rewards."""
from datetime import date
from services.database import get_db
from services.gamification import average_growth, growth_stage
from models.savings import get_goals


def get_mascot(user_id):
    db = get_db()

    row = db.execute(
        "SELECT * FROM mascots WHERE user_id = ?",
        (user_id,)
    ).fetchone()

    if row is None:
        db.execute(
            "INSERT INTO mascots (user_id) VALUES (?)",
            (user_id,)
        )
        db.commit()

        row = db.execute(
            "SELECT * FROM mascots WHERE user_id = ?",
            (user_id,)
        ).fetchone()

    mascot = dict(row)
    progress = average_growth(get_goals(user_id))

    mascot["growth_percent"] = progress
    mascot["stage"] = growth_stage(progress)
    mascot["can_checkin"] = (
        mascot["last_checkin"] != date.today().isoformat()
    )

    return mascot


def rename_mascot(user_id, name):
    get_mascot(user_id)

    db = get_db()
    db.execute(
        "UPDATE mascots SET name = ? WHERE user_id = ?",
        (name, user_id)
    )
    db.commit()

    return get_mascot(user_id)


def checkin(user_id):
    get_mascot(user_id)
    db = get_db()
    today = date.today().isoformat()

    cursor = db.execute(
        """
        UPDATE mascots
        SET xp = xp + 10, last_checkin = ?
        WHERE user_id = ?
        AND (last_checkin IS NULL OR last_checkin != ?)
        """,
        (today, user_id, today)
    )

    awarded = cursor.rowcount == 1
    db.commit()

    return awarded, get_mascot(user_id)
