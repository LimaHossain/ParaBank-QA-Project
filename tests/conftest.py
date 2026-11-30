import pytest
import requests

from tests.config import API_URL, BASE_URL, PASSWORD, USERNAME


def _server_up():
    try:
        return requests.get(f"{BASE_URL}/index.htm", timeout=5).status_code == 200
    except requests.RequestException:
        return False


@pytest.fixture(scope="session")
def server():
    """Skip (not silently pass) live tests when ParaBank is not running."""
    if not _server_up():
        pytest.skip(f"ParaBank not reachable at {BASE_URL}; start it and set PARABANK_URL")


@pytest.fixture(scope="session")
def api(server):
    s = requests.Session()
    s.headers["Accept"] = "application/json"
    return s


@pytest.fixture(scope="session")
def customer(api):
    r = api.get(f"{API_URL}/login/{USERNAME}/{PASSWORD}", timeout=15)
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture
def accounts(api, customer):
    r = api.get(f"{API_URL}/customers/{customer['id']}/accounts", timeout=15)
    assert r.status_code == 200
    data = r.json()
    assert len(data) >= 2, "test user needs at least two accounts"
    return data
