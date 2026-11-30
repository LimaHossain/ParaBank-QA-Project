# ParaBank QA Project

This is my software quality assurance project for the course. I tested **ParaBank**, a demo online-banking app from Parasoft, at five levels: unit, API, integration, browser (Selenium and Playwright) and non-functional (accessibility and performance).

- **App:** ParaBank, https://github.com/parasoft/parabank
- **Version tested:** commit `bd7c9e83a1d1870bcde4d3acf6aa27003ff3ebe8`
- **Tools:** Python, pytest, requests, Selenium, Playwright, axe-core

## What you need

- Python 3.10 or newer
- Google Chrome
- Docker (the easiest way to run ParaBank)

## Step 1: Start ParaBank

I ran it locally in Docker, so no public website is touched:

```bash
docker run -d --name parabank -p 8080:8080 parasoft/parabank
```

Give it a minute, then open http://localhost:8080/parabank to check it loads. The test user is `john` / `demo`. This is ParaBank's public demo account, so there are no real credentials anywhere in this project.

If ParaBank runs on a different port on your machine, tell the tests where it is:

```bash
# macOS / Linux
export PARABANK_URL=http://localhost:8081/parabank

# Windows PowerShell
$env:PARABANK_URL = "http://localhost:8081/parabank"
```

## Step 2: Install the test tools

```bash
python -m venv .venv

# macOS / Linux
source .venv/bin/activate
# Windows PowerShell
.venv\Scripts\Activate.ps1

pip install -r requirements.txt
python -m playwright install chromium
```

Selenium uses your installed Chrome. It downloads the matching driver on its own when you're online.

## Step 3: Run the tests

Each suite can be run on its own:

```bash
pytest tests/unit --cov=src --cov-report=term-missing -v
pytest tests/api -v
pytest tests/integration -v
pytest tests/selenium -v
pytest tests/playwright -v
pytest non_functional -v
```

To run everything and save a results file for the report:

```bash
pytest --junitxml=test-results/results.xml -v
```

A few things worth knowing:

- The unit tests don't need ParaBank, so they're a good first check that your setup works.
- If ParaBank isn't running, the other suites **skip** with a message saying so. A skipped test is not a passed test.
- The tests move small amounts of money between John's accounts, so balances change as you run them. The tests compare before and after, never fixed amounts, so repeat runs are fine. To start fresh, run `docker restart parabank`.

## What's in the project

| Folder / file | What it holds |
|---|---|
| `src/banking.py` | The business logic that the unit tests cover (transfer checks, bill totals) |
| `tests/unit` | 23 unit tests, including edge cases, bad inputs and mocks |
| `tests/api` | 13 tests of ParaBank's REST service: login, accounts, transfer, deposit, transactions |
| `tests/integration` | 5 tests that check the pieces work together, such as a transfer showing up in both balances and the transaction history |
| `tests/selenium` | 7 browser scenarios, including two multi-step workflows |
| `tests/playwright` | The same 7 scenarios in Playwright |
| `non_functional/` | Accessibility (axe-core scan, keyboard tab order) and performance (page load, API response time) checks |
| `test-plan.md`, `TestPlan.pdf` | The test plan |
| `defect-register.xlsx` | Defects I found, with severity, priority and evidence |
| `test-results/`, `evidence/` | Output from my test runs, plus screenshots |

## Good to know

- **Where the tests come from.** I took the endpoints and page element IDs from ParaBank's source code, so the tests don't rely on guesswork. For example, login is `GET /services/bank/login/{user}/{pass}`, and the API returns JSON only when the request sends `Accept: application/json`.
- **Error codes are an assumption.** ParaBank has no written spec for its error responses. For bad requests the API tests only expect a failure status (400 or above) and no change to the data.
- **One test is meant to fail.** `test_nfr01_axe_scan_login_page` fails because the ParaBank login page has real critical accessibility problems (missing labels and image alt text). It's recorded as a defect, not a mistake in the test.
- **Limits of the results.** The accessibility scan covers only the login page, and automated tools catch just part of the accessibility issues. The speed checks are a handful of requests on one machine, not a load test. A high pass rate shows the checked behaviour works, not that the app is free of defects.
- **Please don't point these tests at the public Parasoft demo site.** It's shared and not meant for automated testing.
