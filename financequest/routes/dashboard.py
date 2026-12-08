from flask import Blueprint, jsonify, session
from datetime import date
from services.database import get_db
from models.savings import get_goals
from models.budgets import get_budgets, get_budget_alerts
from models.mascot import get_mascot

bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")


@bp.route("/", methods=["GET"])
def dashboard_0():
    user_id = session.get("user_id")

    if user_id is None:
        return jsonify(error="Authentication required"), 401

    db = get_db()
    month = date.today().strftime("%Y-%m")

    totals = db.execute(
        """
        SELECT
            COALESCE(SUM(CASE
                WHEN kind = 'income' THEN amount_cents
                ELSE 0 END), 0) AS income,
            COALESCE(SUM(CASE
                WHEN kind = 'expense' THEN amount_cents
                ELSE 0 END), 0) AS expenses,
            COALESCE(SUM(CASE
                WHEN kind = 'saving' THEN amount_cents
                ELSE 0 END), 0) AS deposits
        FROM transactions
        WHERE user_id = ?
        """,
        (user_id,)
    ).fetchone()

    monthly = db.execute(
        """
        SELECT
            COALESCE(SUM(CASE
                WHEN kind = 'income' THEN amount_cents
                ELSE 0 END), 0) AS income,
            COALESCE(SUM(CASE
                WHEN kind = 'expense' THEN amount_cents
                ELSE 0 END), 0) AS expenses
        FROM transactions
        WHERE user_id = ?
        AND substr(occurred_on, 1, 7) = ?
        """,
        (user_id, month)
    ).fetchone()

    recent = db.execute(
        """
        SELECT * FROM transactions
        WHERE user_id = ?
        ORDER BY occurred_on DESC, id DESC
        LIMIT 10
        """,
        (user_id,)
    ).fetchall()

    goals = get_goals(user_id)
    budgets = get_budgets(user_id, month)

    history = db.execute(
        """
        SELECT substr(occurred_on, 1, 7) AS month,
            SUM(CASE WHEN kind = 'income'
                THEN amount_cents ELSE 0 END) AS income_cents,
            SUM(CASE WHEN kind = 'expense'
                THEN amount_cents ELSE 0 END) AS expense_cents
        FROM transactions
        WHERE user_id = ?
        GROUP BY substr(occurred_on, 1, 7)
        ORDER BY month DESC
        LIMIT 6
        """,
        (user_id,)
    ).fetchall()

    return jsonify(
        balance_cents=(
            totals["income"]
            - totals["expenses"]
            - totals["deposits"]
        ),
        monthly_income_cents=monthly["income"],
        monthly_expenses_cents=monthly["expenses"],
        total_savings_cents=sum(
            g["saved_cents"] for g in goals
        ),
        budget_limit_cents=sum(
            b["limit_cents"] for b in budgets
        ),
        budget_spent_cents=sum(
            b["spent_cents"] for b in budgets
        ),
        savings_goals=goals,
        budgets=budgets,
        budget_alerts=get_budget_alerts(user_id, month),
        recent_transactions=[dict(row) for row in recent],
        monthly_history=[dict(row) for row in reversed(history)],
        mascot=get_mascot(user_id)
    ), 200
