from flask import Blueprint, jsonify, request, session
from datetime import date
from models.budgets import (
    get_budgets,
    set_budget,
    get_budget_alerts
)

bp = Blueprint("budgets", __name__, url_prefix="/api/budgets")


def valid_month(month):
    if not isinstance(month, str):
        return False

    try:
        return date.fromisoformat(
            month + "-01"
        ).strftime("%Y-%m") == month
    except ValueError:
        return False


def current_month():
    return date.today().strftime("%Y-%m")


@bp.route("/", methods=["GET"])
def budgets_0():
    user_id = session.get("user_id")

    if user_id is None:
        return jsonify(error="Authentication required"), 401

    month = request.args.get("month", current_month())

    if not valid_month(month):
        return jsonify(error="Invalid month"), 400

    return jsonify(get_budgets(user_id, month)), 200


@bp.route("/", methods=["POST"])
def budgets_1():
    user_id = session.get("user_id")

    if user_id is None:
        return jsonify(error="Authentication required"), 401

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(error="Invalid input"), 400

    category = data.get("category")
    amount = data.get("limit_cents")
    month = data.get("month", current_month())

    if not isinstance(category, str) or not category.strip():
        return jsonify(error="Category is required"), 400

    if type(amount) is not int or not 0 < amount <= 10**12:
        return jsonify(error="Budget must be positive integer cents"), 400

    if not valid_month(month):
        return jsonify(error="Invalid month"), 400

    result = set_budget(
        user_id, category.strip(), month, amount
    )

    return jsonify(result), 201


@bp.route("/alerts", methods=["GET"])
def budgets_2():
    user_id = session.get("user_id")

    if user_id is None:
        return jsonify(error="Authentication required"), 401

    month = request.args.get("month", current_month())

    if not valid_month(month):
        return jsonify(error="Invalid month"), 400

    return jsonify(get_budget_alerts(user_id, month)), 200
