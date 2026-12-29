from flask import Flask, jsonify, request

from spendlog import db

app = Flask(__name__)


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
    
    
if __name__ == "__main__":
    db.init_db()
    app.run(debug=True)