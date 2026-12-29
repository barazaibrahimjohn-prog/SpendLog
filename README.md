# SpendLog

[![tests](https://github.com/barazaibrahimjohn-prog/SpendLog/actions/workflows/tests.yml/badge.svg)](https://github.com/barazaibrahimjohn-prog/SpendLog/actions/workflows/tests.yml)

A command-line expense tracker built with Python and SQLite.

## Features

- Add, list and delete expenses
- Monthly budgets per category, with a warning when you go over
- Monthly summary and a text report with bar charts
- CSV export and import
- Installable `spendlog` command
- Test suite with pytest

## Install

```
python -m venv venv
venv\Scripts\activate
pip install -e .
```

## Usage

```
spendlog add 250 food --note lunch
spendlog add 300 transport --date 2026-12-01
spendlog list --month 2026-12
spendlog edit 1 --amount 300 --note "updated"
spendlog budget food 2000
spendlog summary --month 2026-12
spendlog report --month 2026-12
spendlog export expenses.csv
spendlog import expenses.csv
spendlog delete 1
```

## Where data is stored

The database lives in `.spendlog\spendlog.db` in your user folder.
Set the `SPENDLOG_DB` environment variable to use a different file.

## Web API

```
pip install -e ".[web]"
python -m spendlog.web
```

- `GET /api/expenses?month=2026-12&category=food` lists expenses
- `POST /api/expenses` adds one (JSON: `date`, `amount`, `category`, `note`)

## Tests

```
pip install pytest
pytest -q
```

