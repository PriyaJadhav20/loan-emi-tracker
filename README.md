# Loan EMI Tracker

A small loan-management app. Staff log in, add members, create loans, and the app generates the repayment schedule (8% per annum, reducing balance) and tracks what is outstanding.

## How to run (Python 3.10+)

```bash
python -m venv venv
venv\Scripts\activate           # Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Open http://127.0.0.1:8000 and log in with `staff` / `staff123`.

Run the tests with `python -m pytest`.

## Tech choices and why

| Part | Choice | Why |
|---|---|---|
| Backend | FastAPI | Validates input automatically, small amount of code |
| Database | SQLite (built-in `sqlite3`) | No server to install; plain SQL is easy to read |
| Frontend | Plain HTML, CSS and JavaScript | No build step; one command runs everything |
| Money | `Decimal`, not `float` | Avoids floating-point errors and Python's banker's rounding |

## How the EMI is calculated

- Monthly rate `r` = 8% / 12.
- `EMI = P × r × (1+r)^n / ((1+r)^n − 1)`, rounded to whole rupees.
- Each month: interest = outstanding balance × r; principal part = EMI − interest; balance falls by the principal part. Interest falls over time because it is charged only on what is still owed.
- The **last** instalment repays whatever balance is left, so rounding never leaves a few rupees hanging. Its EMI can differ slightly from the others.
- Example: ₹1,00,000 over 12 months gives an EMI of ₹8,699 and a final EMI of ₹8,697.

The calculation is in `emi.py` and is covered by tests in `test_emi.py`.

## Assumptions

- Amounts are whole rupees, rounded half up.
- The first EMI is due one month after the loan is created. If a month is shorter (for example 31 Jan), the due date moves to its last day.
- The schedule is recalculated from principal, tenure and start date instead of being stored.
- "Mark next EMI paid" records repayments. Outstanding means unpaid principal, and a loan is Closed when it reaches zero.
- Very small loans can be repaid before the last month, leaving zero-value rows.
- Limits: tenure 1 to 360 months, amounts up to ₹10,00,00,000.
- Member IDs must be unique.
- Login is a hardcoded mock, as the assignment allows.

## Edge cases handled

- Tenure or principal of zero or less is rejected.
- A 1-month loan gives one EMI of principal plus one month's interest.
- Duplicate member IDs and unknown members return clear errors.
- CSV export prefixes values starting with `=`, `+`, `-` or `@` so spreadsheets do not run them as formulas.
- User-entered text is escaped before it is shown on screen.

## Project layout

```
main.py        API routes and due-date logic
emi.py         EMI maths and schedule generation
db.py          SQLite connection and tables
static/        index.html, style.css, app.js
test_emi.py    tests for the EMI maths
test_api.py    tests for the API
```

## AI usage

I used Claude to help build this project. It generated the first version of the code and this README, and it walked me through the code line by line.

What I did myself: **[WRITE YOUR OWN ACCOUNT HERE: what you ran, tested, changed and can explain. For example: ran every sample case, checked the schedule by hand, changed X.]**

## Not done / what I would improve

- Real authentication with hashed passwords and expiring tokens
- Foreclosure and top-up gating (the bonus items)
- Search, filters and pagination
- Recording each payment with a date, instead of a simple paid count
- Multi-language UI
