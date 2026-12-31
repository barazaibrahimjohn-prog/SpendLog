import csv
import argparse
import sys
from datetime import date

from spendlog import db


def valid_date(text):
    try:
        return date.fromisoformat(text).isoformat()
    except ValueError:
        raise argparse.ArgumentTypeError("Date must be YYYY-MM-DD")
        
        
def valid_month(text):
    try:
        date.fromisoformat(text + "-01")
    except ValueError:
        raise argparse.ArgumentTypeError("Month must be YYYY-MM")
    return text
    
    
def positive_amount(text):
    try:
        value = float(text)
    except ValueError:
        raise argparse.ArgumentTypeError("Amount must be a number")
    if value <= 0:
        raise argparse.ArgumentTypeError("Amount must be greater than 0")
    return value
    
    
def cmd_add(args):
    new_id = db.add_expense(args.date, args.amount, args.category, args.note)
    print(f"Added expense #{new_id}: {args.amount:.2f} on "
        f"{args.category} ({args.date})")
    month = args.date[:7]
    name = args.category.strip().lower()
    for row in db.month_summary(month):
        if row["category"] == name and row["over_budget"]:
            print(f"WARNING: over budget for {name} in {month} "
                  f"({row['spent']:.2f} / {row['budget']:.2f})")
                
                
def cmd_list(args):
    rows = db.list_expenses(month=args.month, category=args.category)                
    if not rows:
        print("No expenses found.")
        return
    print(f"{'ID':>4}  {'Date':<10}  {'Amount':>10}  {'Category':<12}  Note")
    for r in rows:
        print(f"{r['id']:>4}  {r['spent_on']:<10}  {r['amount']:>10.2f}  "
              f"{r['category']:<12}  {r['note'] or ''}")
    print(f"Total: {sum(r['amount'] for r in rows):.2f}")
    

def cmd_delete(args):
    if db.delete_expense(args.id):
        print(f"Deleted expense #{args.id}")
        return 0
    print(f"No expense with id {args.id}")
    return 1
    
    
def cmd_budget(args):
    db.set_budget(args.category, args.limit)
    name = args.category.strip().lower()
    print(f"Budget for {name} set to {args.limit:.2f} per month")
    
    
def cmd_summary(args):
    month = args.month or date.today().strftime("%Y-%m")
    rows = db.month_summary(month)
    if not rows:
        print(f"Nothing recorded for {month}.")
        return
    print(f"Summary for {month}.")
    print(f"{'Category':<12}  {'Spent':>10}  {'Budget':>10}  Status")
    for r in rows:
        budget = f"{r['budget']:.2f}" if r["budget"] is not None else "-"
        status = "OVER" if r["over_budget"] else "ok"
        print(f"{r['category']:<12}  {r['spent']:>10.2f}  "
            f"{budget:>10}  {status}")
    print(f"Total: {sum(r['spent'] for r in rows):.2f}")
    
    
def cmd_export(args):
    rows = db.list_expenses(month=args.month)    
    with open(args.path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "date", "amount", "category", "note"])
        for r in rows:
            writer.writerow(
                [r["id"], r["spent_on"], r["amount"], r["category"], r["note"]]
            )
    print(f"Exported {len(rows)} expenses to {args.path}")
              

def cmd_edit(args):
    changes = {
        "amount": args.amount,
        "category": args.category,
        "note": args.note,
        "spent_on": args.date,
    }
    if all(value is None for value in changes.values()):
        print("Nothing to change. Use --amount, --category, --note or --date.")
        return 1
    if db.update_expense(args.id, **changes):
        print(f"Updated expense #{args.id}")
        return 0
    print(f"No expense with id {args.id}")
    return 1


def cmd_report(args):
    month = args.month or date.today().strftime("%Y-&m")
    rows = [r for r in db.month_summary(month) if r["spent"] > 0]
    if not rows:
        print(f"Nothing recorded for {month}.")
        return
    total = sum(r["spent"] for r in rows)
    print(f"Spending report for {month}")
    for r in rows:
        share = r["spent"] / total
        bar = "#" * round(share * 30)
        print(f"{r['category']:<12} {r['spent']:>10.2f} {share:>6.1%} {bar}")
    print(f"{'Total':<12} {total:>10.2f}")


def cmd_import(args):
    try:
        f = open(args.path, newline="", encoding="utf-8")
    except FileNotFoundError:
        print(f"File not found: {args.path}")
        return 1
    added = 0
    skipped = 0
    with f:
        for row in csv.DictReader(f):
            try:
                db.add_expense(
                    valid_date(row["date"]),
                    row["amount"],
                    row["category"],
                    row.get("note") or "",
                )
                added += 1
            except (ValueError, KeyError, argparse.ArgumentTypeError):
                skipped += 1
    print(f"Imported {added} expenses, skipped {skipped}")
    return 0    

    
def build_parser():
    parser = argparse.ArgumentParser(
        prog="spending", description="Track your spending"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    
    p_add = sub.add_parser("add", help="add an expense")
    p_add.add_argument("amount", type=positive_amount)
    p_add.add_argument("category")
    p_add.add_argument("--note", default="")
    p_add.add_argument("--date", type=valid_date,
                       default=date.today().isoformat())
    p_add.set_defaults(func=cmd_add)
    
    p_list = sub.add_parser("list", help="list_expenses")
    p_list.add_argument("--month", type=valid_month)
    p_list.add_argument("--category")
    p_list.set_defaults(func=cmd_list)
    p_del = sub.add_parser("delete", help="delete an expense")
    p_del.add_argument("id", type=int)
    p_del.set_defaults(func=cmd_delete)
    
    p_budget = sub.add_parser("budget", help="set a monthly budget")
    p_budget.add_argument("category")
    p_budget.add_argument("limit", type=positive_amount)
    p_budget.set_defaults(func=cmd_budget)
    
    p_sum = sub.add_parser("summary", help="monthly summary")
    p_sum.add_argument("--month", type=valid_month)
    p_sum.set_defaults(func=cmd_summary)
    
    p_exp = sub.add_parser("export", help="export to CSV")
    p_exp.add_argument("path")
    p_exp.add_argument("--month", type=valid_month)
    p_exp.set_defaults(func=cmd_export)
    
    p_edit = sub.add_parser("edit", help="edit an expense")
    p_edit.add_argument("id", type=int)
    p_edit.add_argument("--amount", type=positive_amount)
    p_edit.add_argument("--category")
    p_edit.add_argument("--note")
    p_edit.add_argument("--date", type=valid_date)
    p_edit.set_defaults(func=cmd_edit)
    
    p_rep = sub.add_parser("report", help="spending report with bars")
    p_rep.add_argument("--month", type=valid_month)
    p_rep.set_defaults(func=cmd_report)
    
    p_imp = sub.add_parser("import", help="import expenses from CSV")
    p_imp.add_argument("path")
    p_imp.set_defaults(func=cmd_import)
    
    serve = sub.add_parser("serve", help="start the web dashboard")
    serve.add_argument("--port", type=int, default=5000)
    serve.set_defaults(func=cmd_serve)
    
    return parser
    

def cmd_serve(args):
    try:
        from spendlog.web import app
    except ImportError:
        print("Flask is not installed. Run: install -e .[web]")
        return 1
    from spendlog import db
    
    db.init_db()
    app.run(host="127.0.0.1", port=args.port)
    return 0

    
def main(argv=None):
    parser = build_parser()    
    args = parser.parse_args(argv)
    db.init_db()
    return args.func(args) or 0
    
    
    
if __name__ == "__main__":
    sys.exit(main())    
        
      