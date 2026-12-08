from flask import Blueprint, jsonify, request, session
from werkzeug.security import generate_password_hash, check_password_hash
from services.database import get_db
import sqlite3

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@bp.route("/register", methods=["POST"])
def auth_0():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Invalid input"), 400

    email = data.get("email", "")
    password = data.get("password", "")
    name = data.get("display_name", data.get("name", ""))

    if not all(isinstance(v, str) for v in (email, password, name)):
        return jsonify(error="Invalid input"), 400

    email = email.strip().lower()
    name = name.strip()

    if not email or "@" not in email or not name:
        return jsonify(error="Valid email and name are required"), 400

    if len(password) < 8:
        return jsonify(error="Password must be at least 8 characters"), 400

    db = get_db()

    try:
        cursor = db.execute(
            """INSERT INTO users
            (email, password_hash, display_name)
            VALUES (?, ?, ?)""",
            (email, generate_password_hash(password), name)
        )

        user_id = cursor.lastrowid

        db.execute(
            "INSERT INTO mascots (user_id) VALUES (?)",
            (user_id,)
        )

        db.commit()

    except sqlite3.IntegrityError:
        db.rollback()
        return jsonify(error="Email already registered"), 409

    session.clear()
    session["user_id"] = user_id

    return jsonify(
        message="Account created",
        user_id=user_id,
        display_name=name
    ), 201


@bp.route("/login", methods=["POST"])
def auth_1():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Invalid input"), 400

    email = data.get("email", "")
    password = data.get("password", "")

    if not isinstance(email, str) or not isinstance(password, str):
        return jsonify(error="Invalid credentials"), 400

    email = email.strip().lower()

    user = get_db().execute(
        "SELECT * FROM users WHERE email = ?",
        (email,)
    ).fetchone()

    if user is None or not check_password_hash(
        user["password_hash"], password
    ):
        return jsonify(error="Invalid email or password"), 401

    session.clear()
    session["user_id"] = user["id"]

    return jsonify(
        message="Login successful",
        user_id=user["id"],
        display_name=user["display_name"]
    ), 200


@bp.route("/logout", methods=["POST"])
def auth_2():
    session.clear()
    return jsonify(message="Logged out"), 200


@bp.route("/me", methods=["GET"])
def current_user():
    user_id = session.get("user_id")

    if user_id is None:
        return jsonify(error="Authentication required"), 401

    user = get_db().execute(
        "SELECT id, email, display_name FROM users WHERE id = ?",
        (user_id,)
    ).fetchone()

    if user is None:
        session.clear()
        return jsonify(error="User not found"), 401

    return jsonify(dict(user)), 200
