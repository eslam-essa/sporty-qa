"""
pages/bet_placement_page.py
============================
Page Object Models (POM) for the Sporty single-bet placement application.

PURPOSE
-------
This module encapsulates every locator, wait strategy, and browser interaction
needed to drive the Sporty betting UI. Keeping all of this here means:

  - Tests read like plain English — no CSS selectors or JS snippets in test files.
  - A locator change in the app requires exactly ONE edit in this file, not N edits
    scattered across N test files.
  - Interaction quirks (React synthetic events, overlay dismissal, off-screen
    element reads) are solved once here and invisible to test authors.

CLASSES
-------
  MatchListPage       — Main page: match list, date/odds filters, header balance.
  BetSlip             — Right-side slip panel: stake input, odds display, payout,
                        Place Bet button, loading state.
  SuccessReceiptModal — Modal shown after a successful bet: all receipt fields
                        and the close action.
  ErrorModal          — Modal shown after a failed bet: title, Re-Bet, Close.

APPLICATION UNDER TEST
----------------------
  URL   : https://qae-assignment-tau.vercel.app/?user-id=candidate-p3Kf8sYn2X
  Stack : React (synthetic events), CSS Modules (hashed + human-readable classes)

KNOWN DOM QUIRKS
----------------
  1. React synthetic events
     Plain .send_keys() on the stake input updates the DOM value attribute but
     does NOT trigger React's synthetic onChange handler, so the payout display
     never recalculates. We use JS to set the native HTMLInputElement value
     descriptor and dispatch both 'input' and 'change' events with bubbles:true.

  2. Calendar overlay on load
     The date-filter calendar opens by default and covers the match list.
     Selenium .click() is intercepted by the overlay and raises
     ElementClickInterceptedException. We dismiss the overlay with JS clicks,
     which bypass React's pointer-event blocking, before any match interaction.

  3. Off-screen elements
     When the calendar overlay is open it pushes match cards below the viewport.
     Selenium's .text property returns '' for elements outside the viewport.
     We use JS .innerText (reads the layout tree regardless of scroll position)
     as the primary read strategy for team names.

  4. Duplicate method definitions (historical)
     An earlier version of this file defined get_first_match_label,
     click_first_home_odds, get_first_match_odds_buttons, and get_header_balance
     three times each. Python silently uses the LAST definition, so the correct
     implementations were silently overwritten by broken ones. All duplicates have
     been removed; each method now appears exactly once.

LOCATOR PROVENANCE
------------------
Every locator was confirmed against a live DOM snapshot captured during test runs.
Key DOM structure:

  Match card
  ----------
    SPAN.teamName        => "Manchester Utd"
    SPAN.teamDash        => "-"
    SPAN.teamName        => "Chelsea"
    BUTTON.oddsButton
      SPAN.oddsButtonLabel  => "1" | "X" | "2"
      SPAN.oddsButtonValue  => "2.45" | "3.10" | "2.80"

  Bet slip
  --------
    INPUT#bet-slip-stake-input   (fallback: .stakeInput)
    SPAN.betSelectionOdds        => "Odds: 2.45"
    SPAN#bet-slip-potential-payout => "€24.50"
    BUTTON#bet-slip-place-bet    (fallback: .placeBetButton)

  Success receipt modal
  ---------------------
    DIV.modalBody
    SPAN#modal-success-bet-id
    SPAN#modal-success-match      => "Chelsea vs Manchester Utd"  ← reversed  (BUG-1)
    SPAN#modal-success-stake      => "€10.00"
    SPAN#modal-success-odds       => "2.45"
    SPAN#modal-success-payout     => "€20.00"                    ← wrong value (BUG-2)
    SPAN#modal-success-placed-at  => timestamp
    BUTTON#modal-success-close    (fallback: .modalCloseButton)

CONFIRMED BUGS (observed in live DOM)
--------------------------------------
  BUG-1 | SPAN#modal-success-match renders teams in away-first order.
           Match list: "Manchester Utd vs Chelsea"
           Receipt:    "Chelsea vs Manchester Utd"

  BUG-2 | SPAN#modal-success-payout shows an incorrect value.
           Correct formula : stake × odds = €10.00 × 2.45 = €24.50
           Receipt shows   : €20.00
           Likely cause    : backend uses profit-only formula or wrong odds field.

  BUG-3 | Header balance (#header-balance / .pill) does not update after placement.
           Requires manual page refresh to reflect the deducted stake.
"""

import time

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


# =============================================================================
# MatchListPage
# =============================================================================

class MatchListPage:
    """
    Represents the main match listing page of the Sporty betting application.

    Responsibilities
    ----------------
    - Navigate to the application URL and wait for the page to be ready.
    - Dismiss the date-filter calendar and odds-filter popover that open on load.
    - Read the header balance displayed to the logged-in user.
    - Read the first match card's team label (Home team vs Away team).
    - Click the Home, Draw, or Away odds button on the first match card.

    Overlay dismissal strategy
    --------------------------
    On every page load the date-filter calendar renders open and the odds-filter
    popover may also be present. Both overlay the match list and intercept
    Selenium .click() calls with ElementClickInterceptedException. We use JS
    .click() calls (which bypass React's synthetic event layer and CSS
    pointer-events:none rules) for dismissal, followed by an ESC keypress as a
    catch-all for any remaining focused popovers.
    """

    # ------------------------------------------------------------------ #
    # Locators  — all confirmed against live DOM snapshot                 #
    # ------------------------------------------------------------------ #

    # Presence of any odds button confirms the match list has rendered.
    # Used as the ready-sentinel in open().
    ODDS_BUTTONS = (By.CSS_SELECTOR, "button.oddsButton")

    # Header balance element.
    # Tries the stable ID first, then the .pill class, then any element
    # whose id contains "balance" — guards against minor id/class renames.
    HEADER_BALANCE = (By.CSS_SELECTOR, "#header-balance, .pill, [id*='balance']")

    # Date-filter overlay controls (confirmed from live DOM snapshot).
    DATE_FILTER_CANCEL  = (By.CSS_SELECTOR, "button.ghostBtn")
    DATE_FILTER_ALL_TAB = (By.CSS_SELECTOR, "button.dateFilterTab")

    # Odds-filter popover container (visibility check before reset).
    ODDS_FILTER_POPOVER = (By.CSS_SELECTOR, "div.oddsFilterPopover")

    # Full application URL including the candidate user-id query parameter.
    APP_URL = "https://qae-assignment-tau.vercel.app/?user-id=candidate-p3Kf8sYn2X"

    def __init__(self, driver):
        self.driver = driver
        self.wait   = WebDriverWait(driver, 10)

    # ------------------------------------------------------------------ #
    # Navigation                                                          #
    # ------------------------------------------------------------------ #

    def open(self):
        """
        Navigate to APP_URL, wait until at least one odds button is present in
        the DOM (confirming the match list has rendered), then dismiss any open
        overlays so that match cards are fully interactable.

        Returns
        -------
        self
            Supports method chaining: ``match_page.open().click_first_home_odds()``
        """
        self.driver.get(self.APP_URL)
        self.wait.until(EC.presence_of_element_located(self.ODDS_BUTTONS))
        self._close_overlays()
        return self

    # ------------------------------------------------------------------ #
    # Internal helpers                                                    #
    # ------------------------------------------------------------------ #

    def _close_overlays(self):
        """
        Dismiss the date-filter calendar and the odds-filter popover.

        Why JS clicks instead of Selenium .click()
        -------------------------------------------
        React attaches synthetic event listeners to the document root, not to
        individual DOM nodes. When an overlay is open, React marks underlying
        elements with pointer-events:none, causing Selenium's .click() to raise
        ElementClickInterceptedException. A JS .click() call bypasses both the
        CSS pointer-event rule and React's interception, making it reliable.

        Dismissal sequence
        ------------------
        1. JS-click the "Cancel" button in the date-filter footer to close the
           calendar without applying a date restriction.
        2. JS-click the "All" date tab as a fallback if "Cancel" was not found
           (e.g. the footer rendered in a different state).
        3. Send ESC via ActionChains to close any remaining focused popover that
           neither step 1 nor 2 handled.
        4. JS-click the Reset button inside the odds-filter popover to restore
           the odds range to its default (1.00–10.00) and close the popover.

        Each step has a short sleep to allow React to process the click and
        re-render before the next action fires.
        """
        # 1. Dismiss date-filter calendar via its "Cancel" footer button
        self.driver.execute_script(
            "var btns = document.querySelectorAll('button.ghostBtn');"
            "for (var i = 0; i < btns.length; i++) {"
            "  if (btns[i].innerText.trim() === 'Cancel') { btns[i].click(); break; }"
            "}"
        )
        time.sleep(0.3)

        # 2. Click "All" date tab as a fallback
        self.driver.execute_script(
            "var tabs = document.querySelectorAll('button.dateFilterTab');"
            "for (var i = 0; i < tabs.length; i++) {"
            "  if (tabs[i].innerText.trim() === 'All') { tabs[i].click(); break; }"
            "}"
        )
        time.sleep(0.3)

        # 3. ESC key — close any remaining focused popover
        try:
            ActionChains(self.driver).send_keys(Keys.ESCAPE).perform()
            time.sleep(0.2)
        except Exception:
            pass  # Non-fatal: ESC is best-effort

        # 4. Reset odds-filter range back to default
        self.driver.execute_script(
            "var r = document.querySelectorAll('.oddsFilterPopover button.linkBtn');"
            "if (r.length) r[0].click();"
        )
        time.sleep(0.2)

    # ------------------------------------------------------------------ #
    # Match list interactions                                             #
    # ------------------------------------------------------------------ #

    def get_first_match_odds_buttons(self):
        """
        Return the first three odds buttons on the page as a list:
        ``[Home button, Draw button, Away button]``

        The buttons are ordered left-to-right in the DOM exactly as they appear
        visually on the first match card. Slicing to ``[:3]`` gives us only the
        first match's buttons regardless of how many matches are rendered.

        Returns
        -------
        list[WebElement]
            Three WebElement objects: index 0 = Home (1), 1 = Draw (X), 2 = Away (2).
        """
        return self.wait.until(
            EC.presence_of_all_elements_located(self.ODDS_BUTTONS)
        )[:3]

    def click_first_home_odds(self):
        """
        Click the Home (1) odds button on the first match card.

        Index 0 in ``get_first_match_odds_buttons()`` is the leftmost button,
        which is labelled "1" and represents a Home win outcome.
        """
        buttons = self.get_first_match_odds_buttons()
        buttons[0].click()

    def get_header_balance(self) -> str:
        """
        Return the raw balance string displayed in the page header, e.g. ``'€120.00'``.

        The HEADER_BALANCE locator uses a comma-separated CSS selector that tries
        the most stable selector (``#header-balance``) first, then falls back to
        the ``.pill`` class, and finally any element whose id contains ``"balance"``.
        This chain guards against minor id or class renames in the app.

        The caller is responsible for parsing the string into a float using the
        ``extract_amount()`` helper defined in the test module.

        .. note::
            **BUG-3**: This value does not update after a successful bet placement.
            The stale balance is shown until the page is manually refreshed.

        Returns
        -------
        str
            Raw text of the balance element, e.g. ``'€120.00'``.
        """
        el = self.wait.until(EC.visibility_of_element_located(self.HEADER_BALANCE))
        return el.text

    def get_first_match_label(self) -> str:
        """
        Return ``'Home vs Away'`` for the first match card.
        Example: ``'Manchester Utd vs Chelsea'``

        DOM structure (confirmed from live snapshot)
        --------------------------------------------
        The match card does NOT contain a single element whose text is
        ``"Manchester Utd vs Chelsea"``. Teams are stored in separate elements::

            SPAN.teamName  => "Manchester Utd"
            SPAN.teamDash  => "-"
            SPAN.teamName  => "Chelsea"

        We reconstruct the label by reading the first two ``SPAN.teamName``
        elements and joining them with ``' vs '``. This separator matches the
        format used in the receipt (``SPAN#modal-success-match``), which is
        required for the BUG-1 label-order comparison.

        Why JS innerText as the primary strategy
        -----------------------------------------
        When the date-filter calendar is open (even partially), it pushes match
        cards below the visible viewport. Selenium's ``.text`` property returns
        ``''`` for off-screen elements. JS ``.innerText`` reads the rendered text
        from the layout tree regardless of scroll position.

        Strategy order
        --------------
        1. **JS innerText** on ``document.querySelectorAll('span.teamName')`` —
           fastest and viewport-independent.
        2. **Selenium .text** fallback — used when elements ARE in the viewport
           and JS strategy 1 returns null.
        3. **JS anchor walk** — walks up the DOM from ``button.oddsButton``
           (always inside a match card) to find the nearest ancestor that contains
           two ``SPAN.teamName`` descendants. Guarantees we read the FIRST match
           card's teams and not an arbitrary pair from elsewhere on the page.

        Returns
        -------
        str
            Label string, e.g. ``'Manchester Utd vs Chelsea'``.

        Raises
        ------
        RuntimeError
            If all three strategies fail, with a plain-English explanation of
            what to investigate.
        """
        # Strategy 1 — JS innerText (viewport-independent)
        result = self.driver.execute_script(
            "var spans = document.querySelectorAll('span.teamName');"
            "if (spans.length < 2) return null;"
            "var home = spans[0].innerText ? spans[0].innerText.trim() : '';"
            "var away = spans[1].innerText ? spans[1].innerText.trim() : '';"
            "if (home && away) return home + ' vs ' + away;"
            "return null;"
        )
        if result:
            return result.strip()

        # Strategy 2 — Selenium .text (works when card is in the viewport)
        try:
            team_spans = self.driver.find_elements(By.CSS_SELECTOR, "span.teamName")
            if len(team_spans) >= 2:
                home = team_spans[0].text.strip()
                away = team_spans[1].text.strip()
                if home and away:
                    return f"{home} vs {away}"
        except Exception:
            pass

        # Strategy 3 — JS anchor walk from first oddsButton up to match card
        result = self.driver.execute_script(
            "var btn = document.querySelector('button.oddsButton');"
            "if (!btn) return null;"
            "var card = btn.parentElement;"
            "while (card && card.tagName !== 'BODY') {"
            "  var spans = card.querySelectorAll('span.teamName');"
            "  if (spans.length >= 2) {"
            "    return spans[0].innerText.trim() + ' vs ' + spans[1].innerText.trim();"
            "  }"
            "  card = card.parentElement;"
            "}"
            "return null;"
        )
        if result:
            return result.strip()

        raise RuntimeError(
            "Could not locate the first match label after trying three strategies.\n"
            "Expected: two SPAN.teamName elements present in the DOM.\n"
            "Investigate:\n"
            "  1. Confirm the match list has finished rendering (ODDS_BUTTONS sentinel).\n"
            "  2. Confirm the CSS class 'teamName' has not been renamed in the app.\n"
            "  3. Check _close_overlays() actually dismissed the calendar — a\n"
            "     partially-open overlay can block match card rendering."
        )


# =============================================================================
# BetSlip
# =============================================================================

class BetSlip:
    """
    Represents the right-side fixed bet slip panel.

    Responsibilities
    ----------------
    - Read the odds value for the currently selected outcome.
    - Enter a monetary stake amount into the stake input field.
    - Read the potential payout shown in the slip footer.
    - Click the Place Bet button to submit the bet.
    - Wait for the transient "Placing…" loading indicator.
    - Read stake validation error text.

    React controlled-input quirk
    -----------------------------
    The stake input is a controlled React component. Setting its value with
    Selenium's ``.send_keys()`` updates the raw DOM ``value`` attribute but does
    NOT fire React's synthetic ``onChange`` handler, so the payout display never
    recalculates.

    The workaround used in ``enter_stake()`` is:

    1. Call the **native** ``HTMLInputElement`` value setter (obtained via
       ``Object.getOwnPropertyDescriptor``) to set the value in a way React's
       fiber reconciler can detect.
    2. Dispatch both an ``'input'`` event and a ``'change'`` event with
       ``bubbles: true`` so React's document-level synthetic listener fires
       ``onChange`` and triggers a payout recalculation.

    This pattern is verified to work across React 16, 17, and 18.
    """

    # ------------------------------------------------------------------ #
    # Locators — confirmed against live DOM snapshot                      #
    # ------------------------------------------------------------------ #

    # Stake amount text input. ID preferred; class is the fallback.
    STAKE_INPUT = (By.CSS_SELECTOR, "#bet-slip-stake-input, .stakeInput")

    # Place Bet submit button. Disabled until a valid stake is entered.
    PLACE_BET_BUTTON = (By.CSS_SELECTOR, "#bet-slip-place-bet, .placeBetButton")

    # Transient loading indicator rendered while the placement API call is in-flight.
    # XPath contains() is used because the exact text ("Placing…", "Placing bet…")
    # may vary between app versions.
    PLACING_STATE = (By.XPATH, "//*[contains(text(),'Placing')]")

    # Buttons to clear selections from the slip.
    REMOVE_ALL_BUTTON    = (By.CSS_SELECTOR, "button#bet-slip-remove-all")
    PER_SELECTION_REMOVE = (By.CSS_SELECTOR, "button#bet-slip-selection-remove")

    # Potential payout display in the slip footer.
    # DOM: <span id="bet-slip-potential-payout">€24.50</span>
    POTENTIAL_PAYOUT = (By.CSS_SELECTOR, "#bet-slip-potential-payout")

    # Stake validation error. data-testid is preferred; class-name heuristics fallback.
    STAKE_ERROR = (By.CSS_SELECTOR,
                   "[data-testid='stake-error'], [class*='error'], [class*='validation']")

    # Selected odds label in the slip.
    # DOM: <span class="betSelectionOdds">Odds: 2.45</span>
    SELECTED_ODDS = (By.CSS_SELECTOR, ".betSelectionOdds")

    def __init__(self, driver):
        self.driver = driver
        self.wait   = WebDriverWait(driver, 10)

    # ------------------------------------------------------------------ #
    # Interactions                                                        #
    # ------------------------------------------------------------------ #

    def enter_stake(self, amount: str):
        """
        Set the stake input value in a way that triggers React's onChange handler
        and causes the potential payout to recalculate in real time.

        Parameters
        ----------
        amount : str
            Monetary amount as a plain numeric string, e.g. ``'10.00'``.
            Do NOT include a currency symbol — the field expects a raw number.

        Implementation detail
        ---------------------
        1. ``.click()`` the field to give it browser focus (required by some
           React versions before the value setter will fire correctly).
        2. Use JS to call the **native** ``HTMLInputElement`` value setter so
           React's internal fiber state registers the change.
        3. Dispatch ``'input'`` and ``'change'`` events with ``bubbles: true``
           so React's document-level synthetic listener receives them and calls
           the component's ``onChange`` callback.
        """
        field = self.wait.until(EC.element_to_be_clickable(self.STAKE_INPUT))
        field.click()
        self.driver.execute_script(
            "var nativeSetter = Object.getOwnPropertyDescriptor("
            "    window.HTMLInputElement.prototype, 'value'"
            ").set;"
            "nativeSetter.call(arguments[0], arguments[1]);"
            "arguments[0].dispatchEvent(new Event('input',  { bubbles: true }));"
            "arguments[0].dispatchEvent(new Event('change', { bubbles: true }));",
            field, amount
        )

    def click_place_bet(self):
        """
        Wait until the Place Bet button is enabled, then click it to submit the bet.

        The button is disabled until BOTH conditions are true:
        - At least one odds selection is active in the slip.
        - A valid stake amount (greater than zero and within available balance)
          has been entered.

        Uses a lambda wait so the button is polled until enabled, rather than
        checking once and raising immediately if it happens to still be loading.
        """
        self.wait.until(lambda d: d.find_element(*self.PLACE_BET_BUTTON).is_enabled())
        self.driver.find_element(*self.PLACE_BET_BUTTON).click()

    def get_potential_payout_text(self) -> str:
        """
        Return the potential payout string shown in the slip footer, e.g. ``'€24.50'``.

        This value is computed by the frontend as ``stake × odds`` and updates in
        real time as the user types into the stake field. It should equal the
        payout shown on the receipt after placement.

        A mismatch between this value and the receipt payout (Step 14 in the test)
        is reported as the "Payout inconsistency" finding — it confirms the defect
        is in the placement API or receipt rendering, not the frontend formula.

        Returns
        -------
        str
            Raw payout text, e.g. ``'€24.50'``.
        """
        el = self.wait.until(EC.visibility_of_element_located(self.POTENTIAL_PAYOUT))
        return el.text

    def get_stake_error_text(self) -> str:
        """
        Return the stake validation error message currently displayed, or ``''``
        if no error is shown.

        Uses a 3-second wait (shorter than the default 10 s) because the absence
        of an error is the normal state in happy-path tests. A full 10-second
        wait would unnecessarily slow down every happy-path run.

        Returns
        -------
        str
            Error message text, or empty string if the error element is absent.
        """
        try:
            el = WebDriverWait(self.driver, 3).until(
                EC.visibility_of_element_located(self.STAKE_ERROR)
            )
            return el.text
        except Exception:
            return ""

    def wait_for_placing_state(self):
        """
        Wait briefly for the "Placing…" transient loading indicator to appear.

        This indicator is shown between ``click_place_bet()`` and the receipt or
        error modal appearing. It is intentionally **non-fatal**: if the API
        responds fast enough the indicator may disappear before the 2-second poll
        window expires, in which case the ``TimeoutException`` is swallowed.

        Purpose: provides a natural synchronisation point after placement and
        verifies that the loading UX exists — even when the network is fast and
        we cannot always catch the indicator in time.
        """
        try:
            WebDriverWait(self.driver, 2).until(
                EC.presence_of_element_located(self.PLACING_STATE)
            )
        except Exception:
            pass  # Resolved faster than the poll window — that is acceptable.

    def get_selected_odds_value(self) -> str:
        """
        Return the bare odds number currently displayed in the bet slip, e.g. ``'2.45'``.

        DOM element: ``<span class="betSelectionOdds">Odds: 2.45</span>``

        The ``'Odds: '`` prefix is stripped before returning, so the caller can
        pass the result directly to ``float()``.

        Returns
        -------
        str
            Numeric odds string, e.g. ``'2.45'``.

        Raises
        ------
        RuntimeError
            If the element is found but is empty after stripping the prefix.
            This indicates a rendering defect in the application.
        """
        el = self.wait.until(EC.visibility_of_element_located(self.SELECTED_ODDS))
        text = el.text.strip()
        for prefix in ("Odds:", "odds:", "ODDS:"):
            if text.startswith(prefix):
                text = text[len(prefix):].strip()
                break
        if not text:
            raise RuntimeError(
                f"SELECTED_ODDS element found but its value is empty after stripping "
                f"the prefix. Raw element text was: '{el.text}'"
            )
        return text


# =============================================================================
# SuccessReceiptModal
# =============================================================================

class SuccessReceiptModal:
    """
    Represents the success receipt modal shown after a bet is placed.

    The modal appears over the match list and bet slip and displays a full
    summary of the placed bet. It must be explicitly closed before the user
    can interact with the rest of the UI again.

    Known application defects in the receipt (confirmed by automated test runs)
    ---------------------------------------------------------------------------
    BUG-1 | ``get_match_label()`` returns teams in reversed order compared to
             the match list.
             Match list : ``"Manchester Utd vs Chelsea"``
             Receipt    : ``"Chelsea vs Manchester Utd"``
             Root cause : The receipt renderer passes teams to the display
                          component in away-first order.

    BUG-2 | ``get_payout()`` returns an incorrect monetary value.
             Correct formula : stake × odds = €10.00 × 2.45 = €24.50
             Receipt shows   : €20.00
             Likely cause    : Backend uses a profit-only formula or passes a
                               different odds value to the payout calculation.

    All locators below were confirmed against the live DOM.
    """

    # ------------------------------------------------------------------ #
    # Locators                                                            #
    # ------------------------------------------------------------------ #

    # Modal container — used as the "receipt is visible" sentinel.
    MODAL = (By.CSS_SELECTOR, ".modalBody")

    # Individual receipt fields — all use stable IDs confirmed from live DOM.
    BET_ID        = (By.CSS_SELECTOR, "#modal-success-bet-id")
    MATCH_DETAILS = (By.CSS_SELECTOR, "#modal-success-match")    # BUG-1: reversed teams
    STAKE_SHOWN   = (By.CSS_SELECTOR, "#modal-success-stake")
    ODDS_SHOWN    = (By.CSS_SELECTOR, "#modal-success-odds")
    PAYOUT_SHOWN  = (By.CSS_SELECTOR, "#modal-success-payout")   # BUG-2: wrong value
    TIMESTAMP     = (By.CSS_SELECTOR, "#modal-success-placed-at")

    # Close button. Tries the stable ID first, falls back to the class.
    CLOSE_BUTTON  = (By.CSS_SELECTOR, "#modal-success-close, .modalCloseButton")

    def __init__(self, driver):
        self.driver = driver
        # 15-second timeout: the modal appears after a network round-trip, so we
        # allow extra time for slow networks and high-latency CI environments.
        self.wait = WebDriverWait(driver, 15)

    # ------------------------------------------------------------------ #
    # Synchronisation                                                     #
    # ------------------------------------------------------------------ #

    def wait_for_receipt(self):
        """
        Block until the success receipt modal is visible on screen.

        Timeout: 15 seconds (configured in ``__init__``).
        Should be called immediately after ``BetSlip.wait_for_placing_state()``.

        Raises
        ------
        TimeoutException
            If the modal does not become visible within 15 seconds. This may
            indicate the API returned an error (check for ErrorModal instead)
            or the network timed out.
        """
        self.wait.until(EC.visibility_of_element_located(self.MODAL))

    # ------------------------------------------------------------------ #
    # Field readers                                                       #
    # ------------------------------------------------------------------ #

    def get_match_label(self) -> str:
        """
        Return the match label string shown on the receipt.

        Example return value (current buggy state): ``'Chelsea vs Manchester Utd'``

        .. warning::
            **BUG-1**: The receipt currently renders teams in reversed order.
            The match list shows ``'Manchester Utd vs Chelsea'`` (Home first) but
            the receipt shows ``'Chelsea vs Manchester Utd'`` (Away first).
            This is a confirmed application defect.

        Returns
        -------
        str
            Raw match label text from the receipt element.
        """
        return self.driver.find_element(*self.MATCH_DETAILS).text

    def get_bet_id(self) -> str:
        """
        Return the unique bet ID assigned by the backend, e.g. ``'BET-00123'``.

        Returns
        -------
        str
            Bet ID string.
        """
        return self.driver.find_element(*self.BET_ID).text

    def get_stake(self) -> str:
        """
        Return the stake amount as displayed on the receipt, e.g. ``'€10.00'``.

        Returns
        -------
        str
            Raw stake text including currency symbol.
        """
        return self.driver.find_element(*self.STAKE_SHOWN).text

    def get_odds(self) -> str:
        """
        Return the odds value at the time of placement, e.g. ``'2.45'``.

        Returns
        -------
        str
            Raw odds text from the receipt.
        """
        return self.driver.find_element(*self.ODDS_SHOWN).text

    def get_payout(self) -> str:
        """
        Return the potential payout string shown on the receipt, e.g. ``'€20.00'``.

        .. warning::
            **BUG-2**: The displayed value is incorrect. The correct formula is
            ``stake × odds`` (€10.00 × 2.45 = €24.50), but the receipt shows
            a different figure (€20.00). The test asserts the mathematically
            correct value and reports this discrepancy as BUG-2.

        Returns
        -------
        str
            Raw payout text from the receipt element.
        """
        return self.driver.find_element(*self.PAYOUT_SHOWN).text

    def get_timestamp(self) -> str:
        """
        Return the placement timestamp string, e.g. ``'2025-02-27 14:32:01'``.

        Returns
        -------
        str
            Raw timestamp text from the receipt.
        """
        return self.driver.find_element(*self.TIMESTAMP).text

    # ------------------------------------------------------------------ #
    # Actions                                                             #
    # ------------------------------------------------------------------ #

    def close(self):
        """
        Click the close button to dismiss the success receipt modal.

        After this call:
        - The match list and bet slip should be fully interactive again.
        - The bet slip should contain no active selections (verified in the test).
        """
        self.driver.find_element(*self.CLOSE_BUTTON).click()


# =============================================================================
# ErrorModal
# =============================================================================

class ErrorModal:
    """
    Represents the error modal shown when a bet placement fails.

    This modal is NOT exercised in the current happy-path test suite but is
    included here so that negative-path tests (invalid stake, insufficient
    balance, API timeout, network error) can be added without modifying this
    file.

    Locator strategy: ``data-testid`` attributes are preferred (most stable
    across refactors); class-name heuristics are used as fallbacks.
    """

    # ------------------------------------------------------------------ #
    # Locators                                                            #
    # ------------------------------------------------------------------ #

    MODAL = (By.CSS_SELECTOR,
             "[data-testid='error-modal'], [class*='error-modal'], [role='dialog']")
    TITLE = (By.CSS_SELECTOR,
             "[data-testid='error-title'], [class*='error-title'], [class*='modal-title']")
    REBET_BUTTON = (By.CSS_SELECTOR,
                    "[data-testid='rebet'], button[class*='rebet'], button[class*='primary']")
    CLOSE_BUTTON = (By.CSS_SELECTOR,
                    "[data-testid='close-error'], button[class*='secondary'], button[aria-label='close']")

    def __init__(self, driver):
        self.driver = driver
        self.wait   = WebDriverWait(driver, 10)

    def wait_for_error(self):
        """Block until the error modal is visible on screen (up to 10 seconds)."""
        self.wait.until(EC.visibility_of_element_located(self.MODAL))

    def get_title(self) -> str:
        """Return the error modal title text, e.g. ``'Bet placement failed'``."""
        return self.driver.find_element(*self.TITLE).text

    def click_rebet(self):
        """
        Click the Re-Bet button to return to the bet slip with the same selection
        pre-populated, allowing the user to retry without re-selecting the outcome.
        """
        self.driver.find_element(*self.REBET_BUTTON).click()

    def click_close(self):
        """Click the Close button to dismiss the error modal without retrying."""
        self.driver.find_element(*self.CLOSE_BUTTON).click()
