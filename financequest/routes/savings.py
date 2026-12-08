from flask import Blueprint, jsonify, request, session
from models.savings import get_goals, create_goal, deposit

bp = Blueprint("savings", __name__, url_prefix="/api/savings")


@bp.route("/", methods=["GET"])
def savings_0():
    user_id = session.get("user_id")

    if user_id is None:
        return jsonify(error="Authentication required"), 401

    return jsonify(get_goals(user_id)), 200


@bp.route("/", methods=["POST"])
def savings_1():
    user_id = session.get("user_id")

    if user_id is None:
        return jsonify(error="Authentication required"), 401

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(error="Invalid input"), 400

    name = data.get("name")
    target = data.get("target_cents")

    if not isinstance(name, str) or not name.strip():
        return jsonify(error="Goal name is required"), 400

    if type(target) is not int or not 0 < target <= 10**12:
        return jsonify(error="Target must be positive integer cents"), 400

    result = create_goal(user_id, name.strip(), target)

    return jsonify(result), 201


@bp.route("/<int:item_id>/deposit", methods=["POST"])
def savings_2(item_id):
    user_id = session.get("user_id")

    if user_id is None:
        return jsonify(error="Authentication required"), 401

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(error="Invalid input"), 400

    amount = data.get("amount_cents")

    if type(amount) is not int or not 0 < amount <= 10**12:
        return jsonify(error="Deposit must be positive integer cents"), 400

    try:
        request_id = data.get("request_id")

        if request_id is not None:
            if not isinstance(request_id, str) or not 1 <= len(request_id) <= 100:
                return jsonify(error="Invalid request ID"), 400

        result = deposit(user_id, item_id, amount, request_id)
    except ValueError as error:
        return jsonify(error=str(error)), 400

    if result is None:
        return jsonify(error="Savings goal not found"), 404

    return jsonify(result), 200
