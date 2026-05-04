"""
================================================================================
API TEST SUITE — STAKE VALIDATION BUSINESS RULES
Endpoint : POST /api/place-bet
Platform : Sporty Betting Platform
File     : test_api_stake_validation.py
Framework: pytest 8.2.0 · Python 3.13
Author   : QA Automation Engineer
Version  : v1.0 — May 2025
================================================================================

WHY THIS TEST WAS CHOSEN FOR AUTOMATION
────────────────────────────────────────
Financial validation rules (min stake, max stake, insufficient balance, invalid
precision) are the business-critical guardrails of the betting platform. Testing
them directly at the API layer — rather than through the UI — gives faster, more
reliable feedback and ensures the backend enforces rules independently of the
frontend.

This is especially important because the spec mandates both UI AND API
enforcement. A bug at the API layer would be exploitable even if the UI is
correct. Parameterised API tests cover all boundary cases efficiently in seconds.

ENVIRONMENT SETUP & PREREQUISITES
────────────────────────────────────────
Requirements:
    - Python 3.8+  (tested on 3.13.13)
    - pip package manager
    - Internet access to https://qae-assignment-tau.vercel.app

Install dependencies:
    pip install pytest requests

Optional — HTML report:
    pip install pytest-html

Recommended project structure:
    your-project/
    ├── tests/
    │   └── test_api_stake_validation.py
    └── pytest.ini

Optional pytest.ini:
    [pytest]
    testpaths = tests
    addopts   = -v --tb=short

HOW TO RUN THE TESTS
────────────────────────────────────────
Run all tests (recommended):
    python -m pytest tests/test_api_stake_validation.py -v

NOTE: Use `python -m pytest` (not just `pytest`) to ensure the correct
Python environment is used, avoiding PATH conflicts.

Run a single test:
    python -m pytest tests/test_api_stake_validation.py::TestStakeValidation::test_valid_minimum_stake_returns_200 -v

Filter by keyword:
    python -m pytest tests/test_api_stake_validation.py -v -k "stake"
    python -m pytest tests/test_api_stake_validation.py -v -k "balance or payout"

Stop after first failure:
    python -m pytest tests/test_api_stake_validation.py -v -x

Full traceback on failure:
    python -m pytest tests/test_api_stake_validation.py -v --tb=long

Generate HTML report:
    python -m pytest tests/test_api_stake_validation.py -v --html=report.html

TEST CONFIGURATION
────────────────────────────────────────
    BASE_URL        : https://qae-assignment-tau.vercel.app
    USER_ID         : candidate-p3Kf8sYn2X
    Auth Header     : x-user-id: {USER_ID}
    Content-Type    : application/json
    Default Balance : €125.50  (reset before each test via /api/reset-balance)
    Stake Range     : €1.00 minimum — €100.00 maximum
    Precision       : Max 2 decimal places

TEST CASES OVERVIEW
────────────────────────────────────────
Total: 14 collected  |  11 PASSED  |  3 XFAIL (known bugs)

  Category              Test Name                                    Expected   Result
  ──────────────────────────────────────────────────────────────────────────────────────
  Happy Path            test_valid_minimum_stake_returns_200         HTTP 200   PASSED
  Happy Path            test_valid_maximum_stake_returns_200         HTTP 200   PASSED
  Below Minimum         test_stake_below_minimum_returns_422         HTTP 422   PASSED
  Below Minimum         test_zero_stake_returns_422                  HTTP 422   PASSED
  Below Minimum ⚠ BUG   test_negative_stake_returns_422              HTTP 422   XFAIL
  Above Maximum         test_stake_above_maximum_returns_422         HTTP 422   PASSED
  Precision             test_stake_with_three_decimal_places_returns_422  HTTP 422  PASSED
  Balance               test_stake_exceeding_balance_returns_422     HTTP 422   PASSED
  Authentication        test_missing_user_id_returns_401             HTTP 401   PASSED
  Selection             test_invalid_selection_returns_422           HTTP 422   PASSED
  Protocol    ⚠ BUG     test_malformed_json_returns_400              HTTP 400   XFAIL
  HTTP Method ⚠ BUG     test_get_method_returns_405                  HTTP 405   XFAIL
  Business Logic        test_payout_calculation_is_correct           payout=stake×odds  PASSED
  Business Logic        test_balance_is_deducted_after_successful_bet balance-=stake     PASSED

KNOWN BUGS (XFAIL)
────────────────────────────────────────
XFAIL tests document confirmed server-side bugs. They are marked with
@pytest.mark.xfail(strict=True) so they are expected to fail. If a bug is fixed,
the test flips to XPASS — alerting the team to update or remove the xfail marker.

  BUG #1 — CRITICAL: Negative Stake Accepted
    Test     : test_negative_stake_returns_422
    Severity : CRITICAL — Financial Logic Defect
    Input    : stake = -5.00
    Actual   : HTTP 200 — payout returned as -12.25 (balance CREDITED to user)
    Expected : HTTP 422 — stake must be rejected
    Impact   : An attacker can place a negative stake to receive free balance
               credits, bypassing all financial controls.

  BUG #2 — MEDIUM: Malformed JSON Returns 500
    Test     : test_malformed_json_returns_400
    Severity : MEDIUM — Unhandled Exception
    Input    : body = "not-json" (plain string, not a JSON object)
    Actual   : HTTP 500 — Internal Server Error exposed to client
    Expected : HTTP 400 — Bad Request with a clean error message
    Impact   : Exposes internal stack traces to clients, leaking server
               implementation details.

  BUG #3 — MEDIUM: GET Method Not Restricted
    Test     : test_get_method_returns_405
    Severity : MEDIUM — HTTP Compliance Violation
    Input    : GET /api/place-bet
    Actual   : HTTP 200 — empty body {} returned
    Expected : HTTP 405 — Method Not Allowed
    Impact   : Endpoint does not enforce HTTP method restrictions. REST APIs
               must reject unsupported methods with 405.

VERIFIED TEST OUTPUT
────────────────────────────────────────
Command  : python -m pytest tests/test_api_stake_validation.py -v
Platform : win32 — Python 3.13.13, pytest-8.2.0, pluggy-1.6.0
Root Dir : C:\\Users\\EslamEssa\\Downloads\\sporty-qa-clean\\sporty-qa-clean\\automation
Config   : pytest.ini

  tests/test_api_stake_validation.py::TestStakeValidation::test_valid_minimum_stake_returns_200 PASSED             [  7%]
  tests/test_api_stake_validation.py::TestStakeValidation::test_valid_maximum_stake_returns_200 PASSED             [ 14%]
  tests/test_api_stake_validation.py::TestStakeValidation::test_stake_below_minimum_returns_422 PASSED             [ 21%]
  tests/test_api_stake_validation.py::TestStakeValidation::test_zero_stake_returns_422 PASSED                      [ 28%]
  tests/test_api_stake_validation.py::TestStakeValidation::test_negative_stake_returns_422 XFAIL                   [ 35%]
  tests/test_api_stake_validation.py::TestStakeValidation::test_stake_above_maximum_returns_422 PASSED             [ 42%]
  tests/test_api_stake_validation.py::TestStakeValidation::test_stake_with_three_decimal_places_returns_422 PASSED [ 50%]
  tests/test_api_stake_validation.py::TestStakeValidation::test_stake_exceeding_balance_returns_422 PASSED         [ 57%]
  tests/test_api_stake_validation.py::TestStakeValidation::test_missing_user_id_returns_401 PASSED                 [ 64%]
  tests/test_api_stake_validation.py::TestStakeValidation::test_invalid_selection_returns_422 PASSED               [ 71%]
  tests/test_api_stake_validation.py::TestStakeValidation::test_malformed_json_returns_400 XFAIL                   [ 78%]
  tests/test_api_stake_validation.py::TestStakeValidation::test_get_method_returns_405 XFAIL                       [ 85%]
  tests/test_api_stake_validation.py::TestStakeValidation::test_payout_calculation_is_correct PASSED               [ 92%]
  tests/test_api_stake_validation.py::TestStakeValidation::test_balance_is_deducted_after_successful_bet PASSED    [100%]

  Result: 11 passed, 3 xfailed in 35.30s

NOTE ON RUNTIME
────────────────────────────────────────
The ~35 second runtime is expected. The autouse `reset` fixture calls
/api/reset-balance before each of the 11 class-scoped tests, adding one
network round-trip per test. This ensures a clean €125.50 balance state
for every test regardless of execution order.
================================================================================
"""

import pytest
import requests

BASE_URL = "https://qae-assignment-tau.vercel.app"
USER_ID = "candidate-p3Kf8sYn2X"
HEADERS = {"x-user-id": USER_ID, "Content-Type": "application/json"}


def get_first_match_id() -> str:
    """Fetch the first available match ID from the API."""
    resp = requests.get(f"{BASE_URL}/api/matches", headers=HEADERS)
    resp.raise_for_status()
    matches = resp.json()
    assert matches, "No matches returned by /api/matches"
    return matches[0]["id"]


class TestStakeValidation:

    @pytest.fixture(autouse=True)
    def reset(self):
        """
        Reset balance before each test.

        Calls /api/reset-balance to restore the default €125.50 balance,
        ensuring every test starts from a known, clean financial state
        regardless of the order in which tests are executed.
        """
        requests.post(f"{BASE_URL}/api/reset-balance", headers=HEADERS)

    @pytest.fixture(scope="class")
    def match_id(self):
        """
        Fetch and cache a valid match ID for the entire test class.

        Scoped to 'class' so only one API call is made to /api/matches
        for all tests, reducing unnecessary network overhead.
        """
        return get_first_match_id()

    def _place_bet(self, match_id, stake, selection="HOME"):
        """
        Helper: POST /api/place-bet with given parameters.

        Args:
            match_id  : A valid match ID from /api/matches.
            stake     : Numeric stake amount in euros (e.g. 10.00).
            selection : Bet outcome — one of HOME | DRAW | AWAY (default: HOME).

        Returns:
            requests.Response object for assertion in the calling test.
        """
        return requests.post(
            f"{BASE_URL}/api/place-bet",
            json={"matchId": match_id, "selection": selection, "stake": stake},
            headers=HEADERS,
        )

    # ── HAPPY PATH ────────────────────────────────────────────────────────────

    def test_valid_minimum_stake_returns_200(self, match_id):
        """
        Stake at exactly the minimum (€1.00) must be accepted.

        Boundary: lower-inclusive edge of valid stake range.
        Verifies the response contains the correct stake value and a payout field.
        """
        resp = self._place_bet(match_id, stake=1.00)
        assert resp.status_code == 200, (
            f"Expected 200 for minimum valid stake €1.00, got {resp.status_code}: {resp.text}"
        )
        data = resp.json()
        assert data["stake"] == 1.00
        assert "payout" in data

    def test_valid_maximum_stake_returns_200(self, match_id):
        """
        Stake at exactly the maximum (€100.00) must be accepted.

        Boundary: upper-inclusive edge of valid stake range.
        """
        resp = self._place_bet(match_id, stake=100.00)
        assert resp.status_code == 200, (
            f"Expected 200 for maximum valid stake €100.00, got {resp.status_code}: {resp.text}"
        )

    # ── BELOW MINIMUM ─────────────────────────────────────────────────────────

    def test_stake_below_minimum_returns_422(self, match_id):
        """
        Stake of €0.99 (1 cent below minimum) must be rejected.

        Boundary: one unit below the lower-inclusive edge.
        Verifies the API enforces the €1.00 minimum at the server layer.
        """
        resp = self._place_bet(match_id, stake=0.99)
        assert resp.status_code == 422, (
            f"Expected 422 for sub-minimum stake €0.99, got {resp.status_code}: {resp.text}"
        )

    def test_zero_stake_returns_422(self, match_id):
        """
        Stake of €0 must be rejected as below minimum.

        Zero is an obvious invalid value that must never be treated as a free bet.
        """
        resp = self._place_bet(match_id, stake=0)
        assert resp.status_code == 422, (
            f"Expected 422 for zero stake, got {resp.status_code}: {resp.text}"
        )

    @pytest.mark.xfail(
        strict=True,
        reason=(
            "BUG: API accepts negative stake (-5.00) and returns 200 with payout of -12.25, "
            "effectively crediting the balance instead of debiting it. "
            "Server must reject any stake < €1.00 with 422. Financial logic defect."
        ),
    )
    def test_negative_stake_returns_422(self, match_id):
        """
        Negative stake must be rejected with HTTP 422.

        BUG CONFIRMED: The server currently accepts stake=-5.00 and returns
        HTTP 200 with a negative payout (-12.25), which credits the user's
        balance instead of debiting it. This is a critical financial defect.

        Expected : HTTP 422
        Actual   : HTTP 200, payout = -12.25 (balance credited)
        Severity : CRITICAL
        """
        resp = self._place_bet(match_id, stake=-5.00)
        assert resp.status_code == 422, (
            f"Expected 422 for negative stake, got {resp.status_code}: {resp.text}"
        )

    # ── ABOVE MAXIMUM ─────────────────────────────────────────────────────────

    def test_stake_above_maximum_returns_422(self, match_id):
        """
        Stake of €100.01 (1 cent above maximum) must be rejected.

        Boundary: one unit above the upper-inclusive edge.
        Verifies the API enforces the €100.00 maximum at the server layer.
        """
        resp = self._place_bet(match_id, stake=100.01)
        assert resp.status_code == 422, (
            f"Expected 422 for over-maximum stake €100.01, got {resp.status_code}: {resp.text}"
        )

    # ── PRECISION ─────────────────────────────────────────────────────────────

    def test_stake_with_three_decimal_places_returns_422(self, match_id):
        """
        Stake with 3 decimal places (e.g. €10.999) must be rejected.

        The platform only supports cent precision (2 decimal places).
        Sub-cent amounts must be rejected to avoid rounding ambiguity.
        """
        resp = self._place_bet(match_id, stake=10.999)
        assert resp.status_code == 422, (
            f"Expected 422 for stake with 3 decimal places, got {resp.status_code}: {resp.text}"
        )

    # ── INSUFFICIENT BALANCE ──────────────────────────────────────────────────

    def test_stake_exceeding_balance_returns_422(self, match_id):
        """
        Stake exceeding available balance (default €125.50) must be rejected.

        Uses €125.51 — exactly 1 cent over the default reset balance —
        to verify the server checks available funds before accepting the bet.
        """
        resp = self._place_bet(match_id, stake=125.51)
        assert resp.status_code == 422, (
            f"Expected 422 for stake exceeding balance, got {resp.status_code}: {resp.text}"
        )

    # ── AUTHENTICATION ────────────────────────────────────────────────────────

    def test_missing_user_id_returns_401(self, match_id):
        """
        Request without x-user-id header must be rejected as unauthorized.

        Verifies that authentication is enforced at the API layer and that
        unauthenticated clients cannot place bets.
        """
        resp = requests.post(
            f"{BASE_URL}/api/place-bet",
            json={"matchId": match_id, "selection": "HOME", "stake": 10.00},
            headers={"Content-Type": "application/json"},  # No x-user-id
        )
        assert resp.status_code == 401, (
            f"Expected 401 for missing x-user-id, got {resp.status_code}: {resp.text}"
        )

    # ── SELECTION VALIDATION ──────────────────────────────────────────────────

    def test_invalid_selection_returns_422(self, match_id):
        """
        Selection value other than HOME/DRAW/AWAY must be rejected.

        'WIN' is not a valid selection enum value. The API must validate
        selection against the allowed set and return 422 for any other value.
        """
        resp = self._place_bet(match_id, stake=10.00, selection="WIN")
        assert resp.status_code == 422, (
            f"Expected 422 for invalid selection 'WIN', got {resp.status_code}: {resp.text}"
        )

    # ── PROTOCOL ──────────────────────────────────────────────────────────────

    @pytest.mark.xfail(
        strict=True,
        reason=(
            "BUG: Malformed JSON body causes an unhandled server crash — returns 500 Internal "
            "Server Error instead of a clean 400 Bad Request. The server should validate the "
            "request body and return a client error, not expose an internal exception."
        ),
    )
    def test_malformed_json_returns_400(self):
        """
        Malformed (non-object) request body must return 400 Bad Request.

        BUG CONFIRMED: Sending a plain string body instead of a JSON object
        causes the server to crash and return HTTP 500, exposing internal
        exception details to the client.

        Expected : HTTP 400 Bad Request
        Actual   : HTTP 500 Internal Server Error
        Severity : MEDIUM
        """
        resp = requests.post(
            f"{BASE_URL}/api/place-bet",
            data="not-json",
            headers={"x-user-id": USER_ID, "Content-Type": "application/json"},
        )
        assert resp.status_code == 400, (
            f"Expected 400 for malformed JSON, got {resp.status_code}: {resp.text}"
        )

    @pytest.mark.xfail(
        strict=True,
        reason=(
            "BUG: GET request on the POST-only /api/place-bet endpoint returns 200 with an "
            "empty body {} instead of 405 Method Not Allowed. The endpoint does not enforce "
            "HTTP method restrictions."
        ),
    )
    def test_get_method_returns_405(self):
        """
        GET on /api/place-bet must return 405 Method Not Allowed.

        BUG CONFIRMED: The endpoint accepts GET requests and returns HTTP 200
        with an empty JSON body {}. REST APIs must reject unsupported HTTP
        methods with 405 and include an Allow header listing valid methods.

        Expected : HTTP 405 Method Not Allowed
        Actual   : HTTP 200 with empty body {}
        Severity : MEDIUM
        """
        resp = requests.get(f"{BASE_URL}/api/place-bet", headers=HEADERS)
        assert resp.status_code == 405, (
            f"Expected 405 for GET on place-bet, got {resp.status_code}: {resp.text}"
        )

    # ── PAYOUT CALCULATION ────────────────────────────────────────────────────

    def test_payout_calculation_is_correct(self, match_id):
        """
        Response payout must equal stake × odds (rounded to 2 decimal places).

        Verifies the core financial formula: payout = round(stake * odds, 2).
        The odds value is read from the response itself, so this test adapts
        to any match without hardcoding specific odds.
        """
        stake = 10.00
        resp = self._place_bet(match_id, stake=stake)
        assert resp.status_code == 200
        data = resp.json()
        expected_payout = round(stake * data["odds"], 2)
        assert data["payout"] == expected_payout, (
            f"Payout mismatch: expected {expected_payout} (stake {stake} × odds {data['odds']}), "
            f"got {data['payout']}"
        )

    # ── BALANCE DEDUCTION ─────────────────────────────────────────────────────

    def test_balance_is_deducted_after_successful_bet(self, match_id):
        """
        Balance returned in response must equal pre-bet balance minus stake.

        Fetches the current balance before placing the bet, then verifies the
        post-bet balance in the response is exactly (balance_before - stake),
        rounded to 2 decimal places.
        """
        balance_resp = requests.get(f"{BASE_URL}/api/balance", headers=HEADERS)
        balance_before = balance_resp.json()["balance"]

        stake = 20.00
        resp = self._place_bet(match_id, stake=stake)
        assert resp.status_code == 200
        data = resp.json()

        expected_balance = round(balance_before - stake, 2)
        assert data["balance"] == expected_balance, (
            f"Expected post-bet balance {expected_balance}, got {data['balance']}"
        )
