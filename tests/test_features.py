import math

import pytest
from features import FEATURE_NAMES, extract_url_features


def test_returns_all_features_in_fixed_order():
    result = extract_url_features("https://www.example.com/path?x=1")
    assert list(result.keys()) == FEATURE_NAMES


def test_empty_string_does_not_raise():
    result = extract_url_features("")
    assert result["url_length"] == 0
    assert result["hostname_entropy"] == 0.0


def test_none_like_whitespace_does_not_raise():
    result = extract_url_features("   ")
    assert result["url_length"] == 0


def test_detects_ip_host():
    result = extract_url_features("http://192.168.1.1/login")
    assert result["has_ip_host"] == 1


def test_domain_host_is_not_flagged_as_ip():
    result = extract_url_features("http://www.google.com")
    assert result["has_ip_host"] == 0


def test_detects_url_shortener():
    result = extract_url_features("http://bit.ly/3xYzAbc")
    assert result["uses_url_shortener"] == 1


def test_normal_domain_not_flagged_as_shortener():
    result = extract_url_features("https://www.wikipedia.org/wiki/Phishing")
    assert result["uses_url_shortener"] == 0


def test_detects_suspicious_tld():
    result = extract_url_features("http://freebonus.tk/claim")
    assert result["suspicious_tld"] == 1


def test_common_tld_not_flagged_suspicious():
    result = extract_url_features("http://www.microsoft.com")
    assert result["suspicious_tld"] == 0


def test_detects_at_symbol_trick():
    result = extract_url_features("http://legit-bank.com@evil.tk/login")
    assert result["has_at_symbol"] == 1


def test_counts_suspicious_keywords():
    result = extract_url_features("http://secure-login-verify-account.com/update")
    assert result["suspicious_keyword_count"] >= 4


def test_https_scheme_detected():
    result = extract_url_features("https://example.com")
    assert result["is_https"] == 1


def test_http_scheme_not_https():
    result = extract_url_features("http://example.com")
    assert result["is_https"] == 0


def test_missing_scheme_handled_without_crash():
    result = extract_url_features("example.com/page")
    assert result["hostname_length"] > 0


def test_subdomain_counting():
    single = extract_url_features("http://example.com")
    multi = extract_url_features("http://a.b.c.example.com")
    assert multi["num_subdomains"] > single["num_subdomains"]


def test_digit_ratio_bounds():
    result = extract_url_features("http://111222333.com")
    assert 0.0 <= result["digit_ratio"] <= 1.0


def test_entropy_is_non_negative():
    result = extract_url_features("http://asdkjqwoieuqwoieuqwoieu.com")
    assert result["hostname_entropy"] >= 0.0
    assert not math.isnan(result["hostname_entropy"])


def test_all_feature_values_are_numeric():
    result = extract_url_features("http://test-site.example.com/a/b?x=1&y=2")
    for name, value in result.items():
        assert isinstance(value, (int, float)), f"{name} is not numeric: {value!r}"
