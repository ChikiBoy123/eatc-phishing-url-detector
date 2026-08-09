"""
URL lexical/host feature engineering for phishing URL detection.

Every feature here is computed purely from the URL string itself (no DNS,
WHOIS, or live page fetch), so the exact same function can be used offline
during model training and at inference time inside the deployed Streamlit
app -- the app never needs network access to score a URL.

Import `FEATURE_NAMES` to get the fixed column order used everywhere else
in the project (data prep, training, and the app all import from here so
the feature set can never drift out of sync).
"""

import math
import re
from collections import Counter
from urllib.parse import urlparse

# Domains known to be free/abused URL-shortening services. A shortened link
# hides the real destination, which is a classic phishing evasion trick.
SHORTENING_SERVICES = {
    "bit.ly", "tinyurl.com", "goo.gl", "ow.ly", "t.co", "is.gd", "buff.ly",
    "adf.ly", "bit.do", "cutt.ly", "rebrand.ly", "shorte.st", "tiny.cc",
    "lnkd.in", "rb.gy", "shorturl.at", "cli.gs", "s.id",
}

# Top-level domains that are cheap/free to register and are disproportionately
# abused for phishing campaigns (based on published phishing TLD-abuse reports).
SUSPICIOUS_TLDS = {
    "tk", "ml", "ga", "cf", "gq", "xyz", "top", "work", "click", "loan",
    "gdn", "men", "date", "racing", "review", "party", "trade", "download",
}

# Words that disproportionately appear in phishing URLs (credential-harvest
# lures, urgency cues, brand-impersonation bait words).
SUSPICIOUS_KEYWORDS = [
    "login", "verify", "account", "update", "secure", "banking", "confirm",
    "signin", "webscr", "ebayisapi", "password", "suspend", "urgent",
    "billing", "invoice", "unlock", "limited", "security", "alert",
    "wallet", "reset", "authenticate",
]

SPECIAL_CHARS = set("@%=&?#!$^*()+{}[]|\\;:'\",<>~`")

IPV4_RE = re.compile(r"^(?:\d{1,3}\.){3}\d{1,3}$")

FEATURE_NAMES = [
    "url_length",
    "hostname_length",
    "path_length",
    "num_dots_url",
    "num_dots_hostname",
    "num_hyphens",
    "num_underscores",
    "num_slashes",
    "num_digits",
    "digit_ratio",
    "num_special_chars",
    "has_at_symbol",
    "has_ip_host",
    "num_subdomains",
    "has_https_token_in_path",
    "uses_url_shortener",
    "suspicious_tld",
    "suspicious_keyword_count",
    "num_query_params",
    "has_port",
    "hostname_entropy",
    "longest_word_length",
    "path_depth",
    "has_double_slash_redirect",
    "digit_letter_ratio_hostname",
]


def _shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    counts = Counter(s)
    length = len(s)
    return -sum((c / length) * math.log2(c / length) for c in counts.values())


def _ensure_scheme(url: str) -> str:
    if re.match(r"^[a-zA-Z][a-zA-Z0-9+\-.]*://", url):
        return url
    return "http://" + url


def extract_url_features(url: str) -> dict:
    """Return an ordered dict of engineered features for a single URL string.

    Accepts URLs with or without a scheme (e.g. both "http://a.com" and
    "a.com/path" are handled), matching the raw format found in the
    training dataset.
    """
    raw = (url or "").strip()
    temp_parsed = urlparse(_ensure_scheme(raw))

    temp_parsed = urlparse(_ensure_scheme(raw))

# Normalize root URLs so example.com and example.com/ are treated identically
# by converting both to the trailing-slash form.
    if (
        temp_parsed.path in ("", "/")
        and not temp_parsed.query
        and not temp_parsed.fragment
        and not raw.endswith("/")
    ):
        raw = raw + "/"

    had_scheme = bool(re.match(r"^[a-zA-Z][a-zA-Z0-9+\-.]*://", raw))
    parsed = urlparse(_ensure_scheme(raw))

    hostname = parsed.hostname or ""
    path = parsed.path or ""
    query = parsed.query or ""

    labels = hostname.split(".") if hostname else []
    tld = labels[-1].lower() if len(labels) >= 2 else ""
    num_subdomains = max(len(labels) - 2, 0) if len(labels) >= 2 else 0

    words = re.split(r"[^a-zA-Z0-9]+", raw)
    words = [w for w in words if w]
    longest_word_length = max((len(w) for w in words), default=0)

    hostname_digits = sum(c.isdigit() for c in hostname)
    hostname_letters = sum(c.isalpha() for c in hostname)

    # "https" appearing somewhere other than the scheme itself is a common
    # trick, e.g. http://paypal.com-secure-https-login.tk/
    after_scheme = raw.split("://", 1)[1] if "://" in raw else raw
    has_https_token_in_path = int("https" in after_scheme.lower())

    features = {
        "url_length": len(raw),
        "hostname_length": len(hostname),
        "path_length": len(path),
        "num_dots_url": raw.count("."),
        "num_dots_hostname": hostname.count("."),
        "num_hyphens": raw.count("-"),
        "num_underscores": raw.count("_"),
        "num_slashes": raw.count("/"),
        "num_digits": sum(c.isdigit() for c in raw),
        "digit_ratio": (sum(c.isdigit() for c in raw) / len(raw)) if raw else 0.0,
        "num_special_chars": sum(1 for c in raw if c in SPECIAL_CHARS),
        "has_at_symbol": int("@" in raw),
        "has_ip_host": int(bool(IPV4_RE.match(hostname))),
        "num_subdomains": num_subdomains,
        "is_https": int(had_scheme and parsed.scheme == "https"),
        "has_https_token_in_path": has_https_token_in_path,
        "uses_url_shortener": int(hostname.lower() in SHORTENING_SERVICES),
        "suspicious_tld": int(tld in SUSPICIOUS_TLDS),
        "suspicious_keyword_count": sum(
            1 for kw in SUSPICIOUS_KEYWORDS if kw in raw.lower()
        ),
        "num_query_params": (query.count("&") + 1) if query else 0,
        "has_port": int(parsed.port is not None),
        "hostname_entropy": round(_shannon_entropy(hostname), 4),
        "longest_word_length": longest_word_length,
        "starts_with_www": int(hostname.lower().startswith("www.")),
        "path_depth": len([p for p in path.split("/") if p]),
        "has_double_slash_redirect": int("//" in after_scheme.rstrip("/")),
        "digit_letter_ratio_hostname": (
            hostname_digits / hostname_letters if hostname_letters else 0.0
        ),
    }

    # Guarantee stable column order regardless of dict insertion order.
    return {name: features[name] for name in FEATURE_NAMES}
