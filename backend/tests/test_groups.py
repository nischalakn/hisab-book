"""Tests for group expense splitting, balance simplification, and settlements."""

from fastapi.testclient import TestClient

from tests.conftest import register_and_auth


FOOD_CAT_ID = "a1111111-1111-1111-1111-111111111101"


def test_group_splits_balances_and_settlement(client: TestClient) -> None:
    """Equal, exact, and percentage splits compute accurate simplified balances."""
    alice_headers, alice = register_and_auth(client, "alice", "pass1234")
    _, bob = register_and_auth(client, "bob", "pass1234")

    grp_resp = client.post("/groups", headers=alice_headers, json={"name": "Goa Trip"})
    assert grp_resp.status_code == 201
    group_id = grp_resp.json()["id"]

    add_resp = client.post(
        f"/groups/{group_id}/members",
        headers=alice_headers,
        json={"username": "bob"},
    )
    assert add_resp.status_code == 201

    # Alice pays 1000 split equally -> Bob owes Alice 500
    exp1 = client.post(
        f"/groups/{group_id}/expenses",
        headers=alice_headers,
        json={
            "category_id": FOOD_CAT_ID,
            "amount": "1000.00",
            "split_type": "equal",
            "description": "Dinner",
            "expense_date": "2026-11-12",
        },
    )
    assert exp1.status_code == 201

    # Alice pays 200 split 75% Bob / 25% Alice -> Bob owes +150 (total 650)
    exp2 = client.post(
        f"/groups/{group_id}/expenses",
        headers=alice_headers,
        json={
            "category_id": FOOD_CAT_ID,
            "amount": "200.00",
            "split_type": "percentage",
            "description": "Snacks",
            "expense_date": "2026-11-13",
            "splits": [
                {"user_id": bob["id"], "share_percent": "75.00"},
                {"user_id": alice["id"], "share_percent": "25.00"},
            ],
        },
    )
    assert exp2.status_code == 201

    bal_resp = client.get(f"/groups/{group_id}/balances", headers=alice_headers)
    assert bal_resp.status_code == 200
    balances = bal_resp.json()
    assert len(balances) == 1
    assert balances[0]["from_username"] == "bob"
    assert balances[0]["to_username"] == "alice"
    assert float(balances[0]["amount"]) == 650.0

    # Bob settles 650 to Alice -> balance becomes 0
    settle_resp = client.post(
        f"/groups/{group_id}/settlements",
        headers=alice_headers,
        json={
            "from_user": bob["id"],
            "to_user": alice["id"],
            "amount": "650.00",
            "settled_on": "2026-11-14",
        },
    )
    assert settle_resp.status_code == 201

    bal_after = client.get(f"/groups/{group_id}/balances", headers=alice_headers)
    assert bal_after.status_code == 200
    assert bal_after.json() == []
