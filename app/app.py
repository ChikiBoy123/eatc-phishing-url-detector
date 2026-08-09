"""
Phishing URL Detector - Streamlit web application.

EATC Assignment 2 (Emerging AI Trends in Cybersecurity).
Author: Louis Vanhoucke (S10266929F)

Run locally with:
    streamlit run app/app.py
"""

import os
import sys

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

APP_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.join(APP_DIR, "..")
SRC_DIR = os.path.join(ROOT_DIR, "src")
ASSETS_DIR = os.path.join(ROOT_DIR, "reports_assets")
sys.path.insert(0, SRC_DIR)

from explain import explain_risk_factors  # noqa: E402
from predict import load_artifacts, predict_url  # noqa: E402

st.set_page_config(
    page_title="Phishing URL Detector",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

EXAMPLE_URLS = {
    "Suspicious example (IP host + free TLD)": "http://192.168.7.4/secure-login-verify-account.tk/confirm",
    "Suspicious example (brand impersonation)": "http://paypal.com-account-verify.xyz/signin",
    "Legitimate example (Wikipedia)": "https://www.wikipedia.org/wiki/Phishing",
    "Legitimate example (Google Search)": "https://www.google.com/search?q=cybersecurity",
}


@st.cache_resource(show_spinner="Loading trained model...")
def get_artifacts():
    return load_artifacts()


def render_verdict(result: dict):
    label = result["label"]
    proba = result["phishing_probability"]

    if label == "Phishing":
        st.error(f"### 🚨 Verdict: **PHISHING** ({proba * 100:.1f}% phishing probability)")
    else:
        st.success(f"### ✅ Verdict: **LEGITIMATE** ({(1 - proba) * 100:.1f}% legitimate probability)")

    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=proba * 100,
        number={"suffix": "%"},
        title={"text": "Phishing Probability"},
        gauge={
            "axis": {"range": [0, 100]},
            "bar": {"color": "#E63946" if proba >= 0.5 else "#2E86AB"},
            "steps": [
                {"range": [0, 40], "color": "#d4edda"},
                {"range": [40, 60], "color": "#fff3cd"},
                {"range": [60, 100], "color": "#f8d7da"},
            ],
            "threshold": {
                "line": {"color": "black", "width": 3},
                "thickness": 0.8,
                "value": 50,
            },
        },
    ))
    fig.update_layout(height=280, margin=dict(l=20, r=20, t=50, b=10))
    st.plotly_chart(fig, use_container_width=True)


def render_risk_factors(result: dict):
    reasons = explain_risk_factors(result["url"], result["features"])
    st.subheader("Why this verdict?")
    if reasons:
        for r in reasons:
            st.markdown(f"- ⚠️ {r}")
    else:
        st.markdown("- ✅ No major heuristic red flags detected in the URL's structure.")
    st.caption(
        "These are human-readable explanations of common phishing patterns present in "
        "the URL. The model's actual prediction is a learned combination of **all 27** "
        "engineered features, not just the ones listed here."
    )


def render_feature_table(features: dict):
    with st.expander("🔬 View all extracted features"):
        df = pd.DataFrame(features.items(), columns=["Feature", "Value"])
        st.dataframe(df, use_container_width=True, hide_index=True)


def scan_tab():
    st.subheader("🔎 Scan a URL")
    st.write(
        "Paste any URL below and the model will estimate the probability that it is a "
        "phishing site, based purely on the URL's text — no page content is fetched."
    )

    cols = st.columns(4)
    for i, (label, sample_url) in enumerate(EXAMPLE_URLS.items()):
        if cols[i].button(label, use_container_width=True):
            st.session_state["url_input"] = sample_url

    url = st.text_input(
        "URL to scan",
        key="url_input",
        placeholder="e.g. http://192.168.1.1/paypal-verify-account.tk",
    )
    scan_clicked = st.button("Scan URL", type="primary")

    if scan_clicked or url:
        if not url or not url.strip():
            st.warning("Please enter a URL to scan.")
            return
        model, scaler, model_info = get_artifacts()
        try:
            result = predict_url(url, model, scaler, model_info)
        except ValueError as e:
            st.warning(str(e))
            return

        left, right = st.columns([1, 1])
        with left:
            render_verdict(result)
        with right:
            render_risk_factors(result)
        render_feature_table(result["features"])


def batch_tab():
    st.subheader("📁 Batch Scan")
    st.write(
        "Upload a CSV file containing a column named `url` (or `URL`) to score many "
        "URLs at once. Useful for triaging a list of links from an email, log file, or "
        "browser history export."
    )
    uploaded = st.file_uploader("Upload CSV", type=["csv"])

    if uploaded is not None:
        try:
            df = pd.read_csv(uploaded)
        except Exception as e:
            st.error(f"Could not read CSV: {e}")
            return

        url_col = next((c for c in df.columns if c.lower() == "url"), None)
        if url_col is None:
            st.error("CSV must contain a column named 'url'.")
            return

        model, scaler, model_info = get_artifacts()
        with st.spinner(f"Scanning {len(df)} URLs..."):
            labels, probas = [], []
            for u in df[url_col].astype(str):
                try:
                    r = predict_url(u, model, scaler, model_info)
                    labels.append(r["label"])
                    probas.append(round(r["phishing_probability"], 4))
                except ValueError:
                    labels.append("Invalid/empty")
                    probas.append(None)

        df["prediction"] = labels
        df["phishing_probability"] = probas

        n_phishing = (df["prediction"] == "Phishing").sum()
        n_legit = (df["prediction"] == "Legitimate").sum()
        c1, c2, c3 = st.columns(3)
        c1.metric("Total URLs", len(df))
        c2.metric("Flagged Phishing", int(n_phishing))
        c3.metric("Flagged Legitimate", int(n_legit))

        st.dataframe(df, use_container_width=True, hide_index=True)
        st.download_button(
            "⬇️ Download results as CSV",
            data=df.to_csv(index=False).encode("utf-8"),
            file_name="phishing_scan_results.csv",
            mime="text/csv",
        )


def performance_tab():
    st.subheader("📊 Model Performance")

    _, _, model_info = get_artifacts()
    metrics = model_info["test_metrics"]
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Accuracy", f"{metrics['accuracy'] * 100:.1f}%")
    c2.metric("Precision", f"{metrics['precision'] * 100:.1f}%")
    c3.metric("Recall", f"{metrics['recall'] * 100:.1f}%")
    c4.metric("F1 Score", f"{metrics['f1'] * 100:.1f}%")
    c5.metric("ROC-AUC", f"{metrics['roc_auc'] * 100:.1f}%")
    st.caption(
        f"Production model: **{model_info['production_model']}**, evaluated on a "
        "held-out test set never used during training or hyperparameter selection."
    )

    comparison_csv = os.path.join(ROOT_DIR, "models", "model_comparison.csv")
    if os.path.exists(comparison_csv):
        st.markdown("#### All candidate models")
        st.dataframe(pd.read_csv(comparison_csv), use_container_width=True, hide_index=True)

    st.markdown("#### Evaluation charts")
    chart_cols = st.columns(2)
    chart_files = [
        ("model_comparison.png", "Model comparison across metrics"),
        ("roc_curves.png", "ROC curve comparison"),
        ("confusion_matrices.png", "Confusion matrices (test set)"),
        ("feature_importance_xgb.png", "XGBoost feature importance"),
    ]
    for i, (fname, caption) in enumerate(chart_files):
        path = os.path.join(ASSETS_DIR, fname)
        if os.path.exists(path):
            chart_cols[i % 2].image(path, caption=caption, use_column_width=True)


def about_tab():
    st.subheader("ℹ️ About this project")
    st.markdown(
        """
**Problem.** Phishing URLs remain one of the most common initial-access vectors in
cybersecurity incidents. This project builds an AI-powered web application that
classifies a URL as **phishing** or **legitimate** using only lexical and structural
properties of the URL string itself — no page content is downloaded and no third-party
threat-intel service is queried, so the tool works instantly and offline.

**Dataset.** 3,000 labelled URLs (balanced 50/50), a curated subset of the Kaggle
["Phishing Site URLs"](https://www.kaggle.com/datasets/taruntiwarihp/phishing-site-urls)
dataset, distributed via Hugging Face as
[`shawhin/phishing-site-classification`](https://huggingface.co/datasets/shawhin/phishing-site-classification).

**Feature engineering.** 27 features are extracted per URL — length statistics,
character-class counts, IP-literal hostnames, URL-shortener detection, suspicious
TLDs, credential-harvesting keywords, subdomain counts, hostname entropy, and more.
See `src/features.py`.

**Modelling.** Four models were trained and compared on an identical held-out test
split: Logistic Regression, Random Forest, XGBoost, and a Keras feed-forward neural
network (deep learning). The best-performing classical model (by F1 score) is used
in this app; see the **Model Performance** tab for the full comparison.

**Limitations.** This is an academic prototype, not a production security control.
It only sees the URL string — it cannot detect phishing pages hosted on compromised
but otherwise "clean-looking" legitimate domains, and it has no visibility into page
content, certificates, or domain age/reputation. Predictions should support, not
replace, human judgement.

**Tech stack.** Python, scikit-learn, XGBoost, TensorFlow/Keras, Streamlit, Plotly.

---
Built for **EATC Assignment 2 — Emerging AI Trends in Cybersecurity** (SIT, Diploma in
Cybersecurity & Digital Forensics). Author: Louis Vanhoucke (S10266929F).
"""
    )


def main():
    st.sidebar.title("🛡️ Phishing URL Detector")
    st.sidebar.write(
        "AI-powered web app that flags phishing URLs from lexical/structural "
        "features alone."
    )
    try:
        _, _, model_info = get_artifacts()
        st.sidebar.success(f"Model loaded: **{model_info['production_model']}**")
        st.sidebar.metric("Test F1 score", f"{model_info['test_metrics']['f1'] * 100:.1f}%")
    except FileNotFoundError:
        st.sidebar.error(
            "Trained model artifacts not found. Run `python src/data_prep.py` then "
            "`python src/train.py` before launching the app."
        )
        st.stop()

    st.sidebar.markdown("---")
    st.sidebar.caption(
        "⚠️ Educational prototype for EATC Assignment 2. Not a production security tool."
    )

    st.title("Phishing URL Detector")
    tab1, tab2, tab3, tab4 = st.tabs(
        ["🔎 Scan a URL", "📁 Batch Scan", "📊 Model Performance", "ℹ️ About"]
    )
    with tab1:
        scan_tab()
    with tab2:
        batch_tab()
    with tab3:
        performance_tab()
    with tab4:
        about_tab()


if __name__ == "__main__":
    main()
