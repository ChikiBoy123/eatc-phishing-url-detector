from explain import explain_risk_factors
from features import extract_url_features


def test_clean_url_has_few_or_no_risk_factors():
    url = "https://www.wikipedia.org/wiki/Phishing"
    reasons = explain_risk_factors(url, extract_url_features(url))
    assert len(reasons) <= 1


def test_ip_host_triggers_reason():
    url = "http://192.168.1.5/login"
    reasons = explain_risk_factors(url, extract_url_features(url))
    assert any("IP address" in r for r in reasons)


def test_shortener_triggers_reason():
    url = "http://bit.ly/abc123"
    reasons = explain_risk_factors(url, extract_url_features(url))
    assert any("shortening" in r for r in reasons)


def test_suspicious_tld_triggers_reason():
    url = "http://free-prize-claim.tk"
    reasons = explain_risk_factors(url, extract_url_features(url))
    assert any("top-level domain" in r for r in reasons)


def test_at_symbol_triggers_reason():
    url = "http://real-bank.com@phish.tk/login"
    reasons = explain_risk_factors(url, extract_url_features(url))
    assert any("@" in r for r in reasons)


def test_reasons_are_all_strings():
    url = "http://192.168.1.5/secure-login-verify.tk"
    reasons = explain_risk_factors(url, extract_url_features(url))
    assert all(isinstance(r, str) and r for r in reasons)
