"""Playwright functional scenarios (UI-01..UI-07)."""
import pytest
from playwright.sync_api import expect

from tests.config import PASSWORD, UI_URL, USERNAME

pytestmark = pytest.mark.ui


def _login(page, username=USERNAME, password=PASSWORD):
    page.goto(UI_URL)
    page.fill("input[name='username']", username)
    page.fill("input[name='password']", password)
    page.click("input[value='Log In']")


def _login_ok(page):
    _login(page)
    page.wait_for_url("**/overview.htm")


def test_ui01_login_success(page):
    _login_ok(page)
    expect(page).to_have_title("ParaBank | Accounts Overview")


def test_ui02_login_invalid(page):
    _login(page, USERNAME, "wrong")
    expect(page.locator("p.error")).to_contain_text("could not be verified")
    expect(page).not_to_have_title("ParaBank | Accounts Overview")


def test_ui03_login_empty_fields(page):
    page.goto(UI_URL)
    page.click("input[value='Log In']")
    expect(page.locator("p.error")).to_contain_text("enter a username and password")


def test_ui04_account_overview_shows_accounts(page):
    _login_ok(page)
    expect(page.locator("#accountTable")).to_be_visible()
    expect(page.locator("#accountTable tbody a[href*='activity.htm']").first).to_be_visible()


def test_ui05_transfer_workflow(page):
    """Multi-step workflow: login -> transfer -> confirmation."""
    _login_ok(page)
    page.click("a:text('Transfer Funds')")
    page.wait_for_function("document.querySelectorAll('#fromAccountId option').length > 1")
    from_id = page.locator("#fromAccountId option").first.get_attribute("value")
    to_id = page.locator("#toAccountId option").last.get_attribute("value")
    page.fill("#amount", "10")
    page.select_option("#fromAccountId", from_id)
    page.select_option("#toAccountId", to_id)
    page.click("input[value='Transfer']")
    expect(page.locator("#showResult .title")).to_have_text("Transfer Complete!")
    expect(page.locator("#amountResult")).to_have_text("$10.00")
    expect(page.locator("#fromAccountIdResult")).to_have_text(from_id)
    expect(page.locator("#toAccountIdResult")).to_have_text(to_id)


def test_ui06_bill_pay_required_field_validation(page):
    _login_ok(page)
    page.click("a:text('Bill Pay')")
    page.click("input[value='Send Payment']")
    expect(page.locator("#validationModel-name")).to_be_visible()


def test_ui07_logout_workflow_blocks_protected_page(page):
    _login_ok(page)
    page.click("a:text('Log Out')")
    expect(page.locator("input[name='username']")).to_be_visible()
    page.goto(UI_URL.replace("index.htm", "overview.htm"))
    expect(page.locator("input[name='username']")).to_be_visible()
    expect(page).not_to_have_title("ParaBank | Accounts Overview")
