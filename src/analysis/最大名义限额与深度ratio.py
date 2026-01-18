import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
from scipy import stats

# --------------------------
# 读取两个文件
# --------------------------

depth_df = pd.read_excel("明细数据 Details-2025-07-31 11-28-36.xlsx")
leverage_df = pd.read_excel("leverage_brackets_final.xlsx")
# --------------------------
# 筛选只保留币安
# --------------------------
depth_binance = depth_df[depth_df["交易所 Exchange"] == "Binance"]
depth_binance["交易对 Symbol"] = depth_binance["交易对 Symbol"].str.replace("_SWAP", "", regex=False)

# --------------------------
# 汇总平均深度
# --------------------------
avg_depth = depth_binance.groupby("交易对 Symbol").agg(
    avg_0_5_depth = ("0.5%深度 0.5% Depth", "mean"),
    avg_1_depth = ("1%深度 1% Depth", "mean")
).reset_index()

# --------------------------
# 合并杠杆档名义限额
# --------------------------
# leverage表的symbol列名需要和深度表对齐

leverage_df.rename(columns={"symbol": "交易对 Symbol"}, inplace=True)
merged = pd.merge(leverage_df, avg_depth, on="交易对 Symbol", how="inner")
# --------------------------
# 计算每档比例
# --------------------------
result_rows = []

for symbol in merged["交易对 Symbol"].unique():
    subset = merged[merged["交易对 Symbol"] == symbol]
    
    avg_0_5 = subset["avg_0_5_depth"].iloc[0]
    avg_1 = subset["avg_1_depth"].iloc[0]
    
    for _, row in subset.iterrows():
        leverage = row["maxOpenPosLeverage"]
        max_nominal = row["bracketNotionalCap"]
        
        ratio_0_5 = max_nominal / avg_0_5 if avg_0_5 > 0 else None
        ratio_1 = max_nominal / avg_1 if avg_1 > 0 else None
        
        result_rows.append({
            "Symbol": symbol,
            "Leverage": leverage,
            "Max Nominal": max_nominal,
            "Avg 0.5% Depth": avg_0_5,
            "Avg 1% Depth": avg_1,
            "Ratio 0.5%": ratio_0_5,
            "Ratio 1%": ratio_1
        })

result_df = pd.DataFrame(result_rows)


# ----------------------------------------
# 分析 75x 杠杆下的 "Ratio 0.5%" 分布
# ----------------------------------------
leverage_target = 1
depth_target = 0.5
ratio_subset = result_df[result_df["Leverage"] == leverage_target].copy()

# 删除空值或异常值
ratio_subset = ratio_subset.dropna(subset=[f"Ratio {depth_target}%"])
ratio_values = ratio_subset[f"Ratio {depth_target}%"]

# 输出描述统计
mean_ratio = ratio_values.mean()
std_ratio = ratio_values.std()
print(f"Leverage = {leverage_target}x 的 Ratio {depth_target}% 均值: {mean_ratio:.2f}, 标准差: {std_ratio:.2f}")

# ----------------------------------------
# 可视化分布
# ----------------------------------------
plt.figure(figsize=(10, 6))
sns.histplot(ratio_values, kde=True, bins=20, color='skyblue')
plt.axvline(mean_ratio, color='red', linestyle='--', label=f"Mean = {mean_ratio:.2f}")
plt.title(f"{leverage_target}x leverage - Max Nominal / Avg {depth_target}% Depth Distribution")
plt.xlabel(f"Ratio in {depth_target}% depth")
plt.ylabel("Symbol Quantities")
plt.legend()
plt.grid(True)
plt.tight_layout()
plt.savefig(f"{leverage_target}x与{depth_target}%深度ratio——分布形态.png", dpi=300)
plt.show()

# ----------------------------------------
# 正态性检验（Shapiro-Wilk）
# ----------------------------------------
stat, p_value = stats.shapiro(ratio_values)
if p_value > 0.05:
    print(f"✅ 正态性检验通过（p={p_value:.4f}）→ 可近似视为正态分布")
else:
    print(f"⚠️ 正态性检验未通过（p={p_value:.4f}）→ 分布可能偏态或双峰")

# import matplotlib.pyplot as plt

# symbol = "BTCUSDT"
# subset = merged[merged["交易对 Symbol"] == symbol].copy()

# plt.plot(subset["bracketNotionalCap"], subset["avg_1_depth"], marker='o')
# plt.xlabel("Max Notional Cap")
# plt.ylabel("Average 1% Depth")
# plt.title(f"{symbol} 名义限额 vs 1% 深度")
# plt.grid(True)
# plt.show()

# --------------------------
# 保存
# --------------------------
# result_df.to_excel("ratio_result.xlsx", index=False)
# print("✅ ratio_result.xlsx 已生成完成")
