"""Shared test configuration. Override with environment variables.

Run ParaBank locally first, e.g.:
    docker run -d -p 8080:8080 parasoft/parabank
and then:  export PARABANK_URL=http://localhost:8080/parabank
"""
import os

BASE_URL = os.environ.get("PARABANK_URL", "http://localhost:8080/parabank").rstrip("/")
UI_URL = f"{BASE_URL}/index.htm"
API_URL = f"{BASE_URL}/services/bank"
USERNAME = os.environ.get("PARABANK_USER", "john")
PASSWORD = os.environ.get("PARABANK_PASS", "demo")
