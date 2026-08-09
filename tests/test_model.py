import os

import pandas as pd
import pytest
from predict import load_artifacts, predict_url

MODELS_DIR = os.path.join(os.path.dirname(__file__), "..", "models")
PROCESSED_CSV = os.path.join(os.path.dirname(__file__), "..", "data", "processed", "phishing_features.csv")

pytestmark = pytest.mark.skipif(
    not os.path.exists(os.path.join(MODELS_DIR, "best_model.joblib")),
    reason="Trained model artifacts not found - run `python src/train.py` first",
)


@pytest.fixture(scope="module")
def artifacts():
    return load_artifacts(MODELS_DIR)


def test_artifacts_load_successfully(artifacts):
    model, scaler, model_info = artifacts
    assert model is not None
    assert scaler is not None
    assert "production_model" in model_info


def test_predict_returns_expected_shape(artifacts):
    model, scaler, model_info = artifacts
    result = predict_url("https://www.google.com", model, scaler, model_info)
    assert result["label"] in ("Phishing", "Legitimate")
    assert 0.0 <= result["phishing_probability"] <= 1.0
    assert abs(result["phishing_probability"] + result["legitimate_probability"] - 1.0) < 1e-6


def test_predict_raises_on_empty_url(artifacts):
    model, scaler, model_info = artifacts
    with pytest.raises(ValueError):
        predict_url("", model, scaler, model_info)


def test_predict_raises_on_whitespace_url(artifacts):
    model, scaler, model_info = artifacts
    with pytest.raises(ValueError):
        predict_url("   ", model, scaler, model_info)


def test_obviously_suspicious_url_scores_higher_than_clean_domain(artifacts):
    """Smoke test, not a correctness guarantee: an IP-hosted URL stuffed
    with credential-harvest keywords on a throwaway TLD should score as
    more phishing-like than a bare, well-known domain."""
    model, scaler, model_info = artifacts
    suspicious = predict_url(
        "http://192.168.7.4/secure-login-verify-account-update.tk/confirm", model, scaler, model_info
    )
    clean = predict_url("https://www.wikipedia.org", model, scaler, model_info)
    assert suspicious["phishing_probability"] > clean["phishing_probability"]


def test_model_achieves_reasonable_accuracy_on_held_out_test_split(artifacts):
    """Regression guard: fail loudly if a future retrain tanks test accuracy."""
    if not os.path.exists(PROCESSED_CSV):
        pytest.skip("Processed dataset not found - run `python src/data_prep.py` first")

    model, scaler, model_info = artifacts
    test_df = pd.read_csv(PROCESSED_CSV)
    test_df = test_df[test_df["split"] == "test"]

    correct = 0
    for _, row in test_df.iterrows():
        result = predict_url(row["url"], model, scaler, model_info)
        predicted = 1 if result["label"] == "Phishing" else 0
        correct += int(predicted == row["label"])

    accuracy = correct / len(test_df)
    assert accuracy > 0.75, f"Test accuracy dropped to {accuracy:.3f}"
