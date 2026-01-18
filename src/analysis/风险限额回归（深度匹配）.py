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
from mpl_toolkits.mplot3d import Axes3D
import statsmodels.api as sm
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.stats.diagnostic import het_breuschpagan
from scipy.stats import shapiro, jarque_bera
from sklearn.model_selection import KFold, cross_val_score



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

# 清洗risk_limits
def clean_leverage_symbol(sym):
    sym = re.sub(r"^\d+", "", sym)
    sym = re.sub(r"M$", "", sym)
    return sym

leverage_df["交易对 Symbol"] = leverage_df["symbol"].apply(clean_leverage_symbol)

if "交易对 Symbol" in leverage_df.columns and "symbol" in leverage_df.columns:
    leverage_df = leverage_df.drop(columns=["symbol"])

merged = pd.merge(leverage_df, depth_agg, on="交易对 Symbol", how="inner")

# -----------------------------------------
# 双因子回归（Effective Depth & Leverage）
# -----------------------------------------
def match_depth_column(leverage, depth_levels=[0.05, 0.1, 0.3, 0.5, 0.8, 1, 2, 5]):
    target = 100 / leverage
    return min(depth_levels, key=lambda x: abs(x - target))

def add_effective_depth(df):
    df = df.copy()
    df["Target Depth %"] = 100 / df["maxLeverage"]

    def fetch_effective_depth(row):
        matched = match_depth_column(row["maxLeverage"])
        col_name = f"Avg {matched}% Depth"
        return row[col_name], matched

    depths = df.apply(lambda row: fetch_effective_depth(row), axis=1)
    df["Effective Depth"] = [d[0] for d in depths]
    df["Matched Depth %"] = [d[1] for d in depths]
    return df


df = add_effective_depth(merged)
df = df[(df["Effective Depth"] > 0) & (df["maxLeverage"] > 0) & (df["maxRiskLimit"] > 0)]
df = df[df["maxLeverage"] >= 20]

# Log-transform and fit
df['log_MaxNominal'] = np.log(df['maxRiskLimit'])
df['log_Depth'] = np.log(df['Effective Depth'])
df['log_Leverage'] = np.log(df['maxLeverage'])

X = df[['log_Depth', 'log_Leverage']]
y = df['log_MaxNominal']

# 加常数项
X_const = sm.add_constant(X)

# ====== 2. OLS 回归 ======
ols_model = sm.OLS(y, X_const).fit()
print("\n=== 回归结果 ===")
print(ols_model.summary())

robust_model = ols_model.get_robustcov_results(cov_type='HC3')  # HC0/HC1/HC2/HC3 都可以试试
print("\n=== 异方差稳健标准误 (HC3) 结果 ===")
print(robust_model.summary())

# ====== 3. 多重共线性检测（VIF） ======
vif_data = pd.DataFrame()
vif_data["变量"] = X_const.columns
vif_data["VIF"] = [variance_inflation_factor(X_const.values, i) for i in range(X_const.shape[1])]
print("\n=== 多重共线性检测（VIF） ===")
print(vif_data)

# ====== 4. 异方差检验（Breusch–Pagan） ======
bp_test = het_breuschpagan(ols_model.resid, X_const)
bp_labels = ['LM统计量', 'LM的p值', 'F统计量', 'F的p值']
print("\n=== 异方差检验（Breusch–Pagan） ===")
print(dict(zip(bp_labels, bp_test)))

# ====== 5. 残差正态性检验 ====
jb_stat, jb_p= jarque_bera(ols_model.resid)
shapiro_stat, shapiro_p = shapiro(ols_model.resid)
print("\n=== 残差正态性检验 ===")
print(f"Jarque-Bera: 统计量={jb_stat:.4f}, p值={jb_p:.4f}")
print(f"Shapiro-Wilk: 统计量={shapiro_stat:.4f}, p值={shapiro_p:.4f}")

# ====== 6. 残差分析图 ======
fig, axes = plt.subplots(1, 3, figsize=(15, 4))

# 残差直方图
sns.histplot(ols_model.resid, kde=True, ax=axes[0])
axes[0].set_title("Residuals_Distribution")

# QQ 图
sm.qqplot(ols_model.resid, line='45', fit=True, ax=axes[1])
axes[1].set_title("QQ Plot")

# 拟合值 vs 残差
axes[2].scatter(ols_model.fittedvalues, ols_model.resid)
axes[2].axhline(0, color='red', linestyle='--')
axes[2].set_xlabel("Predicted_Value")
axes[2].set_ylabel("Residuals")
axes[2].set_title("PredictedValue vs Residuals")

plt.tight_layout()
plt.show()

# ====== 7. 交叉验证 R² ======
kf = KFold(n_splits=5, shuffle=True, random_state=42)
cv_model = LinearRegression()
cv_scores = cross_val_score(cv_model, X, y, cv=kf, scoring='r2')
print("\n=== 交叉验证 R² ===")
print(f"平均 R²: {cv_scores.mean():.4f}, 各折 R²: {cv_scores}")

