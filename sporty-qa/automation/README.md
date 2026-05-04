# Sporty QA — E2E Bet Placement Test Suite

End-to-end UI automation for the Sporty single-bet placement flow.
Built with **Python · Selenium 4 · pytest**.

---

## Table of Contents

1. [Project Structure](#project-structure)
2. [Prerequisites](#prerequisites)
3. [Installation](#installation)
4. [How to Run](#how-to-run)
5. [Terminal Output](#terminal-output)
6. [Screenshot on Failure](#screenshot-on-failure)
7. [Known Bugs](#known-bugs)
8. [Design Decisions](#design-decisions)
9. [Troubleshooting](#troubleshooting)

---

## Project Structure

```
automation/
├── pages/
│   └── bet_placement_page.py      # Page Object Models (locators + interactions)
├── tests/
│   └── test_e2e_bet_placement.py  # E2E test — happy path bet placement
├── screenshots/                   # Auto-created; failure screenshots saved here
├── conftest.py                    # pytest fixtures: WebDriver + screenshot-on-failure
├── pytest.ini                     # pytest configuration (rootdir, markers, etc.)
└── README.md                      # This file
```

---

## Prerequisites

| Requirement   | Minimum | Confirmed |
|---------------|---------|-----------|
| Python        | 3.9     | 3.13.13   |
| Google Chrome | Latest  | 124+      |
| ChromeDriver  | Matches Chrome | Auto-managed |
| pip           | Any     | —         |

---

## Installation

### 1. Clone the repository

```bash
git clone <repository-url>
cd sporty-qa-clean/automation
```

### 2. Create and activate a virtual environment

**Windows**
```bat
python -m venv .venv
.venv\Scripts\activate
```

**macOS / Linux**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install pytest selenium webdriver-manager pytest-html
```

### 4. Verify installation

```bash
python -m pytest --version
# Expected output: pytest 8.x.x
```

---

## How to Run

All commands are run from the **`automation/`** directory.

---

### Run the full test file (recommended)

```
python -m pytest tests/test_e2e_bet_placement.py -v -s
```

| Flag | Effect |
|------|--------|
| `-v` | Verbose — prints each test name and PASSED / FAILED status |
| `-s` | No capture — prints all stdout including screenshot paths |

---

### Run a single test by name

```
python -m pytest tests/test_e2e_bet_placement.py::TestHappyPathBetPlacement::test_successful_bet_reduces_balance_and_shows_receipt -v -s
```

---

### Run headless (no browser window)

**Windows**
```bat
set HEADLESS=1 && python -m pytest tests/test_e2e_bet_placement.py -v -s
```

**macOS / Linux**
```bash
HEADLESS=1 python -m pytest tests/test_e2e_bet_placement.py -v -s
```

---

### Save output to a log file

**Windows**
```bat
python -m pytest tests/test_e2e_bet_placement.py -v -s > run.log 2>&1
```

**macOS / Linux**
```bash
python -m pytest tests/test_e2e_bet_placement.py -v -s 2>&1 | tee run.log
```

---

### Generate an HTML report

```bash
python -m pytest tests/test_e2e_bet_placement.py -v -s --html=report.html --self-contained-html
```

Open `report.html` in any browser to view results with full failure details.

---

## Terminal Output

### Current state — all 3 bugs present (4 findings)

```
================================================= test session starts =================================================
platform win32 -- Python 3.13.13, pytest-8.2.0, pluggy-1.6.0
rootdir: C:\...\sporty-qa-clean\automation
configfile: pytest.ini
collected 1 item

tests/test_e2e_bet_placement.py::TestHappyPathBetPlacement::test_successful_bet_reduces_balance_and_shows_receipt
DevTools listening on ws://127.0.0.1:58232/devtools/browser/f82b252b-...
FAILED                                                                   [100%]

====================================================== FAILURES =======================================================
_________ TestHappyPathBetPlacement.test_successful_bet_reduces_balance_and_shows_receipt _________

  Failed: 4 finding(s) detected in this run:

  [1] BUG-1 [Label Order]: Receipt match label order does not match the match list.
      Match list : 'manchester utd vs chelsea'
      Receipt    : 'chelsea vs manchester utd'
      Teams appear to be reversed in the receipt.

  [2] BUG-2 [Receipt Payout]: Receipt payout should be 24.5
      (stake 10.00 × odds 2.45), but the receipt shows 20.0.

  [3] Payout inconsistency: The bet slip displayed 24.5 before placement,
      but the receipt shows 20.0 after placement. The slip formula is correct;
      the defect is introduced by the placement API or receipt data mapping.

  [4] BUG-3 [Balance]: Header balance should update immediately after bet placement.
        Before placement : €120.0
        Stake placed     : €10.00
        Expected balance : €110.0
        Actual balance   : €120.0
        Balance does not update until the page is manually refreshed
        (UI reactivity defect — no live state update after placement).

  Screenshot saved: C:\...\automation\screenshots\test_successful_..._FAILED_20250504_143201.png

=============================================== short test summary info ===============================================
FAILED tests/test_e2e_bet_placement.py - Failed: 4 finding(s) detected in this run
============================================= 1 failed in 25.40s =============================================
```

---

### Target state — all bugs fixed

```
================================================= test session starts =================================================
platform win32 -- Python 3.13.13, pytest-8.2.0, pluggy-1.6.0
rootdir: C:\...\sporty-qa-clean\automation
configfile: pytest.ini
collected 1 item

tests/test_e2e_bet_placement.py::TestHappyPathBetPlacement::test_successful_bet_reduces_balance_and_shows_receipt
PASSED                                                                   [100%]

============================================= 1 passed in 18.xx s =============================================
```

---

## Screenshot on Failure

When the test fails, `conftest.py` automatically captures a full-page
screenshot of the browser at the exact moment of failure.

**How it works:**

1. The `pytest_runtest_makereport` hook stores the pass/fail result on the
   test node after the test body executes.
2. During `driver` fixture teardown, the hook result is checked.
3. If the test failed, `driver.save_screenshot()` captures the current
   browser state before the session is closed.

**File saved to:**
```
screenshots/<test_name>_FAILED_<UTC_timestamp>.png
```

**Example:**
```
screenshots/test_successful_bet_reduces_balance_and_shows_receipt_FAILED_20250504_143201.png
```

The screenshot shows exactly what was visible in the browser when the failure
occurred — invaluable for diagnosing layout issues, overlays not dismissing,
or receipt modal rendering defects without re-running the test.

---

## Known Bugs

### BUG-1 — Receipt match label displays teams in reversed order

| Field        | Detail                                                      |
|--------------|-------------------------------------------------------------|
| Match list   | Manchester Utd **vs** Chelsea  *(Home first)*               |
| Receipt      | Chelsea **vs** Manchester Utd  *(Away first — wrong)*       |
| Expected     | Receipt must preserve the same team order as the match list |
| Severity     | Medium                                                      |
| Likely cause | Receipt renderer passes teams to the display component in away-first order |

---

### BUG-2 — Receipt payout is calculated incorrectly

| Field          | Detail                                                   |
|----------------|----------------------------------------------------------|
| Correct formula | `stake × odds` = €10.00 × 2.45 = **€24.50**            |
| Receipt shows  | **€20.00**                                               |
| Severity       | High — users see an incorrect expected return            |
| Likely cause   | Backend or receipt renderer uses profit-only formula, or a different odds value |

**BUG-2 vs finding [3] — Payout inconsistency:**

| Finding | What it tells you |
|---------|-------------------|
| **BUG-2** | The receipt value is mathematically wrong (€20.00 ≠ €24.50). Calculation defect. |
| **Finding [3]** | The bet slip showed the correct €24.50 *before* placement; the receipt shows €20.00 *after*. The frontend formula is correct — the defect is introduced during the API call or receipt rendering. |

---

### BUG-3 — Header balance does not update after placement

| Field        | Detail                                                   |
|--------------|----------------------------------------------------------|
| Expected     | Balance deducted immediately: €120.00 → €110.00         |
| Actual       | Balance stays at €120.00 until page is manually refreshed |
| Severity     | Medium — user cannot confirm deduction without refreshing |
| Likely cause | Header balance is static server-side state; no WebSocket or polling mechanism updates it after a client-side bet submission |

---

## Design Decisions

### Page Object Model (POM)

All locators and browser interactions live in `pages/bet_placement_page.py`.
Tests call human-readable methods like `match_page.click_first_home_odds()`.
Benefits:
- A CSS class rename in the app requires **one change in one file**.
- Tests read like specifications, not WebDriver scripts.
- Interaction quirks (React events, JS overlay dismissal) are solved once and
  invisible to test authors.

---

### Soft assertions via `failures` list

Standard `assert` stops at the first failure. Using a list collector and a
single `pytest.fail()` at the end means **all bugs are reported in one run**.

```python
failures = []

if condition_fails:
    failures.append("BUG-N: description")   # collect, do not stop

if failures:
    pytest.fail("\n".join(failures))         # raise once with everything
```

Without this pattern, fixing BUG-1 would reveal BUG-2, fixing BUG-2 would
reveal BUG-3 — three separate fix cycles instead of one.

---

### Hard vs soft assertions

| Check | Type | Reason |
|-------|------|--------|
| Odds buttons present in DOM | Hard | No odds → entire flow is blocked |
| Odds value > 1.0 | Hard | Invalid odds → payout math is meaningless |
| Receipt modal appears | Hard | No modal → no fields to validate |
| All receipt fields non-empty | Hard | Missing fields → cannot validate values |
| Label order | Soft | A wrong label does not stop other checks |
| Payout formula | Soft | A wrong payout does not stop balance check |
| Header balance | Soft | Can be checked after receipt is closed |

---

### JS for React controlled inputs

The stake field is a controlled React component. Selenium `.send_keys()`
updates the raw DOM attribute but does not fire React's `onChange`. We use:

```javascript
// Set value via native HTMLInputElement descriptor
var setter = Object.getOwnPropertyDescriptor(
    HTMLInputElement.prototype, 'value'
).set;
setter.call(input, "10.00");

// Fire synthetic events so React's onChange triggers
input.dispatchEvent(new Event('input',  { bubbles: true }));
input.dispatchEvent(new Event('change', { bubbles: true }));
```

---

### JS for overlay dismissal

The date-filter calendar opens on every page load and intercepts Selenium
clicks. JS `.click()` bypasses both React's synthetic event layer and CSS
`pointer-events: none`, making it reliable for dismissing overlays.

---

## Troubleshooting

### `SessionNotCreatedException` — ChromeDriver version mismatch

```
Message: session not created: This version of ChromeDriver only supports Chrome version XX
```

**Fix:** update `webdriver-manager` to auto-resolve the correct version:

```bash
pip install --upgrade webdriver-manager
```

Or download the matching ChromeDriver from https://chromedriver.chromium.org/downloads
and place it on your system `PATH`.

---

### `RuntimeError: Could not locate the first match label`

The calendar overlay was not dismissed before `get_first_match_label()` ran.

Check:
1. The CSS classes `ghostBtn` and `dateFilterTab` have not been renamed in the app.
2. `_close_overlays()` is not throwing silently.
3. Add a screenshot at the start of the test to confirm the overlay state.

---

### `TimeoutException` waiting for receipt modal

The receipt did not appear within 15 seconds. Possible causes:

1. The placement API call timed out or returned an error (check for ErrorModal).
2. Network latency in CI — increase the `WebDriverWait` timeout in
   `SuccessReceiptModal.__init__` from 15 to 30 seconds.
3. The browser session crashed — check the ChromeDriver log.

---

### Tests pass locally but fail in CI

1. **Headless rendering differences** — add `--window-size=1920,1080` to Chrome
   options in `conftest.py` (already included by default).
2. **Slow CI network** — increase all `WebDriverWait` timeouts by 2×.
3. **ChromeDriver not on PATH** — ensure the CI pipeline installs ChromeDriver
   or that `webdriver-manager` is in `requirements.txt`.
4. **No display in CI** — set `HEADLESS=1` environment variable.
