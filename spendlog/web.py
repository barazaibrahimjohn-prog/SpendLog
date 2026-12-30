from datetime import date

from flask import Flask, jsonify, render_template, request

from spendlog import db

app = Flask(__name__)


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/expenses")
def api_list():
    rows = db.list_expenses(
        month=request.args.get("month"),
        category=request.args.get("category"),
    )
    return jsonify(rows)
    
    
@app.post("/api/expenses")
def api_add():
    data = request.get_json(silent=True) or {}
    try:
        new_id = db.add_expense(
            data["date"], data["amount"], data["category"], data.get("note", "")
        )
    except KeyError as err:
        return jsonify({"error": f"missing field: {err.args[0]}"}), 400
    except ValueError as err:
        return jsonify({"error": str(err)}), 400
    return jsonify({"id": new_id}), 201
    

@app.get("/api/summary")
def api_summary():
    month = request.args.get("month")
    if not month:
        return jsonify({"error": "month is required (YYYY-MM)"}), 400
    try:
        date.fromisoformat(month + "-01")
    except ValueError:
        return jsonify({"error": "month must be YYYY-MM"}), 400
    return jsonify(db.month_summary(month))


@app.delete("/api/expenses/<int:expense_id>")
def api_delete(expense_id):
    if db.delete_expense(expense_id):
        return "", 204
    return jsonify({"error": "not found"}), 404


@app.put("/api/expenses/<int:expense_id>")
def api_update(expense_id):
    data = request.get_json(silent=True) or {}
    changes = {
        "amount": data.get("amount"),
        "category": data.get("category"),
        "note": data.get("note"),
        "spent_on": data.get("date"),
    }
    if all(value is None for value in changes.values()):
        return jsonify({"error": "nothing to update"}), 400
    try:
        updated = db.update_expense(expense_id, **changes)
    except ValueError as err:
        return jsonify({"error": str(err)}), 400
    if not updated:
        return jsonify({"error": "not found"}), 404
    return jsonify({"id": expense_id})
        

    
if __name__ == "__main__":
    db.init_db()
    app.run(debug=True)