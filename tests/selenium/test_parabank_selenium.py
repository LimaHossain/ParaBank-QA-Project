"""Selenium functional scenarios (UI-01..UI-07)."""
import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

from tests.config import PASSWORD, UI_URL, USERNAME

pytestmark = pytest.mark.ui


def wait(driver, t=10):
    return WebDriverWait(driver, t)


def _login(driver, username=USERNAME, password=PASSWORD):
    driver.get(UI_URL)
    driver.find_element(By.NAME, "username").send_keys(username)
    driver.find_element(By.NAME, "password").send_keys(password)
    driver.find_element(By.CSS_SELECTOR, "input[value='Log In']").click()


def _login_ok(driver):
    _login(driver)
    wait(driver).until(EC.title_contains("Accounts Overview"))


def test_ui01_login_success(driver):
    _login_ok(driver)
    assert "Accounts Overview" in driver.title


def test_ui02_login_invalid_password(driver):
    _login(driver, USERNAME, "wrongpass")
    error = wait(driver).until(EC.visibility_of_element_located((By.CSS_SELECTOR, "p.error")))
    assert "could not be verified" in error.text
    assert "Accounts Overview" not in driver.title


def test_ui03_login_empty_fields(driver):
    driver.get(UI_URL)
    driver.find_element(By.CSS_SELECTOR, "input[value='Log In']").click()
    error = wait(driver).until(EC.visibility_of_element_located((By.CSS_SELECTOR, "p.error")))
    assert "enter a username and password" in error.text


def test_ui04_overview_lists_accounts(driver):
    _login_ok(driver)
    table = driver.find_element(By.ID, "accountTable")
    # rows are loaded by AJAX; wait for at least one account link
    wait(driver).until(lambda d: len(table.find_elements(By.CSS_SELECTOR, "tbody a[href*='activity.htm']")) > 0)
    assert table.is_displayed()


def test_ui05_transfer_workflow(driver):
    """Multi-step workflow: login -> open transfer -> fill form -> confirmation shows amount and accounts."""
    _login_ok(driver)
    driver.find_element(By.LINK_TEXT, "Transfer Funds").click()
    from_el = wait(driver).until(EC.presence_of_element_located((By.ID, "fromAccountId")))
    wait(driver).until(lambda d: len(from_el.find_elements(By.TAG_NAME, "option")) > 1)
    driver.find_element(By.ID, "amount").send_keys("10")
    from_sel = Select(from_el)
    to_sel = Select(driver.find_element(By.ID, "toAccountId"))
    from_id = from_sel.options[0].get_attribute("value")
    to_id = to_sel.options[-1].get_attribute("value")
    from_sel.select_by_value(from_id)
    to_sel.select_by_value(to_id)
    driver.find_element(By.CSS_SELECTOR, "input[value='Transfer']").click()

    # NOTE: the page has two <h1 class="title"> (form + result). Wait on the *result* one.
    result = wait(driver).until(EC.visibility_of_element_located((By.CSS_SELECTOR, "#showResult .title")))
    assert "Transfer Complete" in result.text
    assert driver.find_element(By.ID, "amountResult").text == "$10.00"
    assert driver.find_element(By.ID, "fromAccountIdResult").text == from_id
    assert driver.find_element(By.ID, "toAccountIdResult").text == to_id


def test_ui06_bill_pay_required_field_validation(driver):
    """Negative: submitting an empty bill-pay form shows validation messages."""
    _login_ok(driver)
    driver.find_element(By.LINK_TEXT, "Bill Pay").click()
    wait(driver).until(EC.element_to_be_clickable((By.CSS_SELECTOR, "input[value='Send Payment']"))).click()
    msg = wait(driver).until(EC.visibility_of_element_located((By.ID, "validationModel-name")))
    assert msg.is_displayed()


def test_ui07_logout_workflow_blocks_protected_page(driver):
    """Multi-step workflow: login -> logout -> protected page is no longer reachable."""
    _login_ok(driver)
    driver.find_element(By.LINK_TEXT, "Log Out").click()
    wait(driver).until(EC.visibility_of_element_located((By.NAME, "username")))
    driver.get(UI_URL.replace("index.htm", "overview.htm"))
    wait(driver).until(EC.visibility_of_element_located((By.NAME, "username")))
    assert "Accounts Overview" not in driver.title
