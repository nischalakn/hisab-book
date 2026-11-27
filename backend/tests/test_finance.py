"""Tests for expenses, budgets, alert thresholds, reports, and savings."""

from fastapi.testclient import TestClient

from tests.conftest import register_and_auth


FOOD_CAT_ID = "a1111111-1111-1111-1111-111111111101"
TRANSPORT_CAT_ID = "a1111111-1111-1111-1111-111111111102"


def test_expense_crud_and_filtering(client: TestClient) -> None:
    """Create, filter, update, and delete personal expenses."""
    headers, _ = register_and_auth(client)

    create_resp = client.post(
        "/expenses",
        headers=headers,
        json={
            "category_id": FOOD_CAT_ID,
            "amount": "250.50",
            "expense_date": "2026-11-10",
            "description": "Lunch",
        },
    )
    assert create_resp.status_code == 201
    exp_id = create_resp.json()["id"]

    list_resp = client.get("/expenses?month=2026-11", headers=headers)
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 1

    upd_resp = client.put(
        f"/expenses/{exp_id}",
        headers=headers,
        json={"amount": "300.00", "description": "Team lunch"},
    )
    assert upd_resp.status_code == 200
    assert float(upd_resp.json()["amount"]) == 300.0

    del_resp = client.delete(f"/expenses/{exp_id}", headers=headers)
    assert del_resp.status_code == 204


def test_budgets_copy_alerts_and_reports(client: TestClient) -> None:
    """Verify income wallet cap, monthly budgets, copy, warning/exceeded alerts, reports, and exports."""
    headers, _ = register_and_auth(client)

    # Without income, setting a budget must be rejected (422)
    no_inc = client.post(
        "/budgets",
        headers=headers,
        json={"category_id": FOOD_CAT_ID, "month": "2026-11", "limit_amount": "1000.00"},
    )
    assert no_inc.status_code == 422

    # Record Salary income = 5000 for 2026-11
    inc_resp = client.post(
        "/incomes",
        headers=headers,
        json={"source": "Salary", "amount": "5000.00", "income_date": "2026-11-01", "description": "Nov salary", "tags": ["salary"]},
    )
    assert inc_resp.status_code == 201

    # Set Food budget = 1000, Transport budget = 500 for 2026-11
    b1 = client.post(
        "/budgets",
        headers=headers,
        json={"category_id": FOOD_CAT_ID, "month": "2026-11", "limit_amount": "1000.00"},
    )
    assert b1.status_code == 201
    b2 = client.post(
        "/budgets",
        headers=headers,
        json={"category_id": TRANSPORT_CAT_ID, "month": "2026-11", "limit_amount": "500.00"},
    )
    assert b2.status_code == 201

    # Spend 900 on Food (90% -> 10% left warning) and 600 on Transport (120% -> exceeded)
    client.post(
        "/expenses",
        headers=headers,
        json={"category_id": FOOD_CAT_ID, "amount": "900.00", "expense_date": "2026-11-05", "description": "Groceries", "tags": ["groceries"]},
    )
    client.post(
        "/expenses",
        headers=headers,
        json={"category_id": TRANSPORT_CAT_ID, "amount": "600.00", "expense_date": "2026-11-06", "description": "Cab", "tags": ["commute"]},
    )

    alerts_resp = client.get("/alerts?month=2026-11", headers=headers)
    assert alerts_resp.status_code == 200
    alerts = alerts_resp.json()
    assert len(alerts) == 2
    assert alerts[0]["severity"] == "exceeded"
    assert alerts[0]["category_name"] == "Transport"
    assert alerts[1]["severity"] == "warning"
    assert "10.0%" in alerts[1]["message"]

    comp_resp = client.get("/reports/comprehensive?year=2026&month=2026-11", headers=headers)
    assert comp_resp.status_code == 200
    comp = comp_resp.json()
    assert float(comp["wallet"]["wallet_balance"]) == 3500.0
    assert comp["wallet"]["savings_rate_percent"] == 70.0
    assert len(comp["tag_breakdown"]) == 2

    csv_resp = client.get("/reports/export?format=csv&start_date=2026-11-01&end_date=2026-11-30", headers=headers)
    assert csv_resp.status_code == 200
    assert "Opening Balance" in csv_resp.text

    pdf_resp = client.get("/reports/export?format=pdf&start_date=2026-11-01&end_date=2026-11-30", headers=headers)
    assert pdf_resp.status_code == 200
    assert pdf_resp.content.startswith(b"%PDF")

    copy_resp = client.post("/budgets/copy?from=2026-11&to=2026-12", headers=headers)
    assert copy_resp.status_code == 200
    assert copy_resp.json()["copied_count"] == 2


def test_savings_goal_and_contributions(client: TestClient) -> None:
    """Creating a goal and adding contributions updates progress_percent."""
    headers, _ = register_and_auth(client)

    goal_resp = client.post(
        "/savings-goals",
        headers=headers,
        json={"name": "Emergency Fund", "target_amount": "10000.00"},
    )
    assert goal_resp.status_code == 201
    goal_id = goal_resp.json()["id"]

    contrib_resp = client.post(
        f"/savings-goals/{goal_id}/contributions",
        headers=headers,
        json={"amount": "2500.00", "contributed_on": "2026-11-15", "note": "Nov deposit"},
    )
    assert contrib_resp.status_code == 201
    assert float(contrib_resp.json()["total_saved"]) == 2500.0
    assert contrib_resp.json()["progress_percent"] == 25.0
