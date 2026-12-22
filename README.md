# Loan EMI Tracker

## Run (Python 3.10+)
    python -m venv venv
    source venv/bin/activate        # Windows: venv\Scripts\activate
    pip install -r requirements.txt
    uvicorn main:app --reload
Open http://127.0.0.1:8000 and log in with `staff` / `staff123`.

Tests: `python -m pytest`

## Tech choices
FastAPI (input validation), SQLite (no server setup), plain HTML and JavaScript (no build step).

## Assumptions
- Money is in whole rupees, rounded half up. The last EMI absorbs the rounding difference.
- Very small loans can be repaid before the last month, leaving zero rows.
- First EMI is due one month after the loan is created.
- "Mark next EMI paid" records repayment; outstanding means unpaid principal.
- The schedule is recalculated from principal, tenure and start date rather than stored.
- Limits: tenure up to 360 months, amounts up to ₹10,00,00,000.

## AI usage
The code and this README were generated with Claude. 
I ran the app and tested a sample loan, the edge cases and the CSV export. I went through the EMI calculation line by line with Claude and can explain it.

## Not done / to improve
Real authentication, foreclosure, top-up gating, search, pagination.
