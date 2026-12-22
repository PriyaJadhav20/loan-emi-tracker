import calendar
import csv
import io
import sqlite3
from datetime import date

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from db import connect
from emi import generate_schedule

# Mock login, as the assignment allows. Not safe for real use.
USERNAME, PASSWORD, TOKEN = "staff", "staff123", "mock-staff-token"


class Login(BaseModel):
    username: str
    password: str


class Member(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=100)
    emp_id: str = Field(min_length=1, max_length=30)
    salary: int = Field(gt=0, le=100_000_000)


class Loan(BaseModel):
    member_id: int
    principal: int = Field(gt=0, le=100_000_000)
    months: int = Field(gt=0, le=360)


def require_login(authorization: str = Header("")):
    if authorization != f"Bearer {TOKEN}":
        raise HTTPException(401, "Please log in")


app = FastAPI(title="Loan EMI Tracker")
api = APIRouter(prefix="/api", dependencies=[Depends(require_login)])


def add_months(start: date, count: int) -> date:
    years, month_index = divmod(start.month - 1 + count, 12)
    year, month = start.year + years, month_index + 1
    # 31 Jan + 1 month becomes the last day of February
    return date(year, month, min(start.day, calendar.monthrange(year, month)[1]))


def describe_loan(row: sqlite3.Row) -> dict:
    start = date.fromisoformat(row["start_date"])
    schedule = generate_schedule(row["principal"], row["months"])
    for item in schedule:
        item["due_date"] = add_months(start, item["number"]).isoformat()
        item["paid"] = item["number"] <= row["paid_count"]
    outstanding = row["principal"] - sum(i["principal"] for i in schedule if i["paid"])
    return {
        **dict(row),
        "outstanding": outstanding,
        "status": "Active" if outstanding > 0 else "Closed",
        "schedule": schedule,
    }


def fetch_loans(conn, loan_id=None) -> list[dict]:
    query = ("SELECT loans.*, members.name AS member_name FROM loans "
             "JOIN members ON members.id = loans.member_id")
    if loan_id is None:
        rows = conn.execute(query + " ORDER BY loans.id")
    else:
        rows = conn.execute(query + " WHERE loans.id = ?", (loan_id,))
    return [describe_loan(row) for row in rows]


def get_loan_or_404(conn, loan_id: int) -> dict:
    loans = fetch_loans(conn, loan_id)
    if not loans:
        raise HTTPException(404, "Loan not found")
    return loans[0]


@app.post("/login")
def login(body: Login):
    if (body.username, body.password) != (USERNAME, PASSWORD):
        raise HTTPException(401, "Wrong username or password")
    return {"token": TOKEN}


@api.get("/members")
def list_members():
    with connect() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM members ORDER BY name")]


@api.post("/members", status_code=201)
def add_member(member: Member):
    try:
        with connect() as conn:
            cursor = conn.execute(
                "INSERT INTO members (name, emp_id, salary) VALUES (?, ?, ?)",
                (member.name, member.emp_id, member.salary))
            return {"id": cursor.lastrowid, **member.model_dump()}
    except sqlite3.IntegrityError:
        raise HTTPException(409, "That member ID already exists")


@api.get("/loans")
def list_loans():
    with connect() as conn:
        return fetch_loans(conn)


@api.post("/loans", status_code=201)
def add_loan(loan: Loan):
    try:
        with connect() as conn:
            cursor = conn.execute(
                "INSERT INTO loans (member_id, principal, months, start_date) "
                "VALUES (?, ?, ?, ?)",
                (loan.member_id, loan.principal, loan.months, date.today().isoformat()))
            return get_loan_or_404(conn, cursor.lastrowid)
    except sqlite3.IntegrityError:
        raise HTTPException(404, "Member not found")


@api.get("/loans/{loan_id}")
def loan_detail(loan_id: int):
    with connect() as conn:
        return get_loan_or_404(conn, loan_id)


@api.post("/loans/{loan_id}/pay")
def pay_next_emi(loan_id: int):
    with connect() as conn:
        get_loan_or_404(conn, loan_id)
        conn.execute("UPDATE loans SET paid_count = paid_count + 1 "
                     "WHERE id = ? AND paid_count < months", (loan_id,))
        return get_loan_or_404(conn, loan_id)


@api.get("/report")
def report():
    with connect() as conn:
        members = conn.execute("SELECT * FROM members ORDER BY name").fetchall()
        loans = fetch_loans(conn)
    return [{"emp_id": m["emp_id"], "name": m["name"],
             "outstanding": sum(l["outstanding"] for l in loans if l["member_id"] == m["id"])}
            for m in members]


def safe_cell(text: str) -> str:
    # stops spreadsheet apps running a typed value as a formula
    return "'" + text if text.startswith(("=", "+", "-", "@")) else text


@api.get("/report.csv")
def report_csv():
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["Member ID", "Name", "Outstanding (INR)"])
    for row in report():
        writer.writerow([safe_cell(row["emp_id"]), safe_cell(row["name"]), row["outstanding"]])
    return Response(out.getvalue().encode("utf-8-sig"), media_type="text/csv")


app.include_router(api)
app.mount("/", StaticFiles(directory="static", html=True))
