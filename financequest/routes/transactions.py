from flask import Blueprint, jsonify, request, session
from services.database import get_db
from datetime import date

bp = Blueprint("transactions", __name__, url_prefix="/api/transactions")


def validate_transaction(data):
    category = data.get("category")
    description = data.get("description")
    amount = data.get("amount_cents")
    kind = data.get("kind")
    occurred_on = data.get("occurred_on", date.today().isoformat())

    if not isinstance(category, str) or not category.strip():
        return "Category is required"

    if not isinstance(description, str) or not description.strip():
        return "Description is required"

    if type(amount) is not int or not 0 < amount <= 10**12:
        return "Amount must be a positive integer in cents"

    if kind not in ("income", "expense"):
        return "Kind must be income or expense"

    try:
        if date.fromisoformat(occurred_on).isoformat() != occurred_on:
            return "Invalid date"
    except (ValueError, TypeError):
        return "Invalid date"

    return None


@bp.route("/", methods=["GET"])
def transactions_0():
    user_id = session.get("user_id")

    if user_id is None:
        return jsonify(error="Authentication required"), 401

    sql = "SELECT * FROM transactions WHERE user_id = ?"
    params = [user_id]

    filters = {
        "category": "category = ?",
        "kind": "kind = ?",
        "start_date": "occurred_on >= ?",
        "end_date": "occurred_on <= ?"
    }

    for key, condition in filters.items():
        value = request.args.get(key)
        if value:
            sql += " AND " + condition
            params.append(value)

    sql += " ORDER BY occurred_on DESC, id DESC"

    rows = get_db().execute(sql, params).fetchall()

    return jsonify([dict(row) for row in rows]), 200


@bp.route("/", methods=["POST"])
def transactions_1():
    user_id = session.get("user_id")

    if user_id is None:
        return jsonify(error="Authentication required"), 401

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(error="Invalid input"), 400

    error = validate_transaction(data)

    if error:
        return jsonify(error=error), 400

    db = get_db()

    cursor = db.execute(
        """INSERT INTO transactions
        (user_id, category, description, amount_cents, kind, occurred_on)
        VALUES (?, ?, ?, ?, ?, ?)""",
        (
            user_id,
            data["category"].strip(),
            data["description"].strip(),
            data["amount_cents"],
            data["kind"],
            data.get("occurred_on", date.today().isoformat())
        )
    )

    db.commit()

    row = db.execute(
        "SELECT * FROM transactions WHERE id = ? AND user_id = ?",
        (cursor.lastrowid, user_id)
    ).fetchone()

    return jsonify(dict(row)), 201


@bp.route("/<int:item_id>", methods=["PATCH"])
def transactions_2(item_id):
    user_id = session.get("user_id")

    if user_id is None:
        return jsonify(error="Authentication required"), 401

    db = get_db()

    row = db.execute(
        "SELECT * FROM transactions WHERE id = ? AND user_id = ?",
        (item_id, user_id)
    ).fetchone()

    if row is None:
        return jsonify(error="Transaction not found"), 404

    if row["kind"] == "saving":
        return jsonify(error="Savings deposits cannot be edited here"), 400

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(error="Invalid input"), 400

    updated = dict(row)

    for key in ("category", "description", "amount_cents",
                "kind", "occurred_on"):
        if key in data:
            updated[key] = data[key]

    error = validate_transaction(updated)

    if error:
        return jsonify(error=error), 400

    db.execute(
        """UPDATE transactions
        SET category = ?, description = ?, amount_cents = ?,
            kind = ?, occurred_on = ?
        WHERE id = ? AND user_id = ?""",
        (
            updated["category"].strip(),
            updated["description"].strip(),
            updated["amount_cents"],
            updated["kind"],
            updated["occurred_on"],
            item_id,
            user_id
        )
    )

    db.commit()

    row = db.execute(
        "SELECT * FROM transactions WHERE id = ? AND user_id = ?",
        (item_id, user_id)
    ).fetchone()

    return jsonify(dict(row)), 200


@bp.route("/<int:item_id>", methods=["DELETE"])
def transactions_3(item_id):
    user_id = session.get("user_id")

    if user_id is None:
        return jsonify(error="Authentication required"), 401

    db = get_db()

    row = db.execute(
        "SELECT * FROM transactions WHERE id = ? AND user_id = ?",
        (item_id, user_id)
    ).fetchone()

    if row is None:
        return jsonify(error="Transaction not found"), 404

    if row["kind"] == "saving":
        return jsonify(error="Savings deposits cannot be deleted here"), 400

    db.execute(
        "DELETE FROM transactions WHERE id = ? AND user_id = ?",
        (item_id, user_id)
    )

    db.commit()

    return jsonify(message="Transaction deleted"), 200
