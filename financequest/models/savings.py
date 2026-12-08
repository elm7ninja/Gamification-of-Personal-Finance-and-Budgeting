"""SQLite savings goal management."""
from services.database import get_db
from datetime import date


def serialize_goal(row):
    goal = dict(row)
    goal["percent_saved"] = min(
        100,
        round(goal["saved_cents"] / goal["target_cents"] * 100, 2)
    )
    goal["remaining_cents"] = max(
        0, goal["target_cents"] - goal["saved_cents"]
    )
    return goal


def get_goals(user_id):
    rows = get_db().execute(
        """SELECT * FROM savings_goals
        WHERE user_id = ? ORDER BY id""",
        (user_id,)
    ).fetchall()

    return [serialize_goal(row) for row in rows]


def create_goal(user_id, name, target_cents):
    db = get_db()

    cursor = db.execute(
        """INSERT INTO savings_goals
        (user_id, name, target_cents, saved_cents)
        VALUES (?, ?, ?, 0)""",
        (user_id, name, target_cents)
    )

    db.commit()

    row = db.execute(
        """SELECT * FROM savings_goals
        WHERE id = ? AND user_id = ?""",
        (cursor.lastrowid, user_id)
    ).fetchone()

    return serialize_goal(row)


def deposit(user_id, goal_id, amount_cents):
    db = get_db()

    try:
        db.execute("BEGIN IMMEDIATE")

        goal = db.execute(
            """SELECT * FROM savings_goals
            WHERE id = ? AND user_id = ?""",
            (goal_id, user_id)
        ).fetchone()

        if goal is None:
            db.rollback()
            return None

        db.execute(
            """UPDATE savings_goals
            SET saved_cents = saved_cents + ?
            WHERE id = ? AND user_id = ?""",
            (amount_cents, goal_id, user_id)
        )

        db.execute(
            """INSERT INTO transactions
            (user_id, category, description,
             amount_cents, kind, occurred_on)
            VALUES (?, ?, ?, ?, ?, ?)""",
            (
                user_id,
                "Savings",
                goal["name"] + " deposit",
                amount_cents,
                "saving",
                date.today().isoformat()
            )
        )

        updated = db.execute(
            """SELECT * FROM savings_goals
            WHERE id = ? AND user_id = ?""",
            (goal_id, user_id)
        ).fetchone()

        db.commit()

        return serialize_goal(updated)

    except Exception:
        db.rollback()
        raise
