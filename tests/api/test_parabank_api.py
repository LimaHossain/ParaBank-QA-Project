"""API tests for ParaBank REST services (GET/POST /parabank/services/bank/...).

Endpoints come from the ParaBank source (ParaBankService.java). JSON is requested
with 'Accept: application/json' (the default representation is XML).
Assumption (the API has no written error spec): failed requests return a 4xx/5xx
status and no success payload. Exact error codes are therefore asserted as >= 400.
"""
from decimal import Decimal

import pytest

from tests.config import API_URL, PASSWORD, USERNAME

pytestmark = [pytest.mark.api, pytest.mark.usefixtures("server")]


def bal(api, account_id):
    r = api.get(f"{API_URL}/accounts/{account_id}", timeout=15)
    assert r.status_code == 200
    return Decimal(str(r.json()["balance"]))


# ---- successful requests ---------------------------------------------------
def test_api01_login_valid(api):
    """GET /login/{user}/{pass} -> 200 + customer JSON."""
    r = api.get(f"{API_URL}/login/{USERNAME}/{PASSWORD}", timeout=15)
    assert r.status_code == 200
    assert "application/json" in r.headers["Content-Type"]
    body = r.json()
    assert isinstance(body["id"], int) and body["id"] > 0
    assert body["firstName"]


def test_api02_get_accounts(api, customer):
    """GET /customers/{id}/accounts -> list of the customer's accounts."""
    r = api.get(f"{API_URL}/customers/{customer['id']}/accounts", timeout=15)
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data, list) and data
    for a in data:
        assert a["customerId"] == customer["id"]
        assert {"id", "type", "balance"} <= a.keys()


def test_api03_get_single_account(api, accounts):
    """GET /accounts/{id} -> same account as in the list."""
    first = accounts[0]
    r = api.get(f"{API_URL}/accounts/{first['id']}", timeout=15)
    assert r.status_code == 200
    assert r.json()["id"] == first["id"]


# ---- invalid / malformed requests -----------------------------------------
def test_api04_login_wrong_password(api):
    r = api.get(f"{API_URL}/login/{USERNAME}/definitely-wrong", timeout=15)
    assert r.status_code >= 400
    assert "firstName" not in r.text  # no customer data leaked


def test_api05_login_unknown_user(api):
    r = api.get(f"{API_URL}/login/no_such_user_xyz/demo", timeout=15)
    assert r.status_code >= 400


def test_api06_account_id_not_numeric(api):
    """Malformed path parameter."""
    r = api.get(f"{API_URL}/accounts/abc", timeout=15)
    assert r.status_code >= 400


def test_api07_transfer_amount_not_numeric(api, accounts):
    a, b = accounts[0]["id"], accounts[1]["id"]
    before = bal(api, a)
    r = api.post(f"{API_URL}/transfer", params={"fromAccountId": a, "toAccountId": b, "amount": "abc"}, timeout=15)
    assert r.status_code >= 400
    assert bal(api, a) == before


# ---- boundary / validation -------------------------------------------------
def test_api08_nonexistent_account(api):
    r = api.get(f"{API_URL}/accounts/99999999", timeout=15)
    assert r.status_code >= 400


def test_api09_nonexistent_customer_accounts(api):
    r = api.get(f"{API_URL}/customers/99999999/accounts", timeout=15)
    assert r.status_code >= 400


def test_api10_transfer_missing_amount(api, accounts):
    r = api.post(f"{API_URL}/transfer",
                 params={"fromAccountId": accounts[0]["id"], "toAccountId": accounts[1]["id"]}, timeout=15)
    assert r.status_code >= 400


def test_api11_transfer_minimum_amount_exact(api, accounts):
    """Boundary: 0.01 moves exactly one cent out and in."""
    a, b = accounts[0]["id"], accounts[1]["id"]
    ba, bb = bal(api, a), bal(api, b)
    r = api.post(f"{API_URL}/transfer", params={"fromAccountId": a, "toAccountId": b, "amount": "0.01"}, timeout=15)
    assert r.status_code == 200
    assert bal(api, a) == ba - Decimal("0.01")
    assert bal(api, b) == bb + Decimal("0.01")


# ---- state change ----------------------------------------------------------
def test_api12_deposit_increases_balance(api, accounts):
    a = accounts[0]["id"]
    before = bal(api, a)
    r = api.post(f"{API_URL}/deposit", params={"accountId": a, "amount": "5.00"}, timeout=15)
    assert r.status_code == 200
    assert bal(api, a) == before + Decimal("5.00")


def test_api13_transfer_creates_transactions(api, accounts):
    a, b = accounts[0]["id"], accounts[1]["id"]
    n_before = len(api.get(f"{API_URL}/accounts/{a}/transactions", timeout=15).json())
    r = api.post(f"{API_URL}/transfer", params={"fromAccountId": a, "toAccountId": b, "amount": "1.00"}, timeout=15)
    assert r.status_code == 200
    tx = api.get(f"{API_URL}/accounts/{a}/transactions", timeout=15).json()
    assert len(tx) == n_before + 1
    assert any("Funds Transfer Sent" in t["description"] for t in tx)
