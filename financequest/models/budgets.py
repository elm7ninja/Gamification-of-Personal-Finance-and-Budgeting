"""TODO: SQLite access for budgets. Parameterized queries only; scope by user ID."""
from flask import Blueprint, jsonify, request

# Import your database connection or helper functions here
# from app.db import get_db

bp = Blueprint("budgets", __name__, url_prefix="/api/budgets")


@bp.route("/", methods=["GET"])
def get_budgets():
    #connect to db
    db = get_db()
    #get all budgets for the current user
    budgets = db.execute("SELECT * FROM budgets").fetchall()

    results = []

    # Example loop structure to calculate spending per category
    # for row in budgets:
    #     category = row["category"]
    #     limit_amount = row["limit_amount"]
    #
    #     # TODO: Query transactions table to sum spending for this category
    #     spent = 0.0
    #
    #     results.append({
    #         "category": category,
    #         "limit": limit_amount,
    #         "spent": spent
    #     })

    return jsonify(results), 200


@bp.route("/", methods=["POST"])
def set_budget():
    data = request.get_json()

    # Check if the user actually sent JSON data
    if not data:
        return jsonify({"error": "No input data provided"}), 400

    category = data.get("category")
    amount = data.get("amount")

    # Basic validation to make sure fields exist and amount is valid
    if not category or amount is None:
        return jsonify({"error": "Category and amount are required"}), 400

    if type(amount) not in (int, float) or amount <= 0:
        return jsonify({"error": "Budget amount must be a positive number"}), 400

    # TODO: Connect to database and insert or update the budget limit
    db = get_db()
    
    #insert budget limit for the given category
    db.execute(
        "INSERT OR REPLACE INTO budgets (category, limit_amount) VALUES (?, ?)",
            (category, amount)
    )
    
    #save changes to the database
    db.commit()
    
    #Insert or update the budget limit for the given category
    db.execute(
        "INSERT OR REPLACE INTO budgets (category, amount) VALUES (?, ?)",
         (category, amount)
    )
    #save changes to the database
    db.commit()

    return jsonify({
        "message": "Budget saved",
        "category": category,
        "amount": amount
    }), 201


@bp.route("/alerts", methods=["GET"])
def get_budget_alerts():
    # TODO: Fetch all budgets and total spending for each category from the database
    db = get_db()
    #get all budgets for the current user
    budgets = db.execute("SELECT * FROM budgets").fetchall()
    
    budget_data = []
    for row in budgets:
        budget_data.append({
            "category": row["category"],
            "limit": row["limit_amount"],
            "spent": 0.0  # Placeholder for actual spending; replace with real data
        })  
    alerts = []
    

    # Example logic for checking the 80% and 100% thresholds
    for item in budget_data:
         limit = item["limit"]
         spent = item["spent"]
         
         if limit > 0:
            percent_used = (spent / limit) * 100
    
            if percent_used >= 100:
                alerts.append({
                    "category": item["category"],
                    "level": "100%",
                    "message": "You have reached or exceeded your budget limit."
                })
            elif percent_used >= 80:
                alerts.append({
                    "category": item["category"],
                    "level": "80%",
                    "message": "You have used at least 80% of your budget."
                })

    return jsonify(alerts), 200