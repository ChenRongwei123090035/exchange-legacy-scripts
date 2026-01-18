import os
from pathlib import Path

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent

os.environ.setdefault("MPLCONFIGDIR", str(BASE_DIR / ".matplotlib"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

MATPLOTLIB_DIR = BASE_DIR / ".matplotlib"
MATPLOTLIB_DIR.mkdir(exist_ok=True)


NORMAL_PATH = BASE_DIR / "normal_period_summary.csv"
EXTREME_PATH = BASE_DIR / "极端时间.csv"

# Safety checks
if not NORMAL_PATH.exists():
    raise FileNotFoundError(f"Missing normal summary file: {NORMAL_PATH}")
if not EXTREME_PATH.exists():
    raise FileNotFoundError(f"Missing extreme summary file: {EXTREME_PATH}")

normal_df = pd.read_csv(NORMAL_PATH)
extreme_df = pd.read_csv(EXTREME_PATH)

normal_df = normal_df.rename(columns={"sym": "symbol"})

combined = pd.merge(
    extreme_df,
    normal_df,
    on="symbol",
    how="inner",
    suffixes=("_extreme", "_normal"),
)

combined["max_diff_gap"] = combined["max_abs_pct_diff_extreme"] - combined["max_abs_pct_diff_normal"]
combined["max_ratio"] = combined["max_abs_pct_diff_extreme"] / np.where(
    combined["max_abs_pct_diff_normal"] == 0,
    np.nan,
    combined["max_abs_pct_diff_normal"],
)
combined["max_ratio"] = combined["max_ratio"].replace([np.inf, -np.inf], np.nan)
combined["max_ratio_sort"] = combined["max_ratio"].fillna(combined["max_abs_pct_diff_extreme"])

combined["cnt_over_25"] = combined["count_gt_25pct"]
combined["cnt_over_50"] = combined["count_gt_50pct"]
combined["cnt_over_100"] = combined["count_gt_100pct"]
combined["cnt_over_500"] = combined["count_gt_500pct"]

focus = (
    combined.sort_values(["max_ratio_sort", "max_abs_pct_diff_extreme"], ascending=False)
    .head(10)
    .copy()
)

focus["max_ratio"] = focus["max_ratio"].round(2)
focus["max_abs_pct_diff_extreme"] = focus["max_abs_pct_diff_extreme"].round(2)
focus["max_abs_pct_diff_normal"] = focus["max_abs_pct_diff_normal"].round(4)
focus["pct_diff_at_max"] = focus["pct_diff_at_max"].round(2)
focus["pct95_abs_pct_diff"] = focus["pct95_abs_pct_diff"].round(4)
focus["avg_abs_pct_diff"] = focus["avg_abs_pct_diff"].round(4)
for col in ["cnt_over_25", "cnt_over_50", "cnt_over_100", "cnt_over_500"]:
    focus[col] = focus[col].astype(int)

output_csv = BASE_DIR / "focus_contracts_summary.csv"
focus_columns = [
    "symbol",
    "max_abs_pct_diff_extreme",
    "max_abs_pct_diff_normal",
    "max_ratio",
    "pct_diff_at_max",
    "max_diff_ts",
    "pct95_abs_pct_diff",
    "avg_abs_pct_diff",
    "cnt_over_25",
    "cnt_over_50",
    "cnt_over_100",
    "cnt_over_500",
]
focus[focus_columns].to_csv(output_csv, index=False)

# Visualization: compare max deviations
plt.figure(figsize=(12, 6))
x = np.arange(len(focus))
width = 0.35

plt.bar(x - width / 2, focus["max_abs_pct_diff_extreme"], width=width, label="Extreme max abs % diff")
plt.bar(x + width / 2, focus["max_abs_pct_diff_normal"], width=width, label="Normal max abs % diff")
plt.xticks(x, focus["symbol"], rotation=45, ha="right")
plt.ylabel("Absolute percentage difference (%)")
plt.title("Top contracts by extreme-to-normal deviation ratio")
plt.legend()
plt.tight_layout()
plt.savefig(BASE_DIR / "focus_max_diff_comparison.png", dpi=150)
plt.close()

# Visualization: threshold exceedance counts
plt.figure(figsize=(12, 6))
threshold_labels = ["cnt_over_25", "cnt_over_50", "cnt_over_100", "cnt_over_500"]
data = focus[threshold_labels].to_numpy()
for idx, label in enumerate(threshold_labels):
    plt.plot(focus["symbol"], data[:, idx], marker="o", label=label.replace("cnt_over_", ">"))

plt.xticks(rotation=45, ha="right")
plt.ylabel("Count within extreme window")
plt.title("Extreme window deviation counts by threshold")
plt.legend()
plt.tight_layout()
plt.savefig(BASE_DIR / "focus_threshold_counts.png", dpi=150)
plt.close()

print(f"Created {output_csv.name}, focus_max_diff_comparison.png, focus_threshold_counts.png")
