# Test Plan — Single Bet Placement

**Application:** https://qae-assignment-tau.vercel.app/
**Candidate ID:** candidate-p3Kf8sYn2X
**Tester:** Eslam Essa
**Date:** 2026-05-05
**Scope:** Desktop web — Football pre-match single bets
**Out of scope:** Live betting, accumulators, mobile UX, other sports

---

## Scenario Summary

| ID | Title | Priority |
|----|-------|----------|
| TC-01 | Happy Path: Successful Single Bet Placement | Critical |
| TC-02 | Stake Boundary Validation (Min / Max / Precision) | Critical |
| TC-03 | Insufficient Balance Rejection (UI + API) | Critical |
| TC-04 | Bet Slip Selection Behaviour (Replace & Remove) | High |
| TC-05 | Error Modal Behaviour and Retry Flow | High |
| TC-06 | Odds and Date Filter Validation | Medium |

---

## TC-01 — Happy Path: Successful Single Bet Placement

**Priority:** Critical

**Risk Rationale:**
This is the core revenue-generating flow. If a valid bet cannot be placed end-to-end, the product fails its primary purpose. Any regression here has immediate business and financial impact. It is the baseline that must pass before any other scenario is meaningful.

**Pre-conditions:**
- User navigates to `https://qae-assignment-tau.vercel.app/?user-id=candidate-p3Kf8sYn2X`
- Balance is at default (€125.50)
- At least one upcoming match is listed

**Steps:**
1. Note the available balance shown in the header.
2. Select any odds button (e.g., "1" — Home win) on any listed match.
3. Verify the bet slip opens on the right panel showing the correct match name, selected outcome, and odds.
4. Enter a valid stake (e.g., `10.00`).
5. Verify the computed potential payout displayed = stake × odds (e.g., €10.00 × 2.45 = €24.50).
6. Click **Place Bet**.
7. Verify the button immediately transitions to a **Placing…** loading state.
8. Wait for the success receipt modal to appear.
9. Verify all fields on the receipt.
10. Close the receipt modal.
11. Verify the post-receipt state.

**Expected Result:**
- Receipt modal displays: Bet ID, match details (home vs away), selection (HOME/DRAW/AWAY), stake, odds at placement, potential payout, and placement timestamp.
- Balance in both the header and the bet slip is reduced by exactly the stake amount.
- Closing the receipt returns the user to the match list with no active selection in the bet slip and the stake field cleared.

---

## TC-02 — Stake Boundary Validation (Min / Max / Precision)

**Priority:** Critical

**Risk Rationale:**
Incorrect stake validation is a direct financial risk. Accepting a stake below the minimum or above the maximum violates business rules. Accepting more than 2 decimal places can cause rounding inconsistencies and audit failures. The spec requires both UI and API to enforce these rules independently — a UI-only check leaves the API exploitable by direct calls.

> **Spec note:** The validation rules table specifies the minimum stake as €1.01, while the UI error copy section quotes "Minimum stake is €1.00". This discrepancy should be raised as a spec clarification. Test steps below cover both boundary points.

**Pre-conditions:**
- User is authenticated and on the match list page.
- Any odds selection is active in the bet slip.

**Steps:**
1. Enter stake = `0.99` → attempt to place bet → observe UI response.
2. Enter stake = `0` → attempt to place bet → observe UI response.
3. Enter stake = `1.00` → attempt to place bet → observe outcome.
4. Enter stake = `1.01` → attempt to place bet → verify success.
5. Enter stake = `100.00` → attempt to place bet → verify success.
6. Enter stake = `100.01` → attempt to place bet → observe UI response.
7. Enter stake = `10.999` (3 decimal places) → attempt to place bet → observe UI response.
8. Attempt to type `abc` (non-numeric) in the stake field → observe input field behaviour.
9. Send a direct API call to `POST /api/place-bet` with `stake: 0.5` (below minimum) → verify API response.
10. Send a direct API call with `stake: 150` (above maximum) → verify API response.

**Expected Result:**
- Stake `0.99` and `0`: UI shows "Minimum stake is €1.00" (or €1.01 per spec table), placement blocked.
- Stake `100.01`: UI shows "Maximum stake is €100.00", placement blocked.
- Stake `10.999`: UI rejects input or truncates to 2 decimal places; placement blocked or corrected.
- Non-numeric input: field rejects or clears non-numeric characters.
- Stakes `€1.00`, `€1.01`, `€100.00`: bets placed successfully (subject to spec clarification on exact minimum).
- API calls with out-of-range stakes: return `422` with a clear validation error.

---

## TC-03 — Insufficient Balance Rejection (UI + API)

**Priority:** Critical

**Risk Rationale:**
Allowing a stake that exceeds the user's available balance would create a negative balance state — a critical financial integrity failure. The spec explicitly requires both UI and API layers to enforce this rule. If only the API rejects it, the user experience is degraded and the UI can mislead users into expecting success.

**Pre-conditions:**
- User is authenticated.
- Known starting balance is available (default €125.50, or confirmed via `GET /api/balance`).

**Steps:**
1. Note current balance (e.g., €125.50).
2. Select any odds button to open the bet slip.
3. Enter stake = exact balance (e.g., `125.50`) → place bet → verify outcome.
4. Reset balance via `POST /api/reset-balance`.
5. Enter stake = balance + €0.01 (e.g., `125.51`) → attempt to place bet → observe UI response.
6. Send a direct API call: `POST /api/place-bet` with a stake exceeding the current balance.

**Expected Result:**
- Stake equal to exact balance: bet placed successfully, balance reaches €0.00.
- Stake exceeding balance by €0.01: UI shows "Insufficient balance", placement blocked without reaching the API.
- API call with stake exceeding balance: returns `422` with an insufficient balance message.

---

## TC-04 — Bet Slip Selection Behaviour (Replace & Remove)

**Priority:** High

**Risk Rationale:**
The spec enforces a single active selection at a time. If selections accumulate silently, or if the remove action fails, users could place bets on unintended outcomes — a trust and UX risk. The replace behaviour is also business-critical because it determines whether a user can change their mind before confirming.

**Pre-conditions:**
- User is authenticated and on the match list page.
- Multiple matches are visible with selectable odds.

**Steps:**
1. Click "1" (Home win) odds on Match A → verify bet slip shows Match A / Home with correct odds.
2. Click "X" (Draw) odds on Match B → verify bet slip now shows Match B / Draw (Match A selection replaced).
3. Click "2" (Away win) odds on Match A → verify bet slip updates to Match A / Away.
4. Verify at no point does the bet slip show more than one active selection.
5. Click the per-selection **×** remove button → verify bet slip clears, stake field resets, and no active selection remains.
6. Select any outcome again → click **Remove All** → verify bet slip clears completely.

**Expected Result:**
- Each new odds selection replaces the previous one; only one selection is ever active at a time.
- The per-selection × button and Remove All both fully clear the bet slip.
- After clearing via either method, the stake field is also reset to empty.

---

## TC-05 — Error Modal Behaviour and Retry Flow

**Priority:** High

**Risk Rationale:**
The error modal is the safety net when placement fails. If Rebet does not correctly retry the placement, or if Close leaves stale selection state, users may be stuck or unknowingly attempt to re-place a cancelled bet. Poor error recovery erodes user trust in a financial product.

**Pre-conditions:**
- User is authenticated with sufficient balance.
- An active selection and valid stake are entered in the bet slip.

**Steps:**
1. Trigger a placement error (method options: place a bet and then immediately attempt a second placement with the same user to produce a `409 — bet already in progress` response; alternatively intercept the request via DevTools and force a `500` response).
2. Verify the error modal appears.
3. Verify the modal title reads "Something went wrong".
4. Verify the modal body explains the bet could not be processed and suggests trying again.
5. Click **Rebet** (primary action) → verify modal closes and placement is automatically retried (no manual re-entry of stake required).
6. Trigger the error modal again → click **Close** (secondary action) → verify modal closes, the current selection is cleared, and the stake field is empty.
7. Trigger the error modal again → click the top-right **×** → verify behaviour is identical to Close (selection cleared, stake cleared).

**Expected Result:**
- Error modal shows the correct title and body copy as specified.
- Rebet retries placement automatically without requiring the user to re-enter any data.
- Close and top-right × both clear the active selection and stake; the user is returned to the match list in a clean state.

---

## TC-06 — Odds and Date Filter Validation

**Priority:** Medium

**Risk Rationale:**
Invalid filter ranges that are silently accepted will display empty or incorrect match lists, confusing users. The spec mandates clear feedback for invalid ranges. While this does not directly affect money, a broken filter causes users to miss available matches — a retention and usability risk.

**Pre-conditions:**
- User is authenticated and on the match list page.
- Multiple matches across different dates are visible.

**Steps:**
1. Apply a date filter selecting a single valid day → verify only matches with a kickoff on that day are displayed.
2. Apply a date range (e.g., today to tomorrow, inclusive) → verify all matches within the range appear and those outside do not.
3. Apply an odds filter with a valid range (e.g., min = `1.50`, max = `3.00`) → verify only matches where at least one odds value falls within the range are shown.
4. Apply an invalid odds range where min > max (e.g., min = `3.00`, max = `1.50`) → verify the UI shows a clear inline error and does not apply the filter.
5. Enter an out-of-bounds odds value (e.g., min = `0` or max = `1001`) → verify the UI rejects these with clear feedback (valid range: 1.01–1000.00).
6. Clear all filters → verify the full unfiltered match list is restored.

**Expected Result:**
- Valid date and odds filters correctly narrow the match list to matching events.
- Invalid odds range (min > max) triggers a clear inline error; the match list is not changed.
- Out-of-bounds odds values are rejected with feedback referencing the valid range (1.01–1000.00).
- Clearing all filters fully restores the original unfiltered match list.
