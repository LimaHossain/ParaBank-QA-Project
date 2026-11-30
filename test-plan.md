# Test Plan – ParaBank

## 1. Objectives
Evaluate the quality of ParaBank (online banking demo) through unit, API, integration, browser (Selenium and Playwright) and non-functional testing; document defects and report evidence-based metrics.

## 2. Application details
* Source: https://github.com/parasoft/parabank, commit `bd7c9e83a1d1870bcde4d3acf6aa27003ff3ebe8`.
* Run locally with `docker run -p 8080:8080 parasoft/parabank` (see README). Test user `john/demo`.
* Functional areas: (1) authentication, (2) accounts overview/details, (3) funds transfer, (4) bill payment, (5) transaction history.
* Interfaces: web UI (JSP + jQuery) and REST/SOAP services under `/parabank/services/bank`.

## 3. Scope
**In scope:** login/logout, account list and detail, transfer, deposit (API), bill-pay form validation, REST error handling, page-load and API latency, selected accessibility checks.
**Out of scope:** load/stress/security testing, SOAP endpoints, loan/registration flows, cross-browser matrix (Chrome only), public demo site.

## 4. Test strategy
| Level | Tool | Target | Planned |
|---|---|---|---|
| Unit | pytest, unittest.mock, pytest-cov | `src/banking.py` | 23 |
| API | requests + pytest | REST endpoints | 13 |
| Integration | requests + pytest (+ Playwright for UI↔API) | login/accounts/transfer/transactions | 5 |
| Browser | Selenium | 7 scenarios | 7 |
| Browser | Playwright | 7 scenarios | 7 |
| Non-functional | axe-core, Playwright timing, requests | accessibility (2), performance (2) | 4 |

API expected behaviour (no written spec for errors – stated assumptions): valid requests → HTTP 200 + JSON (with `Accept: application/json`); invalid input/unknown ids → HTTP ≥ 400 and no state change; transfer changes both balances by exactly the amount and adds transactions.
NFR thresholds (assumptions for local run): page load median < 3 s, API median < 1 s, no *critical* axe violations.

## 5. Environment
Local Docker ParaBank (HSQLDB in-memory), Python 3.10+, Chrome + chromedriver, Playwright Chromium, headless. Data reset via `cleanDB` or container restart. Tests that transfer money use small amounts between the user's own accounts.

## 6. Entry / exit criteria
Entry: app reachable, test user can log in. Exit: all planned tests executed; every failure analysed as test defect or application defect; metrics reported.

## 7. Metrics
Execution rate = executed/planned × 100; Pass rate = passed/(passed+failed) × 100. Skipped/blocked reported separately.

## 8. Risks
| Risk | Mitigation |
|---|---|
| Shared mutable demo data makes balances change between tests | tests compare before/after deltas, never absolute balances |
| Tests depend on AJAX-loaded content | explicit waits on result elements, no sleeps |
| Error codes of REST API undocumented | assert `>= 400` and state as assumption |
| axe finds only part of WCAG issues | report as limited evidence, add manual keyboard check |
| Timing on a developer laptop is noisy | repeat runs, use median, document environment |
| Page has duplicate `h1.title` elements (transfer page) | locate `#showResult .title` |

## 9. Deliverables
README, this plan, tests, `test-results/`, `evidence/`, `defect-register.xlsx`, final report, video presentation.
