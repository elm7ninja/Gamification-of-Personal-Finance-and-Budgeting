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


def deposit(user_id, goal_id, amount_cents, request_id=None):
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

        if request_id:
            previous = db.execute(
                """SELECT goal_id, amount_cents
                FROM savings_deposit_requests
                WHERE user_id = ? AND request_id = ?""",
                (user_id, request_id)
            ).fetchone()

            if previous is not None:
                db.rollback()

                if (previous["goal_id"] != goal_id or
                    previous["amount_cents"] != amount_cents):
                    raise ValueError("Request ID already used")

                return serialize_goal(goal)

            db.execute(
                """INSERT INTO savings_deposit_requests
                (user_id, request_id, goal_id, amount_cents)
                VALUES (?, ?, ?, ?)""",
                (user_id, request_id, goal_id, amount_cents)
            )

        balance = db.execute(
            """
            SELECT COALESCE(SUM(
                CASE WHEN kind = 'income'
                THEN amount_cents
                ELSE -amount_cents END
            ), 0)
            FROM transactions
            WHERE user_id = ?
            """,
            (user_id,)
        ).fetchone()[0]

        if amount_cents > balance:
            db.rollback()
            raise ValueError("Insufficient available funds")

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
