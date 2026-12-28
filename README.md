# SpendLog

A command-line expense tracker built with Python and SQLite.

## Features

- Add, list and delete expenses
- Monthly budgets per category, with a warning when you go over
- Monthly summary report
- CSV export
- Test suite with pytest

## Setup

```

python -m spendlog.cli add 250 food --note lunch
python -m spendlog.cli add 300 transport --date 2026-12-01
python -m spendlog.cli list --month 2026-12
python -m spendlog.cli budget food 2000
python -m spendlog.cli summary --month 2026-12
python -m spendlog.cli export export expenses.csv
python -m spendlog.cli edit 1 --amount 300 --note "updated"
python -m spendlog.cli delete 1
```


## Tests

```
pytest -q
```

