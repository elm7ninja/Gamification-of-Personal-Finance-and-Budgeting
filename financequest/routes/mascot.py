from flask import Blueprint, jsonify, request, session
from models.mascot import get_mascot, rename_mascot, checkin
from models.savings import get_goals
from services.gamification import achievements

bp = Blueprint("mascot", __name__, url_prefix="/api/mascot")


@bp.route("/", methods=["GET"])
def mascot_0():
    user_id = session.get("user_id")

    if user_id is None:
        return jsonify(error="Authentication required"), 401

    return jsonify(get_mascot(user_id)), 200


@bp.route("/", methods=["PATCH"])
def update_mascot():
    user_id = session.get("user_id")

    if user_id is None:
        return jsonify(error="Authentication required"), 401

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(error="Invalid input"), 400

    name = data.get("name")

    if not isinstance(name, str) or not name.strip():
        return jsonify(error="Mascot name is required"), 400

    name = name.strip()

    if len(name) > 20:
        return jsonify(error="Maximum name length is 20"), 400

    return jsonify(rename_mascot(user_id, name)), 200


@bp.route("/checkin", methods=["POST"])
def mascot_1():
    user_id = session.get("user_id")

    if user_id is None:
        return jsonify(error="Authentication required"), 401

    awarded, mascot = checkin(user_id)

    if not awarded:
        return jsonify(error="Already checked in today"), 409

    return jsonify(
        message="You earned 10 XP",
        mascot=mascot
    ), 200


@bp.route("/achievements", methods=["GET"])
def mascot_2():
    user_id = session.get("user_id")

    if user_id is None:
        return jsonify(error="Authentication required"), 401

    mascot = get_mascot(user_id)

    return jsonify(
        achievements(get_goals(user_id), mascot["xp"])
    ), 200
