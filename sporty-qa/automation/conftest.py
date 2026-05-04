"""
conftest.py
===========
Shared pytest fixtures for the Sporty QA automation suite.

Fixtures
--------
api_session     — Reusable requests.Session with x-user-id auth header.
                  Used by API tests (Part B) and the reset_balance fixture.

reset_balance   — Resets the user's balance to its starting value via the
                  API before every test (autouse=True). Guarantees a clean
                  financial state regardless of test order.

driver          — Chrome WebDriver session per test. Headless, 1440x900.
                  Navigates to the app URL on setup, quits on teardown.
                  Saves a screenshot to screenshots/ if the test failed.

Hook
----
pytest_runtest_makereport — stores the call-phase pass/fail result on the
                            test node so the driver fixture can read it
                            during teardown for screenshot-on-failure.
"""

import os
from datetime import datetime, timezone

import pytest
import requests
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

BASE_URL    = "https://qae-assignment-tau.vercel.app"
USER_ID     = "candidate-p3Kf8sYn2X"
APP_URL     = f"{BASE_URL}/?user-id={USER_ID}"
API_HEADERS = {"x-user-id": USER_ID, "Content-Type": "application/json"}

SCREENSHOT_DIR = "screenshots"


# ---------------------------------------------------------------------------
# API fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def api_session():
    """
    Reusable requests.Session with the required x-user-id auth header.

    Session-scoped so a single HTTP connection pool is shared across all
    tests in a run. Used directly by API tests and by reset_balance.
    """
    session = requests.Session()
    session.headers.update(API_HEADERS)
    yield session
    session.close()


@pytest.fixture(autouse=True)
def reset_balance(api_session):
    """
    Reset the user's balance to its starting value before every test.

    autouse=True means this runs automatically for every test without
    needing to be declared as a parameter. This prevents a failed or
    partially-run test from leaving a reduced balance that causes the
    next test to behave differently (e.g. BUG-3 balance check would
    show the wrong starting value if balance was already deducted).
    """
    api_session.post(f"{BASE_URL}/api/reset-balance")
    yield


# ---------------------------------------------------------------------------
# Browser fixture
# ---------------------------------------------------------------------------

@pytest.fixture(scope="function")
def driver(request):
    """
    Chrome WebDriver session for a single test.

    Setup    — launch headless Chrome, navigate to the app URL.
    Yield    — hand the driver to the test.
    Teardown — save a screenshot if the test failed, then quit.

    Screenshots are saved to:
        screenshots/<test_name>_FAILED_<UTC_timestamp>.png
    """
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1440,900")

    drv = webdriver.Chrome(options=options)
    drv.implicitly_wait(8)
    drv.get(APP_URL)

    yield drv

    # ------------------------------------------------------------------
    # Teardown: screenshot on failure, then quit
    # ------------------------------------------------------------------
    test_failed = (
        getattr(request.node, "rep_call", None) is not None
        and request.node.rep_call.failed
    )

    if test_failed:
        os.makedirs(SCREENSHOT_DIR, exist_ok=True)
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        filename  = f"{SCREENSHOT_DIR}/{request.node.name}_FAILED_{timestamp}.png"
        try:
            drv.save_screenshot(filename)
            print(f"\n[conftest] Screenshot saved -> {os.path.abspath(filename)}")
        except Exception as exc:
            print(f"\n[conftest] Screenshot capture failed: {exc}")

    drv.quit()


# ---------------------------------------------------------------------------
# Hook — store test result for screenshot-on-failure
# ---------------------------------------------------------------------------

@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """
    Attach the call-phase pass/fail result to the test node.

    The driver fixture reads request.node.rep_call.failed in teardown
    to decide whether to save a screenshot. This hook makes that possible
    by storing the result of each test phase on the node object.
    """
    outcome = yield
    setattr(item, f"rep_{outcome.get_result().when}", outcome.get_result())
