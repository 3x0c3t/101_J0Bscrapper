from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode


TRACKING_PARAMS = {
    "fbclid",
    "gclid",
    "dclid",
    "msclkid",
    "ref",
    "source",
    "campaign",
    "mc_cid",
    "mc_eid",
}


def normalize_url(url):

    if not url:
        return ""

    try:
        parts = urlsplit(url.strip())

        scheme = parts.scheme.lower()
        hostname = (parts.hostname or "").lower()

        if scheme not in ("http", "https") or not hostname:
            return ""

        # Normalize port
        port = parts.port

        if port and not (
            (scheme == "http" and port == 80)
            or (scheme == "https" and port == 443)
        ):
            netloc = f"{hostname}:{port}"
        else:
            netloc = hostname

        # Remove tracking parameters
        query_params = parse_qsl(
            parts.query,
            keep_blank_values=True
        )

        filtered_params = [
            (key, value)
            for key, value in query_params
            if not key.lower().startswith("utm_")
            and key.lower() not in TRACKING_PARAMS
        ]

        # Stable parameter ordering
        filtered_params.sort()

        query = urlencode(filtered_params)

        path = parts.path.rstrip("/")

        return urlunsplit((
            scheme,
            netloc,
            path,
            query,
            ""
        ))

    except (ValueError, TypeError):
        return ""
