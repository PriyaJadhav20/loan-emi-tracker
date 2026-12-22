from decimal import Decimal, ROUND_HALF_UP

ANNUAL_RATE = Decimal("0.08")
MONTHLY_RATE = ANNUAL_RATE / 12


def round_rupees(amount: Decimal) -> int:
    return int(amount.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def calculate_emi(principal: int, months: int) -> int:
    growth = (1 + MONTHLY_RATE) ** months
    return round_rupees(principal * MONTHLY_RATE * growth / (growth - 1))


def generate_schedule(principal: int, months: int) -> list[dict]:
    if principal <= 0 or months <= 0:
        raise ValueError("Principal and tenure must be greater than zero")

    emi = calculate_emi(principal, months)
    balance = principal
    schedule = []

    for number in range(1, months + 1):
        interest = round_rupees(balance * MONTHLY_RATE)

        if number == months:
            principal_part = balance
        else:
            principal_part = min(emi - interest, balance)

        balance -= principal_part
        schedule.append({
            "number": number,
            "emi": principal_part + interest,
            "interest": interest,
            "principal": principal_part,
            "balance": balance,
        })

    return schedule
