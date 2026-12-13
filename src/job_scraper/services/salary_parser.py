import re
from html import unescape


CURRENCY_CODES = ("USD", "EUR", "MXN", "GBP", "CAD", "AUD")

NUMBER = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?\s*k?"

CURRENCY_PREFIX = r"(?:(?:USD|EUR|MXN|GBP|CAD|AUD)\s*|[$€£]\s*)?"
CURRENCY_SUFFIX = r"(?:\s*(?:USD|EUR|MXN|GBP|CAD|AUD))?"

AMOUNT = rf"{CURRENCY_PREFIX}{NUMBER}{CURRENCY_SUFFIX}"

RANGE_PATTERN = re.compile(
    rf"(?P<first>{AMOUNT})\s*(?:-|–|—|to)\s*"
    rf"(?P<second>{AMOUNT})",
    re.I,
)

SINGLE_PATTERN = re.compile(
    rf"(?P<amount>{AMOUNT})\s*(?P<plus>\+)?",
    re.I,
)

PERIOD_PATTERNS = {
    "hour": r"\b(?:per\s+hour|hourly|per\s+hr)\b|/(?:hour|hr)\b",
    "month": r"\b(?:per\s+month|monthly|per\s+mo)\b|/(?:month|mo)\b",
    "year": r"\b(?:per\s+year|annually|annual|yearly|per\s+annum)\b|/(?:year|yr)\b",
    "week": r"\b(?:per\s+week|weekly|per\s+wk)\b|/(?:week|wk)\b",
}

SALARY_CONTEXT = re.compile(
    r"\b(?:salary|salaries|compensation|remuneration|"
    r"pay\s+range|salary\s+range|base\s+pay|"
    r"base\s+salary|gross\s+pay|wage|wages)\b",
    re.I,
)

INVALID_CONTEXT = re.compile(
    r"\b(?:years?\s+of\s+experience|"
    r"experience|version|release|"
    r"between\s+\d+|dated?)\b",
    re.I,
)

LOWER_BOUND = re.compile(
    r"\b(?:starting\s+at|start(?:ing)?\s+from|"
    r"from|minimum|at\s+least|no\s+less\s+than)\b",
    re.I,
)

UPPER_BOUND = re.compile(
    r"\b(?:up\s+to|max(?:imum)?|at\s+most|"
    r"no\s+more\s+than|not\s+exceeding)\b",
    re.I,
)


def clean_text(value):
    if not value:
        return ""

    text = unescape(str(value))
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def parse_number(value):
    if not value:
        return None

    value = value.lower().strip().replace(",", "")

    multiplier = 1

    if value.endswith("k"):
        multiplier = 1000
        value = value[:-1]

    try:
        return float(value) * multiplier
    except ValueError:
        return None


def detect_currency(text):
    upper = text.upper()

    for code in CURRENCY_CODES:
        if re.search(rf"\b{code}\b", upper):
            return code

    if "€" in text:
        return "EUR"

    if "£" in text:
        return "GBP"

    # Le symbole $ seul ne permet pas de déterminer la devise.
    return None


def detect_period(text):
    for period, pattern in PERIOD_PATTERNS.items():
        if re.search(pattern, text, re.I):
            return period

    return None


def has_salary_indicator(text):
    has_currency = bool(
        re.search(
            r"[$€£]|\b(?:USD|EUR|MXN|GBP|CAD|AUD)\b",
            text,
            re.I,
        )
    )

    has_period = detect_period(text) is not None
    has_context = bool(SALARY_CONTEXT.search(text))
    has_k = bool(re.search(r"\d\s*k\b", text, re.I))

    return has_currency or has_period or has_context or has_k


def parse_salary(value):
    text = clean_text(value)

    result = {
        "salary": None,
        "salary_min": None,
        "salary_max": None,
        "salary_currency": None,
        "salary_period": None,
    }

    if not text:
        return result

    # Évite les plages numériques provenant des descriptions
    # d'expérience, versions logicielles et dates.
    if INVALID_CONTEXT.search(text):
        return result

    if not has_salary_indicator(text):
        return result

    lower_bound = bool(LOWER_BOUND.search(text))
    upper_bound = bool(UPPER_BOUND.search(text))

    # Recherche prioritaire d'une fourchette.
    match = RANGE_PATTERN.search(text)

    if match:
        first_match = re.search(NUMBER, match.group("first"), re.I)
        second_match = re.search(NUMBER, match.group("second"), re.I)

        minimum = parse_number(first_match.group()) if first_match else None
        maximum = parse_number(second_match.group()) if second_match else None

        if minimum is not None and maximum is not None:
            result["salary_min"] = min(minimum, maximum)
            result["salary_max"] = max(minimum, maximum)
            result["salary"] = match.group(0).strip()

    else:
        match = SINGLE_PATTERN.search(text)

        if match:
            amount_match = re.search(
                NUMBER,
                match.group("amount"),
                re.I,
            )

            amount = (
                parse_number(amount_match.group())
                if amount_match
                else None
            )

            if amount is not None:
                result["salary"] = match.group(0).strip()

                if lower_bound and not upper_bound:
                    result["salary_min"] = amount

                elif upper_bound and not lower_bound:
                    result["salary_max"] = amount

                else:
                    result["salary_min"] = amount
                    result["salary_max"] = amount

    if result["salary"] is None:
        return result

    result["salary_currency"] = detect_currency(text)
    result["salary_period"] = detect_period(text)

    return result
