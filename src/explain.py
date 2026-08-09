"""
Turns the engineered feature values for a single URL into short,
human-readable risk-factor explanations for the app's "why this verdict"
panel. Kept separate from app.py so the explanation logic can be unit
tested like everything else.
"""

from urllib.parse import urlparse


def _tld_of(url: str) -> str:
    parsed = urlparse(url if "://" in url else "http://" + url)
    host = parsed.hostname or ""
    parts = host.split(".")
    return parts[-1] if len(parts) >= 2 else ""


def explain_risk_factors(url: str, features: dict) -> list[str]:
    """Return a list of plain-English risk factors present in this URL.

    An empty list means none of the heuristic red flags were triggered
    (the model may still disagree - this list is explanatory, not the
    model's actual decision boundary).
    """
    reasons = []

    if features["has_ip_host"]:
        reasons.append(
            "The domain is a raw IP address instead of a real domain name — "
            "legitimate organisations essentially never link this way."
        )
    if features["uses_url_shortener"]:
        reasons.append(
            "Uses a URL-shortening service, which hides the true destination "
            "until after you click."
        )
    if features["suspicious_tld"]:
        tld = _tld_of(url)
        reasons.append(
            f"Uses the '.{tld}' top-level domain, which is disproportionately "
            "associated with free, throwaway phishing infrastructure."
        )
    if features["has_at_symbol"]:
        reasons.append(
            "Contains an '@' symbol — a classic trick where everything before "
            "the '@' is decorative and the browser actually navigates to what "
            "comes after it."
        )
    if features["has_https_token_in_path"]:
        reasons.append(
            "The word 'https' appears outside the actual protocol prefix, "
            "mimicking a security cue to look trustworthy."
        )
    if features["suspicious_keyword_count"] > 0:
        n = features["suspicious_keyword_count"]
        reasons.append(
            f"Contains {n} credential-harvesting trigger word(s) such as "
            "'login', 'verify', 'account', or 'secure'."
        )
    if features["has_double_slash_redirect"]:
        reasons.append(
            "Contains an unexpected '//' later in the URL, sometimes used to "
            "silently redirect to a different host."
        )
    if features["url_length"] > 75:
        reasons.append(
            "Unusually long URL — often used to bury suspicious tokens or "
            "obscure the real destination."
        )
    if features["hostname_entropy"] > 3.6:
        reasons.append(
            "The domain name looks randomly generated (high character "
            "entropy), typical of auto-generated phishing infrastructure."
        )
    if features["num_subdomains"] >= 3:
        reasons.append(
            "Excessive number of subdomains — a common way to make a fake "
            "domain look like it belongs to a trusted brand "
            "(e.g. paypal.com.verify-account.example.tk)."
        )

    return reasons
