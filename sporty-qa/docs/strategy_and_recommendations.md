# Strategy & Recommendations — Single Bet Placement QA

**Candidate:** Eslam Essa  
**Role:** Head of QA Engineer  
**Date:** 2026-05-01

---

## 1. Why These 2 Tests Were Chosen for Automation

### Test 1 — E2E UI: Successful Bet Placement (Happy Path)

The happy path is the highest-value automated test because it validates the full revenue-generating flow in a single scenario: match list rendering, odds selection, bet slip population, stake entry, loading state, success receipt, and balance deduction. Any regression in this chain directly prevents users from placing bets and costs revenue. Automating it gives a deployment gate — if this test fails on a CI run, the build should not go to production, regardless of anything else.

It also exercises the widest integration surface (UI → API → database → response) per test invested. Unit tests would catch each layer in isolation, but only this test catches integration failures *between* layers — a broken API response format, a mismatch between what the UI sends and what the backend expects, or a balance that updates correctly in the database but returns incorrectly in the response. These inter-layer failures are the hardest to detect manually and the most damaging in production.

### Test 2 — API: Stake Validation Business Rules

Financial validation logic is the regulatory and integrity backbone of a betting platform. Parameterised API tests on stake boundaries (min, max, precision, balance, authentication, selection) are chosen over UI tests for this layer because:

- They run in milliseconds vs seconds for UI tests, making them viable in pre-merge pipelines.
- They test the API contract independently of the frontend, ensuring backend guardrails cannot be bypassed even if the UI is patched.
- The spec explicitly mandates both UI **and** API enforcement — API tests are the only way to confirm the API layer holds its half of that contract.
- A single parameterised class covers 13 distinct validation cases with minimal code duplication.
- Financial rule failures carry direct monetary consequences — an incorrect payout calculation or a bypassed minimum stake isn't just a UX bug, it's a financial integrity failure. Isolating this layer in fast, precise API tests means regressions are caught before they ever reach a user.

---

## 2. What Was Left as Manual-Only and Why

**Exploratory / UX behaviour** — How the bet slip animates, whether error messages feel clear and reassuring to a real user, and whether the "Placing…" loading state duration feels appropriate are judgment calls that require human assessment. More importantly, automating them would produce brittle assertions tied to copy text, CSS timing, and animation states — all of which change frequently as the UI evolves. The maintenance cost of keeping those assertions current would consistently exceed the value of catching regressions in this area, making manual spot-checks during each release a more efficient approach.

**Error modal flow (Rebet / Close / × behaviours)** — Triggering a controlled 500 or 409 error in an automated E2E test requires either mocking the API (which couples tests to implementation) or a dedicated test endpoint. Without that, these tests would be flaky. The manual exploratory session already identified BUG-003 (Rebet doesn't preserve stake) in this area. Once the bug is fixed and a reliable error-triggering mechanism is available, this becomes a good automation candidate.

**Date and odds filter validation** — These are medium-priority UI interactions with straightforward happy-path behaviour. The higher risk (invalid range rejection with clear feedback) is covered well in manual TC-06. Filter failures cause inconvenience but not revenue loss — a user who can't filter still sees all matches and can still place bets. Compared to the two chosen tests which guard the financial path directly, automating filter tests is lower ROI for the first sprint and is deferred accordingly.

**Receipt field accuracy (BUG-004 area)** — Verifying that odds on the receipt exactly match pre-placement odds is currently inconsistent (BUG-004). Automating an assertion that is expected to fail is wasteful until the bug is resolved; this is tracked and will be added to the automation suite post-fix.

---

## 3. Top Recommendations if This Project Were to Scale

### Recommendation 1 — Integrate Into CI/CD With a Two-Stage Gate

As the team grows, split the test suite into two pipeline stages:

- **Pre-merge (fast gate, ~2 min):** API tests only — they run without a browser, catch the majority of business rule regressions, and give developers immediate feedback before code is merged.
- **Post-merge / pre-deploy (full suite, ~10 min):** API tests + E2E UI tests on a headless Chrome in a Docker container. This gate prevents broken UI flows from reaching production.

Without this structure, a single test suite run against every commit slows the feedback loop to the point where developers stop waiting for results and merge anyway — defeating the purpose of automated testing entirely.

Tools: GitHub Actions or GitLab CI, with Selenium running against a staging environment that mirrors production data. Use `pytest-xdist` for parallel test execution to keep the E2E stage under 5 minutes.

### Recommendation 2 — Establish a Dedicated Test Data Strategy

Currently, tests rely on resetting balance via `/api/reset-balance`. At scale this becomes a bottleneck: tests sharing state interfere with each other, and resetting between every test slows the suite. Without isolated test data, parallel test runs will corrupt shared balance state, producing false failures that erode team trust in the suite — and a suite that developers don't trust is a suite they eventually bypass.

The recommended approach is:

- Provision isolated test user accounts (one per test worker) so tests can run fully in parallel without shared state.
- Seed match data deterministically in a test environment (fixed match IDs, fixed odds) so assertions can be exact rather than relative.
- Add a test-specific API endpoint (or database seed script) for injecting specific balance states, eliminating the dependency on the production reset endpoint.

### Recommendation 3 — Clarify Ambiguous Spec Requirements Before Building More Tests

Two areas of the current spec leave room for interpretation that affects test design:

1. **Stake precision rejection behaviour**: The spec says "reject invalid precision" but does not specify whether the UI should prevent input of a third decimal place entirely, or allow it and show an error on submit. This ambiguity led to BUG-002 — the UI silently accepts `10.999` and only the API rejects it. A clear spec decision (prevent input vs validate on submit) will determine whether the UI test asserts on input restriction or on error message display.

2. **"Rebet" definition**: The spec says Rebet "retries placement" but does not define whether the stake value must be preserved, or whether the user must re-enter it. BUG-003 suggests the current implementation interprets this as "close the modal and re-enable the flow" rather than "automatically re-submit the exact same bet". Clarifying the intended UX prevents future re-implementation and ensures automation asserts the correct behaviour.

Establishing a lightweight spec review process — where QA reviews acceptance criteria before development starts — would prevent ambiguities from becoming bugs and reduce the bug-fix/re-test cycle. In practice, this means a 30-minute QA review of acceptance criteria tickets before they move to "Ready for Dev", flagging undefined edge cases, missing rejection behaviours, and contradictory requirements before a single line of code is written.
