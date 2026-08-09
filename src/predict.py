"""
Shared inference logic used by both the Streamlit app and the test suite,
so there is exactly one code path between "trained model" and "prediction
shown to a user" -- no risk of the app silently drifting from what was
evaluated in training.
"""

import json
import os

import joblib
import pandas as pd

from features import FEATURE_NAMES, extract_url_features

MODELS_DIR = os.path.join(os.path.dirname(__file__), "..", "models")


def load_artifacts(models_dir: str = MODELS_DIR):
    """Load the production model, scaler, and model metadata."""
    model = joblib.load(os.path.join(models_dir, "best_model.joblib"))
    scaler = joblib.load(os.path.join(models_dir, "scaler.joblib"))
    with open(os.path.join(models_dir, "model_info.json")) as f:
        model_info = json.load(f)
    return model, scaler, model_info


def predict_url(url: str, model, scaler, model_info: dict) -> dict:
    """Score a single URL and return the label, probability, and features.

    Raises ValueError for blank/whitespace-only input so callers (the
    Streamlit app) can show a clean validation message instead of a
    confusing prediction on empty data.
    """
    if not url or not url.strip():
        raise ValueError("URL must not be empty")

    features = extract_url_features(url)
    feature_df = pd.DataFrame([features], columns=FEATURE_NAMES)

    if model_info.get("uses_scaled_features"):
        X = scaler.transform(feature_df)
    else:
        X = feature_df

    proba_phishing = float(model.predict_proba(X)[0, 1])
    label = "Phishing" if proba_phishing >= 0.5 else "Legitimate"

    return {
        "url": url.strip(),
        "label": label,
        "phishing_probability": proba_phishing,
        "legitimate_probability": 1.0 - proba_phishing,
        "features": features,
    }
