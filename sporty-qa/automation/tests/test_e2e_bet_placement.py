"""
E2E UI Test: Successful Single Bet Placement (Happy Path)

Why this test was chosen for automation:
    This is the most critical user journey in the application — placing a valid bet
    end-to-end. A regression here means the product cannot generate revenue. It also
    exercises the widest surface area in a single flow: match list rendering, bet slip
    population, stake input, loading state, balance deduction, and the receipt modal.
    Automating this gives maximum risk coverage per test investment and provides a
    fast regression signal on every deployment.

Known bugs surfaced by this suite (all confirmed in the application):
    BUG-1 | Receipt match label order is reversed vs. the match list.
             e.g. match list shows "Manchester Utd vs Chelsea" but receipt
             shows "Chelsea vs Manchester Utd".

    BUG-2 | Potential payout in the receipt is calculated incorrectly.
             Expected formula: payout = stake × odds (e.g. €10.00 × 2.45 = €24.50).
             Receipt shows a different value (e.g. €20.00).

    BUG-3 | Header balance does not update after a successful bet placement.
             User sees stale balance until the page is manually refreshed.
             UI reactivity defect.
"""

import time

import pytest
from pages.bet_placement_page import MatchListPage, BetSlip, SuccessReceiptModal


STAKE_AMOUNT = "10.00"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def extract_amount(text: str) -> float:
    """
    Parse a monetary string like '€115.50', 'Balance: €115.50', or '25.00'
    into a plain float.  Strips currency symbols, commas, and leading labels.
    """
    cleaned = text.replace("€", "").replace(",", "").strip()
    for token in cleaned.split():
        try:
            return float(token)
        except ValueError:
            continue
    return float(cleaned)


def normalise_match_label(label: str) -> str:
    """
    Return a canonical lower-case, whitespace-collapsed match label so that
    trivial formatting differences (extra spaces, capitalisation) do not cause
    false failures.  Team order is intentionally preserved — reversals ARE a bug.

    Example: "  Manchester Utd  vs  Chelsea  " -> "manchester utd vs chelsea"
    """
    return " ".join(label.lower().split())


# ---------------------------------------------------------------------------
# Test class
# ---------------------------------------------------------------------------

class TestHappyPathBetPlacement:

    def test_successful_bet_reduces_balance_and_shows_receipt(self, driver):
        """
        Full E2E happy path: select an outcome, enter a valid stake, place the bet,
        verify loading state, then verify ALL receipt contents and balance update.

        This test uses a soft-assertion pattern: all failures are collected
        throughout the flow and reported together at the end. This ensures every
        bug is visible in a single run rather than stopping at the first failure.

        Known bugs detected by this test
        ---------------------------------
        BUG-1 | Receipt match label is reversed vs. match list.
        BUG-2 | Receipt payout does not equal stake x odds.
        BUG-3 | Header balance does not update after placement.
        """
        match_page = MatchListPage(driver)
        bet_slip = BetSlip(driver)
        receipt = SuccessReceiptModal(driver)

        # Collects every assertion failure; reported together at the end.
        failures = []

        # ------------------------------------------------------------------
        # Step 1: Open the app and capture balance before betting
        # ------------------------------------------------------------------
        match_page.open()
        balance_before = extract_amount(match_page.get_header_balance())

        # ------------------------------------------------------------------
        # Step 2: Capture the match label AS SHOWN in the match list.
        #         Used later to detect BUG-1 (reversed receipt label).
        # ------------------------------------------------------------------
        match_label_in_list = normalise_match_label(
            match_page.get_first_match_label()
        )

        # ------------------------------------------------------------------
        # Step 3: Select the Home odds on the first match
        # ------------------------------------------------------------------
        match_page.click_first_home_odds()

        # ------------------------------------------------------------------
        # Step 4: Capture the odds value from the bet slip.
        #         Used later to detect BUG-2 (incorrect payout formula).
        # ------------------------------------------------------------------
        odds_text = bet_slip.get_selected_odds_value()
        odds = extract_amount(odds_text)
        assert odds > 1.0, (
            f"Odds must be greater than 1.0 to be a valid bet, got: {odds}"
        )

        # ------------------------------------------------------------------
        # Step 5: Enter a valid stake
        # ------------------------------------------------------------------
        bet_slip.enter_stake(STAKE_AMOUNT)

        # ------------------------------------------------------------------
        # Step 6: Capture and verify the bet slip payout before placement.
        # ------------------------------------------------------------------
        slip_payout_text = bet_slip.get_potential_payout_text()
        assert slip_payout_text, "Potential payout should be shown in the bet slip"
        slip_payout = extract_amount(slip_payout_text)

        expected_payout = round(float(STAKE_AMOUNT) * odds, 2)
        if slip_payout != expected_payout:
            failures.append(
                f"BUG-2 [Bet Slip]: Slip payout should be {expected_payout} "
                f"(stake {STAKE_AMOUNT} x odds {odds}), but slip shows {slip_payout}"
            )

        # ------------------------------------------------------------------
        # Step 7: Place the bet and verify the loading state appears
        # ------------------------------------------------------------------
        bet_slip.click_place_bet()
        bet_slip.wait_for_placing_state()

        # ------------------------------------------------------------------
        # Step 8: Wait for success receipt modal
        # ------------------------------------------------------------------
        receipt.wait_for_receipt()

        # ------------------------------------------------------------------
        # Step 9: Verify receipt fields are present (hard assertions —
        #         if any field is missing the receipt is fundamentally broken
        #         and we cannot validate its values, so we fail immediately).
        # ------------------------------------------------------------------
        assert receipt.get_bet_id(),      "Receipt must display a Bet ID"
        assert receipt.get_stake(),       "Receipt must display the stake"
        assert receipt.get_odds(),        "Receipt must display the odds at placement"
        assert receipt.get_payout(),      "Receipt must display the potential payout"
        assert receipt.get_timestamp(),   "Receipt must display a placement timestamp"
        assert receipt.get_match_label(), "Receipt must display the match label"

        # ------------------------------------------------------------------
        # Step 10: BUG-1 — Receipt match label must preserve team order.
        # ------------------------------------------------------------------
        receipt_match_label = normalise_match_label(receipt.get_match_label())
        if receipt_match_label != match_label_in_list:
            failures.append(
                f"BUG-1 [Label Order]: Receipt match label order does not match "
                f"the match list.\n"
                f"  Match list : '{match_label_in_list}'\n"
                f"  Receipt    : '{receipt_match_label}'\n"
                f"  Teams appear to be reversed in the receipt."
            )

        # ------------------------------------------------------------------
        # Step 11: Verify receipt stake equals the entered amount.
        # ------------------------------------------------------------------
        receipt_stake = extract_amount(receipt.get_stake())
        if receipt_stake != float(STAKE_AMOUNT):
            failures.append(
                f"Receipt stake should be {STAKE_AMOUNT}, "
                f"but receipt shows {receipt_stake}"
            )

        # ------------------------------------------------------------------
        # Step 12: BUG-2 — Receipt payout must equal stake x odds.
        # ------------------------------------------------------------------
        receipt_payout = extract_amount(receipt.get_payout())
        if receipt_payout != expected_payout:
            failures.append(
                f"BUG-2 [Receipt Payout]: Receipt payout should be {expected_payout} "
                f"(stake {STAKE_AMOUNT} x odds {odds}), "
                f"but receipt shows {receipt_payout}"
            )

        # ------------------------------------------------------------------
        # Step 13: Verify receipt payout is consistent with the bet slip.
        # ------------------------------------------------------------------
        if receipt_payout != slip_payout:
            failures.append(
                f"Payout inconsistency: Receipt shows {receipt_payout} but "
                f"bet slip showed {slip_payout} before placement."
            )

        # ------------------------------------------------------------------
        # Step 14: Close the receipt
        # ------------------------------------------------------------------
        receipt.close()

        # ------------------------------------------------------------------
        # Step 15: Verify no active selection remains after closing receipt
        # ------------------------------------------------------------------
        time.sleep(0.5)
        place_bet_buttons = driver.find_elements(*BetSlip.PLACE_BET_BUTTON)
        for btn in place_bet_buttons:
            if btn.is_enabled() and btn.is_displayed():
                failures.append(
                    "No active selection should remain after closing the receipt "
                    "but Place Bet button is still visible and enabled."
                )
                break

        # ------------------------------------------------------------------
        # Step 16: BUG-3 — Header balance must reflect deduction immediately.
        # ------------------------------------------------------------------
        balance_after = extract_amount(match_page.get_header_balance())
        expected_balance = round(balance_before - float(STAKE_AMOUNT), 2)
        if balance_after != expected_balance:
            failures.append(
                f"BUG-3 [Balance]: Header should show {expected_balance} after "
                f"staking {STAKE_AMOUNT}, but still shows {balance_after}. "
                f"Balance does not update until page refresh (UI reactivity defect)."
            )

        # ------------------------------------------------------------------
        # Report all collected failures together
        # ------------------------------------------------------------------
        if failures:
            bullet_list = "\n\n".join(
                f"  [{i+1}] {msg}" for i, msg in enumerate(failures)
            )
            pytest.fail(
                f"{len(failures)} bug(s) detected in this run:\n\n{bullet_list}"
            )
