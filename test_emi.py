import pytest

from emi import generate_schedule


@pytest.mark.parametrize("principal, months", [(100000, 12), (10, 12), (5000000, 240)])
def test_schedule_balances(principal, months):
    rows = generate_schedule(principal, months)
    assert len(rows) == months
    assert sum(row["principal"] for row in rows) == principal
    assert rows[-1]["balance"] == 0
    assert all(row["balance"] >= 0 for row in rows)


def test_one_month_loan():
    assert generate_schedule(100000, 1)[0]["emi"] == 100667


@pytest.mark.parametrize("principal, months", [(0, 12), (1000, 0)])
def test_invalid_input(principal, months):
    with pytest.raises(ValueError):
        generate_schedule(principal, months)
