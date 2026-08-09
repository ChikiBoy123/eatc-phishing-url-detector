"""One-off script to render the application architecture diagram used in the
report and README. Run: python src/make_architecture_diagram.py"""

import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt

ASSETS_DIR = os.path.join(os.path.dirname(__file__), "..", "reports_assets")

STAGES = [
    ("User Input", "URL pasted into the\nStreamlit text box\n(or CSV upload)", "#2E86AB"),
    ("Feature Extraction", "features.py\nextract_url_features()\n27 lexical/host features", "#457B9D"),
    ("Prediction", "predict.py\npredict_url()\nXGBoost model + scaler", "#E63946"),
    ("Explanation", "explain.py\nexplain_risk_factors()\nplain-English red flags", "#F4A261"),
    ("UI Rendering", "app.py\nVerdict + gauge +\nfeature table (Streamlit)", "#2A9D8F"),
]

fig, ax = plt.subplots(figsize=(12, 3.2))
ax.set_xlim(0, len(STAGES))
ax.set_ylim(0, 1)
ax.axis("off")

box_w, box_h = 0.86, 0.62
for i, (title, desc, color) in enumerate(STAGES):
    x = i + 0.5
    rect = mpatches.FancyBboxPatch(
        (x - box_w / 2, 0.5 - box_h / 2), box_w, box_h,
        boxstyle="round,pad=0.02,rounding_size=0.03",
        linewidth=1.5, edgecolor=color, facecolor=color, alpha=0.15,
    )
    ax.add_patch(rect)
    ax.text(x, 0.5 + box_h / 2 - 0.10, title, ha="center", va="top",
            fontsize=11, fontweight="bold", color=color)
    ax.text(x, 0.5 - 0.03, desc, ha="center", va="center", fontsize=8.5, color="#333333")

    if i < len(STAGES) - 1:
        next_x = x + 1
        ax.annotate(
            "", xy=(next_x - box_w / 2 - 0.02, 0.5), xytext=(x + box_w / 2 + 0.02, 0.5),
            arrowprops=dict(arrowstyle="-|>", color="#555555", lw=1.8),
        )

plt.tight_layout()
out_path = os.path.join(ASSETS_DIR, "architecture_diagram.png")
plt.savefig(out_path, dpi=170, bbox_inches="tight")
print(f"Saved {out_path}")
