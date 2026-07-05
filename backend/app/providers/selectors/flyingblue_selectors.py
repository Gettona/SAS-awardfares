"""Central Flying Blue selector configuration.

TODO: Validate and tune these selectors after the first real headed browser run.
Partner-site markup changes often; keep selector edits isolated to this file.
"""

FLYINGBLUE_SELECTORS = {
    "login_markers": [
        "text=Log in",
        "text=Sign in",
        "text=Connectez-vous",
        "[data-testid*='login']",
        "[href*='login']",
    ],
    "captcha_markers": [
        "text=CAPTCHA",
        "text=verify you are human",
        "text=unusual traffic",
        "iframe[src*='captcha']",
        "iframe[src*='recaptcha']",
        "iframe[src*='hcaptcha']",
    ],
    "search_form": [
        "form",
        "[data-testid*='search']",
        "[class*='search']",
    ],
    "origin_fields": [
        "input[name*='origin' i]",
        "input[id*='origin' i]",
        "input[placeholder*='From' i]",
        "input[aria-label*='From' i]",
        "[data-testid*='origin'] input",
        "[data-testid*='departure'] input",
    ],
    "destination_fields": [
        "input[name*='destination' i]",
        "input[id*='destination' i]",
        "input[placeholder*='To' i]",
        "input[aria-label*='To' i]",
        "[data-testid*='destination'] input",
        "[data-testid*='arrival'] input",
    ],
    "date_fields": [
        "input[type='date']",
        "input[name*='date' i]",
        "input[id*='date' i]",
        "button[aria-label*='date' i]",
        "[data-testid*='date']",
    ],
    "passenger_fields": [
        "input[name*='passenger' i]",
        "button[aria-label*='passenger' i]",
        "[data-testid*='passenger']",
    ],
    "cabin_fields": [
        "select[name*='cabin' i]",
        "button[aria-label*='cabin' i]",
        "[data-testid*='cabin']",
        "text=Business",
    ],
    "submit_buttons": [
        "button[type='submit']",
        "button:has-text('Search')",
        "button:has-text('Find flights')",
        "[data-testid*='submit']",
        "[data-testid*='search-button']",
    ],
    "result_rows": [
        "[data-testid*='award']",
        "[data-testid*='flight']",
        ".flight-result",
        ".award-result",
        "[class*='flight'][class*='result']",
    ],
    "no_result_markers": [
        "text=No flights",
        "text=No results",
        "text=no availability",
        "text=Nothing found",
    ],
}
