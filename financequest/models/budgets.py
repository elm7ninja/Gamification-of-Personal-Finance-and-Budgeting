"""SQLite budget management and spending calculations."""
from services.database import get_db


def get_budgets(user_id, month):
    rows = get_db().execute(
        """
        SELECT b.id, b.category, b.month, b.limit_cents,
            COALESCE((
                SELECT SUM(t.amount_cents)
                FROM transactions t
                WHERE t.user_id = b.user_id
                AND t.category = b.category
                AND t.kind = 'expense'
                AND substr(t.occurred_on, 1, 7) = b.month
            ), 0) AS spent_cents
        FROM budgets b
        WHERE b.user_id = ? AND b.month = ?
        ORDER BY b.category
        """,
        (user_id, month)
    ).fetchall()

    results = []

    for row in rows:
        item = dict(row)
        limit = item["limit_cents"]
        spent = item["spent_cents"]

        item["remaining_cents"] = limit - spent
        item["percent_used"] = (
            round(spent / limit * 100, 2)
            if limit > 0 else 0
        )

        results.append(item)

    return results


def set_budget(user_id, category, month, limit_cents):
    db = get_db()

    db.execute(
        """
        INSERT INTO budgets
            (user_id, category, month, limit_cents)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(user_id, category, month)
        DO UPDATE SET limit_cents = excluded.limit_cents
        """,
        (user_id, category, month, limit_cents)
    )

    db.commit()

    return next(
        item for item in get_budgets(user_id, month)
        if item["category"] == category
    )


def get_budget_alerts(user_id, month):
    alerts = []

    for item in get_budgets(user_id, month):
        percent = item["percent_used"]

        if percent >= 100:
            alerts.append({
                "category": item["category"],
                "level": "100%",
                "message": "You have reached or exceeded your budget limit."
            })

        elif percent >= 80:
            alerts.append({
                "category": item["category"],
                "level": "80%",
                "message": "You have used at least 80% of your budget."
            })

    return alerts
