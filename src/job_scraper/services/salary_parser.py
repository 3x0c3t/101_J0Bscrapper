import re
from html import unescape


CURRENCY_CODES = (
    "USD", "EUR", "MXN", "GBP", "CAD", "AUD",
    "NZD", "INR", "PLN", "CHF", "SEK", "NOK",
    "DKK", "BRL", "JPY", "SGD", "ZAR",
)

CURRENCY_PATTERN = (
    r"USD|EUR|MXN|GBP|CAD|AUD|NZD|INR|PLN|"
    r"CHF|SEK|NOK|DKK|BRL|JPY|SGD|ZAR"
)

NUMBER = (
    r"(?:\d{1,3}(?:[,\s]\d{3})+|\d+)"
    r"(?:\.\d+)?"
    r"\s*k?"
)

AMOUNT = (
    rf"(?:(?:{CURRENCY_PATTERN})\s*)?"
    rf"(?:[$€£₹]\s*)?"
    rf"(?:zł\s*)?"
    rf"{NUMBER}"
    rf"(?:\s*(?:{CURRENCY_PATTERN}|zł))?"
)

RANGE_PATTERN = re.compile(
    rf"(?<![\w])"
    rf"(?P<first>{AMOUNT})"
    rf"\s*(?:-|–|—|to|and)\s*"
    rf"(?P<second>{AMOUNT})"
    rf"(?![\w])",
    re.I,
)

SINGLE_PATTERN = re.compile(
    rf"(?<![\w])"
    rf"(?P<amount>{AMOUNT})"
    rf"\s*(?P<plus>\+)?"
    rf"(?![\w])",
    re.I,
)

NUMBER_PATTERN = re.compile(NUMBER, re.I)

SALARY_CONTEXT = re.compile(
    r"\b(?:"
    r"salary|salaries|compensation|remuneration|"
    r"remunerated|pay range|salary range|"
    r"base pay|base salary|annual base|"
    r"gross pay|wage|wages|"
    r"hourly rate|daily rate|"
    r"contract rate|contractor rate|"
    r"pay rate|paid|earning|earn|"
    r"earnings|income|"
    r"compensation package|"
    r"cash salary|cash compensation|"
    r"target compensation|"
    r"training draw|"
    r"per hour|per day|per week|"
    r"per month|per year|per annum|"
    r"hourly|annually|annual|yearly|"
    r"monthly|weekly|daily"
    r")\b",
    re.I,
)

EXPLICIT_PERIOD = re.compile(
    r"\b(?:"
    r"per\s+(?:hour|hr|day|week|wk|month|mo|year|yr|annum)|"
    r"hourly|daily|weekly|monthly|annually|yearly|"
    r"annual\s+(?:salary|compensation|pay)|"
    r"every\s+(?:other\s+)?(?:week|month)"
    r")\b|/(?:hour|hr|day|week|wk|month|mo|year|yr)\b",
    re.I,
)

INVALID_CONTEXT = re.compile(
    r"\b(?:"
    r"funding|funded|raised|raising|"
    r"investment|investors|valuation|"
    r"revenue|sales volume|"
    r"active users|registered users|"
    r"active communities|daily visitors|"
    r"million|billion|"
    r"401\s*\(?k|"
    r"years?\s+of\s+experience|"
    r"\d+\s*\+\s*years?\s+experience|"
    r"version|release|"
    r"hours?\s+(?:per|a)\s+week|"
    r"hours?\s*/\s*week|"
    r"times?\s+(?:per|a)\s+month|"
    r"times?\s*/\s*month|"
    r"closing\s+(?:a|an)\s+"
    r")\b",
    re.I,
)

LOWER_BOUND = re.compile(
    r"\b(?:"
    r"starting\s+at|starting\s+from|"
    r"from|minimum|at\s+least|"
    r"no\s+less\s+than"
    r")\b",
    re.I,
)

UPPER_BOUND = re.compile(
    r"\b(?:"
    r"up\s+to|maximum|max|"
    r"at\s+most|no\s+more\s+than|"
    r"not\s+exceeding"
    r")\b",
    re.I,
)

PERIOD_PATTERNS = {
    "hour": (
        r"\b(?:per\s+hour|hourly|per\s+hr|"
        r"an?\s+hour)\b|/(?:hour|hr)\b"
    ),
    "day": (
        r"\b(?:per\s+day|daily)\b|/(?:day)\b"
    ),
    "week": (
        r"\b(?:per\s+week|weekly|per\s+wk)\b|"
        r"/(?:week|wk)\b"
    ),
    "month": (
        r"\b(?:per\s+month|monthly|per\s+mo)\b|"
        r"/(?:month|mo)\b"
    ),
    "year": (
        r"\b(?:per\s+year|annually|annual|"
        r"yearly|per\s+annum)\b|/(?:year|yr)\b"
    ),
}

PERIOD_ALIASES = {
    "hour": {
        "hour", "hours", "hourly", "hr", "hrs",
        "per hour", "per hr",
    },
    "day": {
        "day", "days", "daily", "per day",
    },
    "week": {
        "week", "weeks", "weekly", "wk", "wks",
        "per week", "per wk",
    },
    "month": {
        "month", "months", "monthly", "mo", "mos",
        "per month", "per mo",
    },
    "year": {
        "year", "years", "yearly", "annual", "annually",
        "yr", "yrs", "per year", "per yr",
        "per annum", "annum",
    },
}


def normalize_salary_period(value):
    if value is None:
        return None

    normalized = str(value).strip().lower()
    normalized = re.sub(r"[_-]+", " ", normalized)
    normalized = re.sub(r"\s+", " ", normalized)

    for period, aliases in PERIOD_ALIASES.items():
        if normalized in aliases:
            return period

    return None



def clean_text(value):
    if not value:
        return ""

    text = unescape(str(value))

    # Préserver les séparations entre blocs HTML.
    text = re.sub(
        r"<\s*(?:br|/p|/div|/li|/h[1-6]|/tr)\b[^>]*>",
        "\n",
        text,
        flags=re.I,
    )

    text = re.sub(r"<[^>]+>", " ", text)

    lines = []

    for line in text.splitlines():
        line = re.sub(r"\s+", " ", line).strip()

        if line:
            lines.append(line)

    return "\n".join(lines)


def parse_number(value):
    if not value:
        return None

    value = value.lower().strip()
    value = re.sub(r"\s+", "", value)
    value = value.replace(",", "")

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

    if "₹" in text:
        return "INR"

    if "zł" in text.lower():
        return "PLN"

    # Le symbole $ est ambigu : USD, CAD, AUD, MXN, etc.
    return None


def detect_period(text):
    for period, pattern in PERIOD_PATTERNS.items():
        if re.search(pattern, text, re.I):
            return period

    return None


def extract_amount(value):
    match = NUMBER_PATTERN.search(value)

    if not match:
        return None

    return parse_number(match.group())


# Indicateurs suffisamment explicites pour identifier
# un bloc consacré à la rémunération.
STRONG_SALARY_CONTEXT = re.compile(
    r"\b(?:"
    r"salary|salaries|"
    r"base salary|base pay|"
    r"annual salary|annual base|"
    r"salary range|pay range|"
    r"compensation|remuneration|"
    r"gross pay|"
    r"hourly rate|daily rate|"
    r"contract rate|contractor rate|"
    r"pay rate|"
    r"wage|wages|"
    r"target compensation|"
    r"cash compensation|"
    r"total compensation|"
    r"estimated annual cash salary|"
    r"base salary range|"
    r"compensation package"
    r")\b",
    re.I,
)


# Certaines formulations indiquent une rémunération
# même sans employer directement le mot salary.
EARNING_CONTEXT = re.compile(
    r"\b(?:"
    r"earn an average of|"
    r"earn up to|"
    r"earn between|"
    r"earn from|"
    r"paid hourly|"
    r"paid weekly|"
    r"paid monthly|"
    r"paid annually|"
    r"per hour|"
    r"per day|"
    r"per week|"
    r"per month|"
    r"per year|"
    r"per annum|"
    r"hourly|"
    r"weekly|"
    r"monthly|"
    r"annually|"
    r"yearly"
    r")\b|/(?:hour|hr|day|week|wk|month|mo|year|yr)\b",
    re.I,
)


INVALID_SALARY_CONTEXT = re.compile(
    r"\b(?:"
    r"funding|funded|raised|raising|"
    r"investment|investors|valuation|"
    r"revenue|sales volume|"
    r"active users|registered users|"
    r"active communities|daily visitors|"
    r"million|billion|"
    r"401\s*\(?k|"
    r"years?\s+of\s+experience|"
    r"\d+\s*\+\s*years?\s+experience|"
    r"consecutive days?|"
    r"vacation days?|"
    r"paid time off|"
    r"paid leave|"
    r"parental leave|"
    r"relocation reimbursement|"
    r"reimbursement|"
    r"reimbursements|"
    r"advertising budget|"
    r"ad budgets?|"
    r"training draw|"
    r"closing\s+(?:a|an)\s+"
    r"active users|"
    r"nmls|"
    r"postal code|"
    r"zip code|"
    r"office attendance|"
    r"per month.*(?:times?|days?)|"
    r"equal pay.*act|"
    r"local law"
    r")\b",
    re.I,
)


def split_salary_segments(text):
    """
    Découpe le texte en phrases et blocs indépendants.
    Évite de relier un nombre à un mot-clé situé beaucoup
    plus loin dans la description.
    """
    segments = []

    for line in text.splitlines():

        parts = re.split(
            r"(?<=[.!?;])\s+",
            line,
        )

        for part in parts:
            part = part.strip(" \t\r\n•·-")

            if part:
                segments.append(part)

    return segments



def has_salary_indicator(segment, candidate, start=None, end=None):
    """
    Vérifie que le montant est réellement associé à une rémunération.
    """
    if start is not None and end is not None:
        context = segment[max(0, start - 120):min(len(segment), end + 120)]
    else:
        context = segment

    if STRONG_SALARY_CONTEXT.search(context):
        return True

    has_currency = bool(
        re.search(
            rf"(?:{CURRENCY_PATTERN})|[$€£₹]|zł",
            candidate,
            re.I,
        )
    )

    has_period = bool(EARNING_CONTEXT.search(context))

    return has_currency and has_period


def is_valid_candidate(segment, match):
    candidate = match.group(0)

    context = segment[
        max(0, match.start() - 120):
        min(len(segment), match.end() + 120)
    ]

    after = segment[match.end():match.end() + 20]

    if re.match(r"\s*%", after):
        return False

    invalid_context = re.compile(
        r"\b(?:"
        r"funding|funded|raised|raising|"
        r"investment|investors|valuation|"
        r"revenue|sales volume|"
        r"active users|registered users|"
        r"active communities|daily visitors|"
        r"million|billion|"
        r"401\s*\(?k|"
        r"years?\s+of\s+experience|"
        r"\d+\s*\+\s*years?\s+experience|"
        r"consecutive days?|"
        r"vacation days?|"
        r"paid time off|paid leave|parental leave|"
        r"relocation reimbursement|"
        r"reimbursement|reimbursements|"
        r"advertising budget|ad budgets?|"
        r"conference budget|wellness budget|"
        r"employer contribution|"
        r"retirement contribution|"
        r"pension contribution|"
        r"contribution equal to|"
        r"matching contribution|"
        r"closing\s+(?:a|an)\s+"
        r")\b",
        re.I,
    )

    if invalid_context.search(context):
        return False

    if not has_salary_indicator(
        segment,
        candidate,
        match.start(),
        match.end(),
    ):
        return False

    if re.match(r"\s*(?:million|billion|[mb])\b", after, re.I):
        return False

    return True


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

    segments = split_salary_segments(text)

    # Priorité aux fourchettes, puis aux montants isolés.
    for segment in segments:

        candidates = []

        for match in RANGE_PATTERN.finditer(segment):
            candidates.append((match.start(), match, "range"))

        for match in SINGLE_PATTERN.finditer(segment):
            candidates.append((match.start(), match, "single"))

        candidates.sort(
            key=lambda item: (
                item[0],
                0 if item[2] == "range" else 1,
            )
        )

        for _, match, candidate_type in candidates:

            if not is_valid_candidate(segment, match):
                continue

            candidate = match.group(0).strip()

            currency = detect_currency(candidate)

            period = detect_period(segment)

            if candidate_type == "range":

                first = extract_amount(match.group("first"))
                second = extract_amount(match.group("second"))

                if first is None or second is None:
                    continue

                salary_min = min(first, second)
                salary_max = max(first, second)

            else:

                amount = extract_amount(match.group("amount"))

                if amount is None:
                    continue

                # Pour un montant isolé, on exige une borne
                # explicitement indiquée pour ne pas inventer
                # une fourchette.
                before = segment[:match.start()]

                lower_bound = bool(LOWER_BOUND.search(before))
                upper_bound = bool(UPPER_BOUND.search(before))

                if match.group("plus") or lower_bound:
                    salary_min = amount
                    salary_max = None

                elif upper_bound:
                    salary_min = None
                    salary_max = amount

                else:
                    salary_min = amount
                    salary_max = amount

            result["salary"] = candidate
            result["salary_min"] = salary_min
            result["salary_max"] = salary_max
            result["salary_currency"] = currency
            result["salary_period"] = period

            return result

    return result
