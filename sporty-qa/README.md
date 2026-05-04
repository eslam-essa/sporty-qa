# Sporty QA Take-Home Assignment

**Candidate:** Eslam Essa  
**Role:** Head of QA Engineer  
**Candidate ID:** candidate-p3Kf8sYn2X  
**Application Under Test:** https://qae-assignment-tau.vercel.app/

---

## Repository Structure

```
sporty-qa/
├── docs/
│   ├── test_plan.md                  # Part A — 6 prioritised test scenarios
│   ├── bug_reports.md                # Part A — Execution results & bug reports
│   └── strategy_and_recommendations.md  # Part C — Strategy, rationale, scaling recs
└── automation/
    ├── conftest.py                   # Shared Pytest fixtures (driver, api_session, reset)
    ├── pytest.ini                    # Pytest configuration
    ├── requirements.txt              # Python dependencies
    ├── pages/
    │   └── bet_placement_page.py     # Page Object Models (MatchListPage, BetSlip, Modals)
    └── tests/
        ├── test_e2e_bet_placement.py # Part B — E2E UI test: happy path bet placement
        └── test_api_stake_validation.py  # Part B — API test: stake validation rules
```

---

## Setup & Run Instructions

### Prerequisites

- Python 3.10+
- Google Chrome (latest stable)
- ChromeDriver matching your Chrome version (or use `webdriver-manager` — included in deps)

### Install

```bash
cd automation
pip install -r requirements.txt
```

### Run all tests

```bash
cd automation
pytest
```

### Run only API tests (fast, no browser required)

```bash
pytest tests/test_api_stake_validation.py
```

### Run only E2E UI tests

```bash
pytest tests/test_e2e_bet_placement.py
```

### Run with verbose output

```bash
pytest -v
```

---

## Tooling Choices

| Tool | Choice | Reason |
|------|--------|--------|
| Language | Python 3 | Required by spec |
| UI automation | Selenium 4 + Pytest | Required by spec |
| API testing | `requests` library | Required by spec; simple, no overhead |
| Browser | Chrome headless (`--headless=new`) | Latest Chrome, desktop viewport, CI-compatible |
| Page Objects | Custom POM classes | Keeps locators centralised; tests remain readable if selectors change |
| Fixtures | `conftest.py` | Balance reset is `autouse` — every test starts from a clean financial state |

No additional tooling (Poetry, Allure) was added to keep setup frictionless. If Allure reporting is desired, add `pytest-allure-adaptor` to requirements and run with `--alluredir=reports/`.

---

## Deliverables Checklist

- [x] Test plan (6 prioritised scenarios) — `docs/test_plan.md`
- [x] Execution results / bug reports — `docs/bug_reports.md`
- [x] Automation framework + 2 tests — `automation/`
- [x] Strategy and recommendations — `docs/strategy_and_recommendations.md`
