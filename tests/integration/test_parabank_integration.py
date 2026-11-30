"""Integration tests: login service + account service + transaction service + web UI."""
from decimal import Decimal

import pytest

from tests.config import API_URL, PASSWORD, UI_URL, USERNAME

pytestmark = [pytest.mark.integration, pytest.mark.usefixtures("server")]


def balance(api, account_id):
    return Decimal(str(api.get(f"{API_URL}/accounts/{account_id}", timeout=15).json()["balance"]))


def test_int01_login_id_resolves_to_customer_accounts(api):
    """Login service -> accounts service: the id returned by login is accepted and owns the accounts."""
    cid = api.get(f"{API_URL}/login/{USERNAME}/{PASSWORD}", timeout=15).json()["id"]
    r = api.get(f"{API_URL}/customers/{cid}/accounts", timeout=15)
    assert r.status_code == 200 and r.json()
    assert all(a["customerId"] == cid for a in r.json())


def test_int02_failed_login_gives_no_access(api):
    """Invalid login must not yield an id that can be used to read accounts."""
    r = api.get(f"{API_URL}/login/{USERNAME}/wrong", timeout=15)
    assert r.status_code >= 400
    assert "customerId" not in r.text


def test_int03_transfer_consistent_across_accounts_and_transactions(api, accounts):
    """Transfer service -> account balances + transaction history."""
    a, b = accounts[0]["id"], accounts[1]["id"]
    ba, bb = balance(api, a), balance(api, b)
    r = api.post(f"{API_URL}/transfer", params={"fromAccountId": a, "toAccountId": b, "amount": "2.50"}, timeout=15)
    assert r.status_code == 200
    assert balance(api, a) == ba - Decimal("2.50")
    assert balance(api, b) == bb + Decimal("2.50")
    assert any("Funds Transfer Received" in t["description"] and Decimal(str(t["amount"])) == Decimal("2.5")
               for t in api.get(f"{API_URL}/accounts/{b}/transactions", timeout=15).json())


def test_int04_failed_transfer_leaves_data_unchanged(api, accounts):
    """Transfer to a non-existent account must not take money from the source."""
    a = accounts[0]["id"]
    before = balance(api, a)
    r = api.post(f"{API_URL}/transfer", params={"fromAccountId": a, "toAccountId": 99999999, "amount": "1.00"},
                 timeout=15)
    assert r.status_code >= 400
    assert balance(api, a) == before


def test_int05_ui_transfer_is_visible_through_api(api, accounts):
    """Browser UI -> REST service -> database: a transfer made in the UI changes API balances."""
    sync_api = pytest.importorskip("playwright.sync_api")
    a, b = accounts[0]["id"], accounts[1]["id"]
    ba, bb = balance(api, a), balance(api, b)
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(UI_URL)
        page.fill("input[name='username']", USERNAME)
        page.fill("input[name='password']", PASSWORD)
        page.click("input[value='Log In']")
        page.wait_for_url("**/overview.htm")
        page.click("a:text('Transfer Funds')")
        page.wait_for_function("document.querySelectorAll('#fromAccountId option').length > 1")
        page.fill("#amount", "3")
        page.select_option("#fromAccountId", str(a))
        page.select_option("#toAccountId", str(b))
        page.click("input[value='Transfer']")
        page.locator("#showResult").wait_for(state="visible")
        browser.close()
    assert balance(api, a) == ba - 3
    assert balance(api, b) == bb + 3
