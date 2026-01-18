import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image as RLImage
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4
import os
import re
# --------------------------
# 读取两个文件
# --------------------------
depth_df = pd.read_excel("明细数据 Details-2025-07-31 11-28-36.xlsx")
leverage_df = pd.read_csv("kucoin_futures_risk_limits.csv")
# --------------------------
# 筛选只保留币安
# --------------------------
depth_binance = depth_df[depth_df["交易所 Exchange"] == "Kucoin"].copy()
depth_binance["交易对 Symbol"] = depth_binance["交易对 Symbol"].str.replace("_SWAP", "", regex=False)

# --------------------------
# 计算每档 Ratio（多个深度档位）
# --------------------------
# 汇总深度（全深度）
depth_columns = [
    ("0.05", "0.05%深度 0.05% Depth"),
    ("0.1", "0.1%深度 0.1% Depth"),
    ("0.3", "0.3%深度 0.3% Depth"),
    ("0.5", "0.5%深度 0.5% Depth"),
    ("0.8", "0.8%深度 0.8% Depth"),
    ("1", "1%深度 1% Depth"),
    ("2", "2%深度 2% Depth"),
    ("5", "5%深度 5% Depth")
]

depth_agg = depth_binance.groupby("交易对 Symbol").agg(
    {v: "mean" for k, v in depth_columns}
).reset_index()
depth_agg.columns = ["交易对 Symbol"] + [f"Avg {k}% Depth" for k, _ in depth_columns]

#清洗risk_limits
def clean_leverage_symbol(sym):
    # 去掉前面的数字
    sym = re.sub(r"^\d+", "", sym)
    # 去掉末尾 M
    sym = re.sub(r"M$", "", sym)
    return sym

leverage_df["交易对 Symbol"] = leverage_df["symbol"].apply(clean_leverage_symbol)

# 如果已经有“交易对 Symbol”列，删掉旧的（防止冲突）
if "交易对 Symbol" in leverage_df.columns and "symbol" in leverage_df.columns:
    leverage_df = leverage_df.drop(columns=["symbol"])

merged = pd.merge(leverage_df, depth_agg, on="交易对 Symbol", how="inner")

# -----------------------------------------
# 比值计算
# -----------------------------------------
result_rows = []

for _, row in merged.iterrows():
    symbol = row["交易对 Symbol"]
    leverage = row["maxLeverage"]
    max_nominal = row["maxRiskLimit"]
    
    row_data = {
        "Symbol": symbol,
        "Leverage": leverage,
        "Max Nominal": max_nominal
    }

    for k, _ in depth_columns:
        depth_val = row.get(f"Avg {k}% Depth", np.nan)
        ratio = max_nominal / depth_val if depth_val > 0 else np.nan
        row_data[f"Avg {k}% Depth"] = depth_val
        row_data[f"Ratio {k}%"] = ratio

    result_rows.append(row_data)

result_df = pd.DataFrame(result_rows)

# # --------------------------
# # 分布图分析函数（整体分布）
# # --------------------------

# def plot_ratio_distribution(result_df, leverage_target=1, depth_target=0.5):
#     col = f"Ratio {depth_target}%"
#     df = result_df[result_df["Leverage"] == leverage_target].copy()
#     df = df.dropna(subset=[col])
#     # ✅ 去除极端值（使用 IQR 方法）
#     Q1 = df[col].quantile(0.25)
#     Q3 = df[col].quantile(0.75)
#     IQR = Q3 - Q1
#     lower_bound = Q1 - 1.5 * IQR
#     upper_bound = Q3 + 1.5 * IQR

#     initial_count = len(df)
#     df = df[(df[col] >= lower_bound) & (df[col] <= upper_bound)]
#     final_count = len(df)

#     print(f"\n🧹 Outlier removal (IQR method):")
#     print(f" - {initial_count - final_count} outliers removed")
#     print(f" - Remaining symbols: {final_count}")

#     values = df[col]

#     mean_ratio = values.mean()
#     std_ratio = values.std()
#     print(f"Leverage = {leverage_target}x | {col} Mean: {mean_ratio:.2f}, Std Dev: {std_ratio:.2f}")

#     plt.figure(figsize=(10, 6))
#     sns.histplot(values, kde=True, bins=20, color='skyblue')
#     plt.axvline(mean_ratio, color='red', linestyle='--', label=f"Mean = {mean_ratio:.2f}")
#     plt.title(f"{leverage_target}x Leverage - {col} Distribution")
#     plt.xlabel(col)
#     plt.ylabel("Number of Symbols")
#     plt.legend()
#     plt.grid(True)
#     plt.tight_layout()
    
#     filename = f"{leverage_target}x_{depth_target}%_ratio_distribution.png"
#     plt.savefig(filename, dpi=300)
#     print(f"\n📁 Saved plot as: {filename}")
#     plt.show()

# plot_ratio_distribution(result_df, leverage_target=1, depth_target=0.5)
# --------------------------
# 分类分析函数（自动分组）
# --------------------------

def analyze_ratio_by_depth_quantile(result_df, leverage_target=1, depth_target=0.5, save_plot=True, show_plot=True):
    df = result_df.copy()
    col = f"Ratio {depth_target}%"

    # 计算币种平均深度，并分位数分组
    symbol_depth = df.groupby("Symbol")["Avg 0.5% Depth"].mean()
    q1 = symbol_depth.quantile(0.33)
    q2 = symbol_depth.quantile(0.66)

    def classify_by_depth(symbol):
        depth = symbol_depth.get(symbol, None)
        if depth is None:
            return "Unknown"
        elif depth >= q2:
            return "Large"
        elif depth >= q1:
            return "Medium"
        else:
            return "Small"

    # 先筛杠杆，再赋值 Depth Group，保证后面打印完整
    df = df[df["Leverage"] == leverage_target]
    df["Depth Group"] = df["Symbol"].apply(classify_by_depth)

    df = df.dropna(subset=[col])

    # IQR计算
    Q1 = df[col].quantile(0.25)
    Q3 = df[col].quantile(0.75)
    IQR = Q3 - Q1
    lower_bound = Q1 - 1.5 * IQR
    upper_bound = Q3 + 1.5 * IQR

    outliers_df = df[(df[col] < lower_bound) | (df[col] > upper_bound)]
    normal_df = df[(df[col] >= lower_bound) & (df[col] <= upper_bound)]

    print("\n🚨 Outliers removed:")
    if outliers_df.empty:
        print("No outliers detected.")
    else:
        print(outliers_df[["Symbol", col, "Leverage", "Depth Group"]].sort_values(by=col, ascending=False))

    print(f"\n🧹 Outlier removal (IQR method):")
    print(f" - {len(outliers_df)} outliers removed")
    print(f" - Remaining symbols: {len(normal_df)}")

    df = normal_df

    # ... 后续绘图和统计代码保持不变
    order = ["Small", "Medium", "Large"]

    group_stats = df.groupby("Depth Group")[col].agg(["count", "mean", "std"]).reindex(order).reset_index()
    print("\n📊 Stats by Depth Group (auto-quantile):")
    print(group_stats)

    plt.figure(figsize=(10, 6))
    sns.boxplot(data=df, x="Depth Group", y=col, order=order, palette="Set2")
    plt.title(f"[Grouped by Avg 0.5% Depth] {leverage_target}x Leverage - {col} Comparison")
    plt.xlabel("Depth Group (based on Avg 0.5% Depth quantile)")
    plt.ylabel(col)
    plt.grid(True)
    plt.tight_layout()

    if save_plot:
        filename = f"{leverage_target}x_{depth_target}%_depth_group_boxplot.png"
        plt.savefig(filename, dpi=300)
        print(f"\n📁 Saved plot as: {filename}")

    if show_plot:
        plt.show()
    else:
        plt.close()

    return group_stats

analyze_ratio_by_depth_quantile(result_df, leverage_target=50, depth_target=0.5)

# # --------------------------
# # generate plots
# # --------------------------
# image_files = []

# unique_leverage = sorted(result_df["Leverage"].unique())
# for lev in unique_leverage:
#     subset = result_df[result_df["Leverage"] == lev]
#     X = subset[["Avg 0.5% Depth"]].values
#     y = subset["Max Nominal"].values
    
#     model = LinearRegression()
#     model.fit(X, y)
#     y_pred = model.predict(X)
    
#     slope = model.coef_[0]
#     intercept = model.intercept_
#     r2 = r2_score(y, y_pred)
    
#     plt.figure()
#     plt.scatter(X, y, label="Data")
#     plt.plot(X, y_pred, color="red", label=f"Fit: y = {slope:.4f} x + {intercept:.2f}")
#     plt.title(f"Leverage Level {lev}")
#     plt.xlabel("Avg 0.5% Depth")
#     plt.ylabel("Max Nominal")
#     plt.legend()
#     plt.grid()
    
#     # save the figure for later pdf
#     img_name = f"fit_leverage_{lev}.png"
#     plt.savefig(img_name)
#     plt.close()
#     image_files.append((img_name, lev, slope, intercept, r2))

# # --------------------------
# # build PDF
# # --------------------------
# styles = getSampleStyleSheet()
# report = []
# doc = SimpleDocTemplate("leverage_regression_report.pdf", pagesize=A4)

# report.append(Paragraph("Leverage-Level Regression Report", styles["Title"]))
# report.append(Spacer(1, 12))

# for img, lev, slope, intercept, r2 in image_files:
#     report.append(Paragraph(f"<b>Leverage {lev}</b>", styles["Heading2"]))
#     report.append(Paragraph(f"Slope: {slope:.4f}", styles["Normal"]))
#     report.append(Paragraph(f"Intercept: {intercept:.2f}", styles["Normal"]))
#     report.append(Paragraph(f"R²: {r2:.4f}", styles["Normal"]))
#     report.append(Spacer(1, 6))
#     report.append(RLImage(img, width=400, height=300))
#     report.append(Spacer(1, 12))

# doc.build(report)

# # optional cleanup
# for img, *_ in image_files:
#     os.remove(img)

# print("PDF generated: leverage_regression_report.pdf")

# #对result_df进行双因子的回归分析
# # -----------------------------
# # 1. Load your data
# # -----------------------------
# df = result_df[result_df["Leverage"] <= 20].copy()
# # Columns needed: Symbol, Leverage, Max Nominal, Avg 0.5% Depth
# df = df.dropna(subset=["Max Nominal", "Avg 0.5% Depth", "Leverage"])

# # Filter out non-positive values before log
# df = df[(df["Max Nominal"] > 0) & (df["Avg 0.5% Depth"] > 0) & (df["Leverage"] > 0)]

# # -----------------------------
# # 2. Log-transform variables
# # -----------------------------
# df["log_nominal"] = np.log10(df["Max Nominal"])
# df["log_depth"] = np.log10(df["Avg 0.5% Depth"])
# df["log_leverage"] = np.log10(df["Leverage"])

# # -----------------------------
# # 3. Fit linear model in log-log space
# # -----------------------------
# X = df[["log_depth", "log_leverage"]]
# y = df["log_nominal"]

# model = LinearRegression()
# model.fit(X, y)

# # Predictions & R²
# y_pred = model.predict(X)
# r2 = r2_score(y, y_pred)

# # -----------------------------
# # 4. Print model result
# # -----------------------------
# print("✅ Power-law regression result (log-log space):")
# print(f"log(Max Nominal) = {model.intercept_:.4f} + {model.coef_[0]:.4f}·log(Depth) + {model.coef_[1]:.4f}·log(Leverage)")
# print(f"R² = {r2:.4f}")

# # -----------------------------
# # 5. Optional: 3D Plot
# # -----------------------------
# from mpl_toolkits.mplot3d import Axes3D

# fig = plt.figure(figsize=(10, 8))
# ax = fig.add_subplot(111, projection='3d')
# ax.scatter(df["log_depth"], df["log_leverage"], df["log_nominal"], alpha=0.6)

# # Regression plane
# x_surf, y_surf = np.meshgrid(
#     np.linspace(df["log_depth"].min(), df["log_depth"].max(), 20),
#     np.linspace(df["log_leverage"].min(), df["log_leverage"].max(), 20)
# )
# z_surf = (model.intercept_ +
#           model.coef_[0] * x_surf +
#           model.coef_[1] * y_surf)
# ax.plot_surface(x_surf, y_surf, z_surf, color='red', alpha=0.3)

# ax.set_xlabel('log(Depth)')
# ax.set_ylabel('log(Leverage)')
# ax.set_zlabel('log(Max Nominal)')
# ax.set_title('Power Regression Fit in Log-Log Space')

# plt.tight_layout()
# plt.show()