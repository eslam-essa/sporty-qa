# Bug Reports — Single Bet Placement

**Application:** https://qae-assignment-tau.vercel.app/?user-id=candidate-p3Kf8sYn2X
**Tester:** Eslam Essa
**Execution Date:** 2026-05-05
**Scenarios Executed:** TC-01, TC-02, TC-03 + Exploratory checks + API validation

---

## Execution Summary

| Test Case | Title | Result |
|-----------|-------|--------|
| TC-01 | Happy Path: Successful Single Bet Placement | ❌ FAIL — BUG-001, BUG-002, BUG-003 found |
| TC-02 | Stake Boundary Validation (Min / Max / Precision) | ⚠️ PARTIAL PASS — BUG-006 found |
| TC-03 | Insufficient Balance Rejection (UI + API) | ❌ FAIL — BUG-005 found |
| Exploratory — Filters | Odds Filter Behaviour | ❌ FAIL — BUG-004, BUG-007 found |
| Exploratory — Error Modal | Rebet Retry Flow | ⚠️ BUG-008 found |
| API Validation | Negative Stake, Malformed JSON, Method Enforcement | ❌ FAIL — BUG-009, BUG-010, BUG-011 found |

---

## Bug Index

| ID | Title | Severity | Area |
|----|-------|----------|------|
| BUG-001 | Bet receipt displays incorrect potential payout | High | UI / API |
| BUG-002 | Bet receipt displays match teams in reversed order | Medium | UI / API |
| BUG-003 | Header balance does not update after a successful bet placement | Medium | UI |
| BUG-004 | Odds filter maximum value is capped at 10 instead of 1000.00 | High | UI |
| BUG-005 | UI does not validate stake against available balance before submission | Critical | UI |
| BUG-006 | Stake input accepts three decimal places without inline error | High | UI |
| BUG-007 | Odds filter applies only to home odds; draw and away odds are ignored | High | UI |
| BUG-008 | "Rebet" in error modal does not preserve original stake or retry automatically | High | UI |
| BUG-009 | Negative stake accepted — balance credited instead of debited | Critical | API |
| BUG-010 | Malformed JSON body returns HTTP 500 instead of 400 | High | API |
| BUG-011 | GET request on POST-only endpoint returns HTTP 200 instead of 405 | Medium | API |

---

## BUG-001 — Bet Receipt Displays Incorrect Potential Payout

**Severity:** High
**Area:** UI / API (receipt data mapping)
**Found during:** TC-01 execution

### Reproduction Steps

1. Navigate to the app with a valid `user-id`.
2. Click the **Home (1)** odds button on a match — note the odds value (e.g. **2.45** for Manchester Utd vs Chelsea).
3. In the bet slip, enter a stake of **€10.00**.
4. Observe the **Potential Payout** shown in the bet slip footer — it correctly shows **€24.50** (`10.00 × 2.45`).
5. Click **Place Bet**.
6. When the success receipt modal appears, read the **Potential Payout** field.

### Expected Result

The receipt payout must equal `stake × odds`, consistent with the spec and the value shown in the bet slip before placement:

```
€10.00 × 2.45 = €24.50
```

### Actual Result

The receipt displays **€20.00** — a value that does not match any standard betting formula:

```
stake × odds        = 10.00 × 2.45 = 24.50  ✗ not shown
stake × (odds − 1)  = 10.00 × 1.45 = 14.50  ✗ not shown
receipt shows       = 20.00                  ✗ unexplained
```

The bet slip correctly showed €24.50 before placement. The error is introduced during or after the API call — pointing to the `POST /api/place-bet` handler or the receipt data-mapping layer as the root cause.

### Business Impact

Users see a receipt payout lower than the amount they would actually receive upon winning. This undermines trust, could cause users to perceive they were given worse odds than advertised, and in a regulated environment would constitute a misrepresentation of contract terms.

---

## BUG-002 — Bet Receipt Displays Match Teams in Reversed Order

**Severity:** Medium
**Area:** UI / API (receipt data mapping)
**Found during:** TC-01 execution

### Reproduction Steps

1. Navigate to the app with a valid `user-id`.
2. On the first match card, note the team order:
   - Home (left): **Manchester Utd**
   - Away (right): **Chelsea**
   - Match label: **"Manchester Utd vs Chelsea"**
3. Click the **Home (1)** odds button, enter a stake of €10.00, and click **Place Bet**.
4. On the success receipt modal, read the **match label**.

### Expected Result

Per the spec: *"The home team is always listed first (left position), the away team second. This convention carries through to the bet receipt."*

Receipt label: **"Manchester Utd vs Chelsea"**

### Actual Result

Receipt label: **"Chelsea vs Manchester Utd"** — away team listed first, home team second.

### Business Impact

A user who placed a bet on Manchester Utd to win at home sees a receipt implying they bet on a Chelsea home match. In a live context with multiple bets placed quickly, a reversed receipt label can cause missed identification and disputed settlement. In a regulated environment this is a compliance risk.

### Evidence

```
Match list:  'manchester utd vs chelsea'
Receipt:     'chelsea vs manchester utd'
Teams appear reversed in the receipt data mapping.
```

---

## BUG-003 — Header Balance Does Not Update After a Successful Bet Placement

**Severity:** Medium
**Area:** UI
**Found during:** TC-01 execution (post-placement state check)

### Reproduction Steps

1. Navigate to the app with a valid `user-id`. Note the balance in the header (e.g. **€125.50**).
2. Select any odds button, enter a stake of **€10.00**, and click **Place Bet**.
3. Wait for the success receipt modal to appear — confirming the bet was accepted.
4. Click **Close** on the receipt modal.
5. Immediately read the balance displayed in the page header.

### Expected Result

The header balance should decrease by the staked amount immediately after the receipt is closed, without requiring a page refresh:

```
€125.50 − €10.00 = €115.50
```

The spec states: *"Balance decreases by the stake amount when a bet is placed. The balance is shared across the header and the bet slip."*

### Actual Result

The header still displays **€125.50** — the pre-placement balance. The balance only reflects the deduction after a manual page refresh (F5 / browser reload).

### Business Impact

After placing a bet, the user cannot confirm their remaining funds without refreshing the page. A user placing multiple bets in quick succession may believe they have more funds than they actually do, potentially leading to a rejected bet. This also erodes confidence in the platform's real-time data integrity.

### Evidence

```
Before placement : €125.50
Stake placed     : €10.00
Expected balance : €115.50
Actual balance   : €125.50  (no change until manual refresh)
```

---

## BUG-004 — Odds Filter Maximum Value Is Capped at 10 Instead of 1000.00

**Severity:** High
**Area:** UI
**Found during:** Exploratory session (TC-06 — Odds Filter)

### Reproduction Steps

1. Navigate to the app with a valid `user-id`.
2. Open the odds filter.
3. Attempt to enter a maximum odds value greater than **10** (e.g. `50`, `200`, or `1000`).
4. Observe the field behaviour and the value that is accepted or displayed.

### Expected Result

The odds filter should accept a maximum value up to **1000.00**, as defined in the spec:

*"Maximum odds: 1000.00"*
*"Odds filter supports min/max range (inclusive) and must reject invalid ranges with clear feedback."*

Users with interest in high-odds markets must be able to filter for those matches across the full valid range.

### Actual Result

The odds filter max input is capped at **10**. Any value above 10 is either rejected, truncated, or not accepted by the field. Matches with odds above 10 cannot be reached via the filter regardless of their validity per the spec.

### Business Impact

Users interested in high-odds matches (long shots, underdogs) cannot use the filter effectively. This is a direct functional gap against the spec — the valid odds range is 1.01–1000.00 and the filter must honour the full range. It also blocks any manual or automated testing of boundary conditions above 10.

---

## BUG-005 — UI Does Not Validate Stake Against Available Balance Before Submission

**Severity:** Critical
**Area:** UI
**Found during:** TC-03 execution

### Reproduction Steps

1. Open the app with a valid `user-id`. Note current balance (e.g. **€125.50**).
2. Select any odds outcome to open the bet slip.
3. Enter stake `125.51` (€0.01 above the available balance).
4. Click **Place Bet**.

### Expected Result

The UI immediately shows an **"Insufficient balance"** inline error below the stake input field and prevents submission. The Place Bet button should remain disabled or the error shown on blur — before any API call is made.

The spec states: *"Stake must not exceed available balance — UI + API — Show/reject as insufficient balance."*

### Actual Result

No inline UI validation occurs. The form submits, an API call is made, the API returns `HTTP 422`, and only then does the generic error modal appear ("Something went wrong"). The modal does not communicate that the cause is an insufficient balance.

### Business Impact

Users attempting to stake above their balance receive a confusing generic error modal rather than actionable feedback. This erodes trust, generates unnecessary API calls, and violates the spec requirement for independent UI-level enforcement.

---

## BUG-006 — Stake Input Accepts Three Decimal Places Without Inline Error

**Severity:** High
**Area:** UI
**Found during:** TC-02 execution

### Reproduction Steps

1. Select any odds outcome to open the bet slip.
2. Enter stake `10.999` (three decimal places) in the stake field.
3. Click **Place Bet**.

### Expected Result

The UI should either:
- (a) Prevent entry of more than 2 decimal places at input time, or
- (b) Show an inline validation error on blur/submit: *"Maximum 2 decimal places"*, and block submission.

The spec states: *"Stake precision: up to 2 decimal places — UI + API must both enforce."*

### Actual Result

The value `10.999` is accepted by the input field with no inline error. The form submits and an API call is made. The API returns `HTTP 422`, which surfaces as the generic error modal — no precision-specific message is shown.

### Business Impact

Users who enter precise stake amounts (e.g. copy-pasted from a calculator) receive a confusing generic error modal instead of a clear "max 2 decimal places" message. This increases support burden and violates the spec requirement for UI-level enforcement.

---

## BUG-007 — Odds Filter Applies Only to Home Odds; Draw and Away Odds Are Ignored

**Severity:** High
**Area:** UI
**Found during:** Exploratory session (TC-06 — Odds Filter)

### Reproduction Steps

1. Navigate to the app with a valid `user-id`.
2. Identify a match where home odds fall **outside** the filter range, but draw or away odds fall **inside** it. For example, a match with home odds `1.30`, draw odds `3.50`, away odds `6.00`.
3. Open the odds filter and set the range to `3.00–7.00`.
4. Apply the filter and observe which matches are shown or hidden.

### Expected Result

The match should remain visible because its draw odds (`3.50`) and away odds (`6.00`) fall within the `3.00–7.00` range. A match should be shown if **any** of its three odds values (home, draw, or away) satisfies the filter condition.

### Actual Result

The match is hidden because its **home odds** (`1.30`) fall outside the filter range. The filter evaluates only the home odds column and ignores draw and away odds entirely.

### Business Impact

Users filtering for value in draw or away markets will see an incomplete and incorrect match list, missing valid betting opportunities. This is a functional defect that directly affects the core browse-and-bet workflow. The spec requires the filter to apply across all odds — not a single column — and this omission breaks the intended UX for a significant portion of bet types.

---

## BUG-008 — "Rebet" in Error Modal Does Not Preserve Original Stake or Retry Automatically

**Severity:** High
**Area:** UI
**Found during:** Exploratory session (Error Modal flow)

### Reproduction Steps

1. Select an odds outcome, enter a stake of **€50.00**, and click **Place Bet**.
2. Trigger a placement error (e.g., force a `409 — bet already in progress` via a concurrent request, or intercept and return a `500` via DevTools).
3. Wait for the error modal to appear.
4. Click **Rebet**.

### Expected Result

The modal closes and placement is **automatically retried** with the same selection and stake (€50.00). No manual re-entry should be required.

The spec states: *"Rebet (primary): on click it closes the modal and retries placement."*

### Actual Result

The modal closes, but the stake field is **reset to empty**. The selection remains, but the user must re-enter their stake before any placement is attempted. No automatic retry occurs.

### Business Impact

The Rebet action is the primary recovery path after a failed bet. Requiring the user to re-enter their stake adds friction and risks abandonment of the flow, resulting in lost revenue. A "retry" that clears state is not a retry — it contradicts the spec and breaks user expectation in a high-stress moment.

---

## BUG-009 — Negative Stake Accepted; Balance Credited Instead of Debited

**Severity:** Critical
**Area:** API
**Found during:** API validation session

### Reproduction Steps

1. Authenticate with a valid `x-user-id` header.
2. Fetch a valid match ID from `GET /api/matches`.
3. Send `POST /api/place-bet` with the following body:
   ```json
   { "matchId": "<valid_id>", "selection": "HOME", "stake": -5.00 }
   ```
4. Observe the HTTP response status and the returned balance.

### Expected Result

`HTTP 422` — stake is rejected as below the minimum of €1.00 (positive values only).

### Actual Result

`HTTP 200` — response contains a negative payout (e.g. `-12.25`) and the user's balance is **increased** rather than decreased.

### Business Impact

Any user or automated script submitting a negative stake gains free balance credits without risking funds. This bypasses all financial controls and constitutes a direct monetary loss to the platform on every exploitation.

### Evidence

Confirmed via direct API call. Response body observed:
```json
{ "payout": -12.25, "balance": <value higher than before request> }
```

---

## BUG-010 — Malformed JSON Body Returns HTTP 500 Instead of 400

**Severity:** High
**Area:** API
**Found during:** API validation session

### Reproduction Steps

1. Authenticate with a valid `x-user-id` header.
2. Send `POST /api/place-bet` with a plain string body (not a JSON object):
   ```
   Content-Type: application/json
   Body: not-json
   ```
3. Observe the HTTP response status.

### Expected Result

`HTTP 400 Bad Request` with a clear message indicating the request body is malformed.

The spec states: *"Request body must be valid JSON object — API — Reject malformed/non-object payloads."*

### Actual Result

`HTTP 500 Internal Server Error` — an unhandled server exception is returned to the client.

### Business Impact

An unhandled 500 on a bad client request leaks internal server implementation details, is a security concern (information disclosure), and indicates the server is not defensively handling input. The server must never crash on a bad client request.

---

## BUG-011 — GET Request on POST-Only Endpoint Returns HTTP 200 Instead of 405

**Severity:** Medium
**Area:** API
**Found during:** API validation session

### Reproduction Steps

1. Authenticate with a valid `x-user-id` header.
2. Send `GET /api/place-bet` (wrong HTTP method).
3. Observe the HTTP response status and body.

### Expected Result

`HTTP 405 Method Not Allowed` with an `Allow: POST` header indicating the supported method.

The spec states: *"Unsupported HTTP method — API — Return method-not-allowed response."*

### Actual Result

`HTTP 200` with an empty JSON body `{}`. The endpoint does not enforce HTTP method restrictions.

### Business Impact

Failure to enforce HTTP method restrictions violates REST API standards, misleads API consumers into believing a GET call succeeded, and obscures the API contract for frontend developers and third-party clients.

---

## Exploratory Testing Notes

The following quick checks were performed in addition to the three main scenarios:

| Area | Observation |
|------|-------------|
| Stake input — non-numeric entry (`abc`) | Correctly rejected; Place Bet remains disabled ✅ |
| Stake input — zero value (`0`) | Correctly blocked with minimum stake message ✅ |
| Stake input — below minimum (`0.99`) | UI correctly shows "Minimum stake is €1.00" ✅ |
| Stake input — above maximum (`100.01`) | UI correctly shows "Maximum stake is €100.00" ✅ |
| Multiple rapid odds clicks (same match) | Selection toggles correctly; only one active at a time ✅ |
| Multiple selections across different matches | Each new click correctly replaces the previous selection ✅ |
| Remove All and per-selection × button | Both correctly clear the bet slip and reset the stake field ✅ |
| Odds filter — invalid range (min > max) | UI correctly shows an inline error and does not apply the filter ✅ |
| Date filter — single valid day | Correctly narrows the match list to that day ✅ |
| Receipt modal — field presence | Bet ID, match, stake, odds, payout, timestamp all present (values contain defects — see BUG-001, BUG-002) ⚠️ |
| Post-receipt bet slip state | Slip correctly clears after closing the receipt modal ✅ |
| `GET /api/balance` | Returns correct balance and currency ✅ |
| `POST /api/reset-balance` | Resets balance correctly; response is consistent with persisted state ✅ |
