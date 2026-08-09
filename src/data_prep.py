"""
Data preparation & EDA for the phishing URL detection project.

Loads the raw train/validation/test parquet splits (Hugging Face
`shawhin/phishing-site-classification`, itself a curated subset of the
Kaggle "Phishing Site URLs" dataset by taruntiwarihp), applies the shared
URL feature-extraction pipeline from `features.py`, saves a single
processed CSV with all engineered features, and produces the EDA charts
used in the report.

Run from the project root:
    python src/data_prep.py
"""

import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from features import FEATURE_NAMES, extract_url_features

RAW_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
PROCESSED_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed")
ASSETS_DIR = os.path.join(os.path.dirname(__file__), "..", "reports_assets")

sns.set_theme(style="whitegrid")
PALETTE = {"Legitimate": "#2E86AB", "Phishing": "#E63946"}


def load_split(name: str) -> pd.DataFrame:
    df = pd.read_parquet(os.path.join(RAW_DIR, f"phishing_{name}.parquet"))
    df = df.rename(columns={"text": "url", "labels": "label"})
    df["split"] = name
    return df


def build_processed_dataset() -> pd.DataFrame:
    frames = [load_split(name) for name in ("train", "val", "test")]
    df = pd.concat(frames, ignore_index=True)

    feature_rows = [extract_url_features(u) for u in df["url"]]
    feature_df = pd.DataFrame(feature_rows, columns=FEATURE_NAMES)

    out = pd.concat([df[["url", "label", "split"]], feature_df], axis=1)
    out["label_name"] = out["label"].map({0: "Legitimate", 1: "Phishing"})
    return out


def run_eda(df: pd.DataFrame) -> None:
    os.makedirs(ASSETS_DIR, exist_ok=True)

    # 1. Class balance per split
    fig, ax = plt.subplots(figsize=(6, 4))
    counts = df.groupby(["split", "label_name"]).size().unstack()
    counts = counts.reindex(["train", "val", "test"])
    counts.plot(kind="bar", ax=ax, color=[PALETTE["Legitimate"], PALETTE["Phishing"]])
    ax.set_title("Class Balance by Split")
    ax.set_xlabel("Split")
    ax.set_ylabel("Number of URLs")
    ax.legend(title="Class")
    plt.xticks(rotation=0)
    plt.tight_layout()
    plt.savefig(os.path.join(ASSETS_DIR, "class_balance.png"), dpi=150)
    plt.close(fig)

    # 2. URL length distribution by class
    fig, ax = plt.subplots(figsize=(6, 4))
    for label_name, color in PALETTE.items():
        subset = df[df["label_name"] == label_name]["url_length"]
        sns.kdeplot(subset, ax=ax, label=label_name, color=color, fill=True, alpha=0.3)
    ax.set_title("URL Length Distribution by Class")
    ax.set_xlabel("URL length (characters)")
    ax.set_xlim(0, 200)
    ax.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(ASSETS_DIR, "url_length_distribution.png"), dpi=150)
    plt.close(fig)

    # 3. Suspicious keyword count by class
    fig, ax = plt.subplots(figsize=(6, 4))
    sns.boxplot(
        data=df, x="label_name", y="suspicious_keyword_count",
        hue="label_name", palette=PALETTE, ax=ax, legend=False,
    )
    ax.set_title("Suspicious Keyword Count by Class")
    ax.set_xlabel("")
    ax.set_ylabel("Suspicious keyword count")
    plt.tight_layout()
    plt.savefig(os.path.join(ASSETS_DIR, "suspicious_keywords_by_class.png"), dpi=150)
    plt.close(fig)

    # 4. Feature correlation heatmap
    fig, ax = plt.subplots(figsize=(11, 9))
    corr = df[FEATURE_NAMES].corr()
    sns.heatmap(corr, cmap="coolwarm", center=0, ax=ax, square=True,
                cbar_kws={"shrink": 0.7}, xticklabels=True, yticklabels=True)
    ax.set_title("Engineered Feature Correlation Matrix")
    plt.xticks(rotation=90, fontsize=7)
    plt.yticks(fontsize=7)
    plt.tight_layout()
    plt.savefig(os.path.join(ASSETS_DIR, "feature_correlation.png"), dpi=150)
    plt.close(fig)

    # 5. Binary/rate feature prevalence by class
    rate_features = [
        "has_ip_host", "uses_url_shortener", "suspicious_tld",
        "is_https", "has_https_token_in_path", "starts_with_www",
    ]
    prevalence = df.groupby("label_name")[rate_features].mean().T
    fig, ax = plt.subplots(figsize=(7, 4.5))
    prevalence.plot(kind="barh", ax=ax, color=[PALETTE["Legitimate"], PALETTE["Phishing"]])
    ax.set_title("Prevalence of Key Indicator Features by Class")
    ax.set_xlabel("Proportion of URLs with feature = 1")
    plt.tight_layout()
    plt.savefig(os.path.join(ASSETS_DIR, "indicator_prevalence.png"), dpi=150)
    plt.close(fig)


def main():
    os.makedirs(PROCESSED_DIR, exist_ok=True)
    df = build_processed_dataset()
    out_path = os.path.join(PROCESSED_DIR, "phishing_features.csv")
    df.to_csv(out_path, index=False)
    print(f"Saved processed dataset: {out_path} ({len(df)} rows, {len(FEATURE_NAMES)} features)")

    run_eda(df)
    print(f"Saved EDA charts to {ASSETS_DIR}")

    print("\nClass balance (overall):")
    print(df["label_name"].value_counts())
    print("\nClass balance by split:")
    print(df.groupby(["split", "label_name"]).size())


if __name__ == "__main__":
    main()
