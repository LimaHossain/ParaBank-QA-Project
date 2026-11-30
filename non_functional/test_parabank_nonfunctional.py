"""Non-functional checks against a LOCAL ParaBank instance.

Accessibility: NFR-01 automated axe-core scan, NFR-02 keyboard tab order.
Performance:   NFR-03 page-load time (5 runs), NFR-04 API response time (10 runs).
Results are written to test-results/nfr_*.json for the report.
Limitations: an axe scan finds only a subset of WCAG issues; 5-10 sequential
requests on localhost are a latency sample, not a load test.
"""
import json
import statistics
import time
from pathlib import Path

import pytest
from axe_selenium_python import Axe
from playwright.sync_api import sync_playwright
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

from tests.config import API_URL, PASSWORD, UI_URL, USERNAME

OUT = Path(__file__).resolve().parent.parent / "test-results"
PAGE_LOAD_LIMIT_S = 3.0   # assumption: local page should load within 3 s (median)
API_LIMIT_S = 1.0         # assumption: local REST call should answer within 1 s (median)


def _save(name, data):
    OUT.mkdir(exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(data, indent=2))


@pytest.fixture
def chrome(server):
    o = Options()
    o.add_argument("--headless=new")
    o.add_argument("--no-sandbox")
    d = webdriver.Chrome(options=o)
    yield d
    d.quit()


def test_nfr01_axe_scan_login_page(chrome):
    chrome.get(UI_URL)
    axe = Axe(chrome)
    axe.inject()
    results = axe.run()
    violations = results["violations"]
    _save("nfr_axe", [{"id": v["id"], "impact": v["impact"], "help": v["help"], "nodes": len(v["nodes"])}
                      for v in violations])
    assert results["passes"], "axe did not evaluate any rules"
    critical = [v["id"] for v in violations if v["impact"] == "critical"]
    assert not critical, f"critical accessibility violations: {critical}"


def test_nfr02_keyboard_tab_order(chrome):
    chrome.get(UI_URL)
    chrome.find_element(By.NAME, "username").click()
    focused = []
    for _ in range(2):
        chrome.switch_to.active_element.send_keys(Keys.TAB)
        el = chrome.switch_to.active_element
        focused.append((el.get_attribute("name") or "", el.get_attribute("value") or ""))
    _save("nfr_tab_order", focused)
    assert focused[0][0] == "password"
    assert focused[1][1] == "Log In"


def test_nfr03_page_load_time(server):
    times = []
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        page = b.new_page()
        for _ in range(5):
            start = time.perf_counter()
            page.goto(UI_URL, wait_until="load")
            times.append(time.perf_counter() - start)
        b.close()
    med = statistics.median(times)
    _save("nfr_page_load", {"runs_s": times, "median_s": med})
    assert med < PAGE_LOAD_LIMIT_S


def test_nfr04_api_response_time(api, customer):
    times = []
    for _ in range(10):
        start = time.perf_counter()
        r = api.get(f"{API_URL}/customers/{customer['id']}/accounts", timeout=15)
        times.append(time.perf_counter() - start)
        assert r.status_code == 200
    med = statistics.median(times)
    _save("nfr_api_time", {"runs_s": times, "median_s": med})
    assert med < API_LIMIT_S
