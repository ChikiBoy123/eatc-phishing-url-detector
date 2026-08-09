# 🛡️ Phishing URL Detector

An AI-powered web application that classifies a URL as **phishing** or **legitimate**
using only the text of the URL itself — no page content is downloaded and no
external threat-intelligence service is queried, so predictions are instant and
work fully offline.

Built for **EATC Assignment 2 — Emerging AI Trends in Cybersecurity** (School of
InfoComm Technology, Diploma in Cybersecurity & Digital Forensics, Year 3 Semester 5).

| | |
|---|---|
| **Author** | Louis Vanhoucke (S10266929F) |
| **Submission** | Solo team |
| **Live app** | _add your Streamlit Cloud URL here after deploying (see [Deployment](#deploying-to-streamlit-cloud) below)_ |

---

## 1. What this app does

You paste a URL into the app and it tells you, in under a second:

1. **Verdict** — Phishing or Legitimate, with a probability gauge.
2. **Why** — a plain-English list of the specific red flags found in the URL
   (e.g. "uses a raw IP address instead of a domain", "contains a credential-harvesting
   keyword", "registered on a high-risk free top-level domain").
3. **Full feature breakdown** — all 27 engineered features the model actually saw.

It also supports:

- **Batch scanning** — upload a CSV of URLs and download a scored CSV back.
- **Model performance dashboard** — accuracy/precision/recall/F1/ROC-AUC, confusion
  matrices, ROC curves and feature importance for every model that was trained and
  compared, not just the one in production.

## 2. Problem & motivation

Malicious URLs — particularly phishing links — remain one of the most common initial
access vectors used in cybersecurity incidents, from credential theft to ransomware
delivery. A lightweight, self-contained classifier that can score a URL with zero
network calls is useful as a first-line triage tool (e.g. plugged into an email
gateway, a browser extension, or a SOC analyst's link-triage workflow) precisely
*because* it doesn't depend on live page fetches, WHOIS lookups, or a third-party
reputation API that can be slow, rate-limited, or blocked.

## 3. Dataset

- **Source:** [`shawhin/phishing-site-classification`](https://huggingface.co/datasets/shawhin/phishing-site-classification)
  on Hugging Face — a curated, pre-split subset of the Kaggle
  [Phishing Site URLs](https://www.kaggle.com/datasets/taruntiwarihp/phishing-site-urls)
  dataset.
- **Size:** 3,000 URLs, perfectly balanced (1,500 phishing / 1,500 legitimate).
- **Splits:** 2,100 train / 450 validation / 450 test (test set never touched during
  training or model selection).
- **Columns:** `text` (raw URL string), `labels` (0 = legitimate, 1 = phishing).
- **License:** ODbL (Open Database License).

The raw parquet files are in [`data/raw/`](data/raw). Run [`src/data_prep.py`](src/data_prep.py)
to regenerate the engineered feature dataset at `data/processed/phishing_features.csv`
plus the EDA charts in [`reports_assets/`](reports_assets).

## 4. Feature engineering

All 27 features in [`src/features.py`](src/features.py) are computed purely from the
URL string — the exact same function runs during training and inside the deployed
app, so there is no train/inference skew. Highlights:

- Length & character-class statistics (URL/hostname/path length, digit ratio, special
  character count, longest token)
- Structural red flags: IP-literal hostname, `@` symbol trick, `https` token stuffed
  outside the real scheme, unexpected `//` redirect, excessive subdomains
- Known-bad patterns: URL-shortener domains, high-risk free TLDs (`.tk`, `.xyz`, `.top`, …),
  credential-harvesting keywords (`login`, `verify`, `secure`, …)
- Hostname Shannon entropy (flags randomly generated, DGA-style domains)

## 5. Modelling

Four models were trained on identical train/val/test splits and compared on the
**held-out test set**:

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---|---|---|---|---|
| Logistic Regression | 73.1% | 79.0% | 64.2% | 70.8% | 81.6% |
| Random Forest | 84.4% | 88.8% | 79.5% | 83.9% | 92.7% |
| **XGBoost (production)** | **87.1%** | **89.4%** | **84.7%** | **87.0%** | **93.6%** |
| Keras MLP (deep learning) | 83.3% | 83.8% | 83.4% | 83.6% | 91.8% |

**XGBoost** was selected as the production model (highest test F1). The Keras MLP —
a small feed-forward artificial neural network with two hidden layers and dropout —
was trained and evaluated for comparison to satisfy the assignment's deep-learning
requirement, but a boosted-tree model outperforms it here, which is unsurprising: on
small (~2K rows), low-dimensional (27 features) tabular data, gradient-boosted trees
routinely beat deep learning, which needs far more data to earn its extra capacity.
This comparison and the reasoning behind picking XGBoost for production is written up
in full in the report (Section: Modelling Process).

All evaluation charts (confusion matrices, ROC curves, feature importance, training
curves) are in [`reports_assets/`](reports_assets) and are shown live in the app's
**Model Performance** tab.

**Note on `is_https` / `starts_with_www`:** many URLs in the source dataset omit the
`http(s)://` scheme entirely, so these two features carry less signal than in a
real-world crawl where scheme is always present — a limitation discussed further in
the report's Reflection section.

## 6. Application architecture

```
User enters URL
      │
      ▼
extract_url_features()   (src/features.py — pure string parsing, no I/O)
      │
      ▼
predict_url()             (src/predict.py — loads model+scaler once, cached)
      │
      ▼
explain_risk_factors()    (src/explain.py — turns features into plain English)
      │
      ▼
Streamlit UI              (app/app.py — verdict, gauge, explanation, feature table)
```

The app is deliberately split into small, independently testable modules
(`features.py`, `predict.py`, `explain.py`) rather than one monolithic `app.py`, so
the model logic can be unit tested without spinning up Streamlit at all — see
[`tests/`](tests).

**Why the deployed app doesn't use the Keras model:** `requirements.txt` (used for
the live deployment) intentionally excludes TensorFlow, matplotlib and seaborn, which
are training-only dependencies moved to `requirements-dev.txt`. This keeps the
Streamlit Cloud build fast and the app's memory footprint small, while the classical
model (XGBoost) already outperforms the neural network on this dataset — so nothing
is lost by leaving TensorFlow out of production.

## 7. Project structure

```
EATC Assignment/
├── app/
│   └── app.py                     # Streamlit app (entry point for deployment)
├── src/
│   ├── features.py                # URL → 27 engineered features (shared)
│   ├── explain.py                 # features → human-readable risk factors
│   ├── predict.py                 # shared inference logic (app + tests)
│   ├── data_prep.py                # builds processed dataset + EDA charts
│   └── train.py                   # trains & evaluates all 4 models
├── data/
│   ├── raw/                       # original parquet splits (train/val/test)
│   └── processed/                 # engineered feature CSV
├── models/                        # trained model artifacts + metrics (generated)
├── reports_assets/                # EDA + evaluation charts (generated)
├── tests/                         # pytest unit tests (30 tests)
├── report/                        # written assignment report (.docx)
├── slides/                        # presentation slides (.pptx)
├── requirements.txt                # lean runtime deps for the deployed app
├── requirements-dev.txt            # + TensorFlow/matplotlib/pytest for training
├── .streamlit/config.toml          # app theme + server config
└── README.md
```

## 8. Running locally

Requires Python 3.10–3.12 (TensorFlow does not yet support 3.13+).

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows
pip install -r requirements-dev.txt

# 1. Build the processed dataset + EDA charts
python src/data_prep.py

# 2. Train all 4 models and select the production model
python src/train.py

# 3. Run the tests
pytest tests/ -v

# 4. Launch the app
streamlit run app/app.py
```

The app will open at `http://localhost:8501`.

## 9. Deploying to Streamlit Community Cloud

1. Push this repository to GitHub (public or private).
2. Make sure `models/` (the trained artifacts: `best_model.joblib`, `scaler.joblib`,
   `model_info.json`, `model_comparison.csv`) and `reports_assets/` (the PNG charts)
   are committed — the app reads them directly, it does not retrain on startup.
3. Go to [share.streamlit.io](https://share.streamlit.io), sign in with GitHub, and
   click **New app**.
4. Select this repository and branch, set **Main file path** to `app/app.py`.
5. Streamlit Cloud automatically installs from `requirements.txt` at the repo root —
   no extra configuration needed (it will *not* install `requirements-dev.txt`,
   which is intentional; see Section 6).
6. Click **Deploy**. First build takes 2–5 minutes.
7. Copy the resulting `https://<your-app>.streamlit.app` URL into Section 1 of this
   README and into the report's Deployment section.

Full step-by-step screenshots and troubleshooting notes are in the written report
(Section: Application Deployment).

## 10. Testing

30 pytest unit tests across three files:

- `tests/test_features.py` (18 tests) — edge cases for the feature extractor: empty
  strings, IP hosts, shorteners, suspicious TLDs, missing scheme, entropy bounds, etc.
- `tests/test_explain.py` (6 tests) — risk-factor explanations trigger on the right
  patterns and stay silent on clean URLs.
- `tests/test_model.py` (6 tests) — trained artifacts load correctly, predictions are
  well-formed probabilities, empty input raises a clean error, and a regression guard
  fails loudly if a future retrain drops test accuracy below 75%.

```bash
pytest tests/ -v
```

## 11. Limitations & future improvements

- **Lexical-only signal.** The model cannot see page content, TLS certificate
  details, domain age, or hosting reputation — a phishing page hosted on a
  compromised-but-legitimate-looking domain can evade it.
- **Dataset scale.** 3,000 URLs is enough to demonstrate the pipeline convincingly
  but a production system would benefit from training on the full 549K-row source
  corpus (or a continuously updated feed such as PhishTank/OpenPhish).
- **Scheme inconsistency** in the source data weakens the `is_https`/`starts_with_www`
  signals, as noted in Section 5.
- **Future work:** add a character-level/transformer text model (e.g. a small BERT
  fine-tune) as a fifth candidate, add SHAP-based per-prediction explanations instead
  of hand-written heuristic rules, and retrain periodically on fresh phishing feeds.

## 12. Academic integrity note

This is a solo submission (team of 1) for EATC Assignment 2. Dataset is a third-party
public dataset properly cited above; all code in `src/`, `app/`, and `tests/` was
written for this assignment.
