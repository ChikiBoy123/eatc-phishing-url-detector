"""
Model training & evaluation for the phishing URL detection project.

Trains four candidate models on the engineered lexical/host features:
  1. Logistic Regression       - interpretable linear baseline
  2. Random Forest             - bagged tree ensemble
  3. XGBoost                   - boosted tree ensemble
  4. Keras MLP (deep learning) - small feed-forward artificial neural network

All four are evaluated on the same held-out test split with accuracy,
precision, recall, F1 and ROC-AUC, plus confusion matrices and an ROC
curve overlay. The best classical (non-deep-learning) model by test F1 is
saved as the production model used by the Streamlit app, since it keeps
the deployed app's dependency footprint small (no TensorFlow needed on
Streamlit Cloud) -- see the report's Application Architecture section for
the full justification. The Keras model is still trained, evaluated and
saved so its results can be reported and compared.

Run from the project root:
    python src/train.py
"""

import json
import os
import warnings

import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    RocCurveDisplay,
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

from features import FEATURE_NAMES

warnings.filterwarnings("ignore")

PROCESSED_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed")
MODELS_DIR = os.path.join(os.path.dirname(__file__), "..", "models")
ASSETS_DIR = os.path.join(os.path.dirname(__file__), "..", "reports_assets")

RANDOM_STATE = 42
sns.set_theme(style="whitegrid")


def load_splits():
    df = pd.read_csv(os.path.join(PROCESSED_DIR, "phishing_features.csv"))
    train = df[df["split"] == "train"]
    val = df[df["split"] == "val"]
    test = df[df["split"] == "test"]
    return train, val, test


def evaluate(name, y_true, y_pred, y_proba):
    return {
        "model": name,
        "accuracy": round(accuracy_score(y_true, y_pred), 4),
        "precision": round(precision_score(y_true, y_pred), 4),
        "recall": round(recall_score(y_true, y_pred), 4),
        "f1": round(f1_score(y_true, y_pred), 4),
        "roc_auc": round(roc_auc_score(y_true, y_proba), 4),
    }


def train_keras_mlp(X_train, y_train, X_val, y_val, input_dim): 
    tf.random.set_seed(RANDOM_STATE)

    model = keras.Sequential([
        layers.Input(shape=(input_dim,)),
        layers.Dense(32, activation="relu"),
        layers.Dropout(0.3),
        layers.Dense(16, activation="relu"),
        layers.Dropout(0.2),
        layers.Dense(1, activation="sigmoid"),
    ])
    model.compile(optimizer="adam", loss="binary_crossentropy", metrics=["accuracy"])

    early_stop = keras.callbacks.EarlyStopping(
        monitor="val_loss", patience=10, restore_best_weights=True
    )
    history = model.fit(
        X_train, y_train,
        validation_data=(X_val, y_val),
        epochs=100, batch_size=32,
        callbacks=[early_stop], verbose=0,
    )
    return model, history


def plot_training_history(history, out_path):
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    axes[0].plot(history.history["loss"], label="train")
    axes[0].plot(history.history["val_loss"], label="val")
    axes[0].set_title("Keras MLP - Loss")
    axes[0].set_xlabel("Epoch")
    axes[0].legend()

    axes[1].plot(history.history["accuracy"], label="train")
    axes[1].plot(history.history["val_accuracy"], label="val")
    axes[1].set_title("Keras MLP - Accuracy")
    axes[1].set_xlabel("Epoch")
    axes[1].legend()

    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close(fig)


def plot_confusion_matrices(results_preds, out_path):
    fig, axes = plt.subplots(1, len(results_preds), figsize=(4.2 * len(results_preds), 4))
    if len(results_preds) == 1:
        axes = [axes]
    for ax, (name, y_true, y_pred) in zip(axes, results_preds):
        cm = confusion_matrix(y_true, y_pred)
        disp = ConfusionMatrixDisplay(cm, display_labels=["Legitimate", "Phishing"])
        disp.plot(ax=ax, colorbar=False, cmap="Blues")
        ax.set_title(name)
    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close(fig)


def plot_roc_overlay(results_preds_proba, out_path):
    fig, ax = plt.subplots(figsize=(6, 5))
    for name, y_true, y_proba in results_preds_proba:
        RocCurveDisplay.from_predictions(y_true, y_proba, name=name, ax=ax)
    ax.plot([0, 1], [0, 1], linestyle="--", color="gray", label="Chance")
    ax.set_title("ROC Curve Comparison (Test Set)")
    ax.legend(loc="lower right", fontsize=8)
    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close(fig)


def plot_model_comparison(metrics_df, out_path):
    metric_cols = ["accuracy", "precision", "recall", "f1", "roc_auc"]
    fig, ax = plt.subplots(figsize=(8, 5))
    metrics_df.set_index("model")[metric_cols].plot(kind="bar", ax=ax)
    ax.set_title("Model Comparison on Held-out Test Set")
    ax.set_ylabel("Score")
    ax.set_ylim(0.0, 1.0)
    ax.legend(loc="lower right", ncol=2, fontsize=8)
    plt.xticks(rotation=20)
    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close(fig)


def plot_feature_importance(model, feature_names, out_path, title):
    importances = pd.Series(model.feature_importances_, index=feature_names)
    importances = importances.sort_values(ascending=True).tail(15)
    fig, ax = plt.subplots(figsize=(7, 6))
    importances.plot(kind="barh", ax=ax, color="#2E86AB")
    ax.set_title(title)
    ax.set_xlabel("Importance")
    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close(fig)


def main():
    os.makedirs(MODELS_DIR, exist_ok=True)
    os.makedirs(ASSETS_DIR, exist_ok=True)

    train, val, test = load_splits()
    X_train, y_train = train[FEATURE_NAMES], train["label"]
    X_val, y_val = val[FEATURE_NAMES], val["label"]
    X_test, y_test = test[FEATURE_NAMES], test["label"]

    scaler = StandardScaler().fit(X_train)
    X_train_s = scaler.transform(X_train)
    X_val_s = scaler.transform(X_val)
    X_test_s = scaler.transform(X_test)

    results = []
    trained_models = {}
    preds_for_cm = []
    preds_for_roc = []

    # 1. Logistic Regression (scaled features)
    lr = LogisticRegression(max_iter=1000, random_state=RANDOM_STATE)
    lr.fit(X_train_s, y_train)
    y_pred = lr.predict(X_test_s)
    y_proba = lr.predict_proba(X_test_s)[:, 1]
    results.append(evaluate("Logistic Regression", y_test, y_pred, y_proba))
    trained_models["logistic_regression"] = lr
    preds_for_cm.append(("Logistic Regression", y_test, y_pred))
    preds_for_roc.append(("Logistic Regression", y_test, y_proba))

    # 2. Random Forest (raw features - scale invariant)
    rf = RandomForestClassifier(
        n_estimators=300, max_depth=12, min_samples_leaf=2,
        random_state=RANDOM_STATE, n_jobs=-1,
    )
    rf.fit(X_train, y_train)
    y_pred = rf.predict(X_test)
    y_proba = rf.predict_proba(X_test)[:, 1]
    results.append(evaluate("Random Forest", y_test, y_pred, y_proba))
    trained_models["random_forest"] = rf
    preds_for_cm.append(("Random Forest", y_test, y_pred))
    preds_for_roc.append(("Random Forest", y_test, y_proba))

    # 3. XGBoost (raw features)
    xgb = XGBClassifier(
        n_estimators=300, max_depth=5, learning_rate=0.08,
        subsample=0.9, colsample_bytree=0.9,
        eval_metric="logloss", random_state=RANDOM_STATE, n_jobs=-1,
    )
    xgb.fit(X_train, y_train)
    y_pred = xgb.predict(X_test)
    y_proba = xgb.predict_proba(X_test)[:, 1]
    results.append(evaluate("XGBoost", y_test, y_pred, y_proba))
    trained_models["xgboost"] = xgb
    preds_for_cm.append(("XGBoost", y_test, y_pred))
    preds_for_roc.append(("XGBoost", y_test, y_proba))

    # 4. Keras MLP (deep learning, scaled features)
    mlp, history = train_keras_mlp(
        X_train_s, y_train.values, X_val_s, y_val.values, input_dim=X_train_s.shape[1]
    )
    y_proba = mlp.predict(X_test_s, verbose=0).ravel()
    y_pred = (y_proba >= 0.5).astype(int)
    results.append(evaluate("Keras MLP (Deep Learning)", y_test, y_pred, y_proba))
    preds_for_cm.append(("Keras MLP", y_test, y_pred))
    preds_for_roc.append(("Keras MLP", y_test, y_proba))
    plot_training_history(history, os.path.join(ASSETS_DIR, "mlp_training_history.png"))
    mlp.save(os.path.join(MODELS_DIR, "keras_mlp.keras"))

    # --- Compare & select production model (classical models only) ---
    metrics_df = pd.DataFrame(results)
    metrics_df.to_csv(os.path.join(MODELS_DIR, "model_comparison.csv"), index=False)
    print(metrics_df.to_string(index=False))

    classical = metrics_df[metrics_df["model"] != "Keras MLP (Deep Learning)"]
    best_row = classical.loc[classical["f1"].idxmax()]
    best_name = best_row["model"]
    best_key = {
        "Logistic Regression": "logistic_regression",
        "Random Forest": "random_forest",
        "XGBoost": "xgboost",
    }[best_name]
    best_model = trained_models[best_key]

    print(f"\nSelected production model: {best_name} (test F1 = {best_row['f1']})")

    joblib.dump(best_model, os.path.join(MODELS_DIR, "best_model.joblib"))
    joblib.dump(scaler, os.path.join(MODELS_DIR, "scaler.joblib"))

    uses_scaled_features = best_key in ("logistic_regression",)
    with open(os.path.join(MODELS_DIR, "model_info.json"), "w") as f:
        json.dump({
            "production_model": best_name,
            "production_model_key": best_key,
            "uses_scaled_features": uses_scaled_features,
            "feature_names": FEATURE_NAMES,
            "test_metrics": {k: v for k, v in best_row.items()},
        }, f, indent=2)

    with open(os.path.join(MODELS_DIR, "all_metrics.json"), "w") as f:
        json.dump(results, f, indent=2)

    # --- Plots for report ---
    plot_confusion_matrices(preds_for_cm, os.path.join(ASSETS_DIR, "confusion_matrices.png"))
    plot_roc_overlay(preds_for_roc, os.path.join(ASSETS_DIR, "roc_curves.png"))
    plot_model_comparison(metrics_df, os.path.join(ASSETS_DIR, "model_comparison.png"))
    plot_feature_importance(
        rf, FEATURE_NAMES, os.path.join(ASSETS_DIR, "feature_importance_rf.png"),
        "Random Forest - Top 15 Feature Importances",
    )
    plot_feature_importance(
        xgb, FEATURE_NAMES, os.path.join(ASSETS_DIR, "feature_importance_xgb.png"),
        "XGBoost - Top 15 Feature Importances",
    )

    print(f"\nSaved model artifacts to {MODELS_DIR}")
    print(f"Saved evaluation plots to {ASSETS_DIR}")


if __name__ == "__main__":
    main()
