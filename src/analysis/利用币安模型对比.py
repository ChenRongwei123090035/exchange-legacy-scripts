import requests
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
import time
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image as RLImage
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4
import re
from mpl_toolkits.mplot3d import Axes3D
import statsmodels.api as sm
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.stats.diagnostic import het_breuschpagan
from scipy.stats import shapiro, jarque_bera
from sklearn.model_selection import KFold, cross_val_score
# -------------------------
# 读取数据
# -------------------------
depth_df = pd.read_excel("明细数据 Details-2025-07-31 11-28-36.xlsx")
leverage_df = pd.read_csv("kucoin_futures_risk_limits.csv")

# -------------------------
# 过滤 Kucoin 数据
# -------------------------
depth_kucoin = depth_df[depth_df["交易所 Exchange"] == "Kucoin"].copy()
depth_kucoin["交易对 Symbol"] = depth_kucoin["交易对 Symbol"].str.replace("_SWAP", "", regex=False)

# -------------------------
# 聚合深度
# -------------------------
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
depth_agg = depth_kucoin.groupby("交易对 Symbol").agg(
    {v: "mean" for k, v in depth_columns}
).reset_index()
depth_agg.columns = ["交易对 Symbol"] + [f"Avg {k}% Depth" for k, _ in depth_columns]

# -------------------------
# 清洗 risk limits
# -------------------------
def clean_leverage_symbol(sym):
    sym = re.sub(r"^\d+", "", sym)
    sym = re.sub(r"M$", "", sym)
    return sym

leverage_df["交易对 Symbol"] = leverage_df["symbol"].apply(clean_leverage_symbol)
if "symbol" in leverage_df.columns:
    leverage_df = leverage_df.drop(columns=["symbol"])

merged = pd.merge(leverage_df, depth_agg, on="交易对 Symbol", how="inner")

# -------------------------
# 判断是否 Coin 本位（简单判断逻辑）
# -------------------------
merged["is_coin_margined"] = merged["交易对 Symbol"].apply(lambda s: not s.endswith("USDT"))

merged["kucoin_symbol"] = merged["交易对 Symbol"]

# ----------------------------
# 获取 KuCoin futures 最近成交历史
# ----------------------------
def fetch_kucoin_futures_trades(symbol, limit=100):
    url = "https://api-futures.kucoin.com/api/v1/trade/history"
    params = {"symbol": symbol}
    resp = requests.get(url, params=params)
    data = resp.json()
    trades = data.get("data")
    if not isinstance(trades, list):
        trades = [trades] if trades else []
    return trades

# ----------------------------
# 计算成交总量 / 平均量
# ----------------------------
def get_kucoin_trade_volume(symbol):
    try:
        trades = fetch_kucoin_futures_trades(symbol)
        total_size = sum(float(t["size"]) for t in trades)
        count = len(trades)
        avg_size = total_size / count if count > 0 else 0
        return total_size, avg_size
    except Exception as e:
        print(f"Error fetching KuCoin trades for {symbol}: {e}")
        return 0, 0
# -------------------------
# 批量获取 KuCoin 合约价格
# -------------------------
def fetch_kucoin_prices():
    url = "https://api-futures.kucoin.com/api/v1/contracts/active"
    response = requests.get(url)
    data = response.json()

    price_map = {}

    # 确保data中有data字段且是列表
    contracts = data.get("data", [])
    if not isinstance(contracts, list):
        raise ValueError("接口返回格式异常，data字段不是列表")

    for contract in contracts:
        raw_symbol = contract.get("symbol", "")
        # KuCoin合约symbol通常是BTCUSDTM这种格式，去掉最后一个'M'
        if raw_symbol.endswith("M"):
            normalized_symbol = raw_symbol[:-1]
        else:
            normalized_symbol = raw_symbol

        # 尽量先用markPrice，没有则用lastTradePrice
        price = contract.get("markPrice")
        if price is None:
            price = contract.get("lastTradePrice")

        if price is not None:
            try:
                price_map[normalized_symbol] = float(price)
            except:
                pass  # 转float失败忽略

    return price_map

price_map = fetch_kucoin_prices()

# -------------------------
# 价格赋值和风险限额统一
# -------------------------
prices = []
risk_limits_usdt = []

for idx, row in merged.iterrows():
    ks = row["kucoin_symbol"]
    raw_limit = row["maxRiskLimit"]
    is_coin = row["is_coin_margined"]

    price = price_map.get(ks, np.nan)
    if np.isnan(price):
        print(f"Warning: no mark price for {ks}, setting price to NaN")

    prices.append(price)

    if is_coin and not np.isnan(price):
        risk_limit_usdt = raw_limit * price
    else:
        risk_limit_usdt = raw_limit

    risk_limits_usdt.append(risk_limit_usdt)

merged["price_USDT_USD"] = prices
merged["maxRiskLimit_USDT"] = risk_limits_usdt
merged_not_usdt = merged[~merged["kucoin_symbol"].str.endswith("USDT")]
# -------------------------
# 查看结果
# -------------------------
print(merged_not_usdt[["kucoin_symbol", "maxRiskLimit", "price_USDT_USD", "maxRiskLimit_USDT"]].head())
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

kucoin_df = add_effective_depth(merged)

# ----------------------------
# 1. Binance 回归模型系数
# ----------------------------
BETA0 = 4.8161
BETA1 = 0.8769
BETA2 = -1.8646

# ----------------------------
# 2. 读取 KuCoin 数据
# ----------------------------
# 假设你保存为 kucoin_data.xlsx，包含列：
# symbol, depth, leverage, actual_max_nominal
columns_to_keep = ['交易对 Symbol', 'Effective Depth', 'maxLeverage', "maxRiskLimit_USDT"]
# 筛选保留这些列
kucoin_df = kucoin_df[columns_to_keep]
rename_map = {
    '交易对 Symbol':'symbol',
    'Effective Depth':'depth',
    'maxLeverage':'leverage',
    "maxRiskLimit_USDT":'actual_max_nominal'
}

kucoin_df = kucoin_df.rename(columns=rename_map)
# kucoin_df = kucoin_df[kucoin_df["leverage"] >= 20]
# ----------------------------
# 3. 预测合理风险限额
# ----------------------------
kucoin_df['predicted_max_nominal'] = np.exp(
    BETA0 + BETA1 * np.log(kucoin_df['depth']) + BETA2 * np.log(kucoin_df['leverage'])
)

# ----------------------------
# 4. 计算偏差
# ----------------------------
kucoin_df['ratio'] = kucoin_df['actual_max_nominal'] / kucoin_df['predicted_max_nominal']
kucoin_df['deviation'] = (kucoin_df['ratio'] - 1) * 100  # 转为百分比

# ----------------------------
# 4.1 按合约聚合分析
# ----------------------------
agg_df = (
    kucoin_df.groupby('symbol')
    .agg(
        avg_deviation=('deviation', 'mean'),
        max_leverage=('leverage', 'max'),
        count=('deviation', 'count')
    )
    .reset_index()
)

# ----------------------------
# 4.2 分区间统计
# ----------------------------
def deviation_bucket(dev):
    if dev < -50:
        return "< -50%"
    elif -50 <= dev < -25:
        return "-50% ~ -25%"
    elif -25 <= dev <= 25:
        return "-25% ~ +25%"
    elif 25 < dev <= 50:
        return "+25% ~ +50%"
    else:
        return "> +50%"

agg_df['bucket'] = agg_df['avg_deviation'].apply(deviation_bucket)
bucket_stats = agg_df['bucket'].value_counts().reset_index()
bucket_stats.columns = ['区间范围', '合约数量']

# ----------------------------
# 4.3 平均偏离最高 / 最低 Top10
# ----------------------------
top10_high = agg_df.sort_values('avg_deviation', ascending=False).head(10)
top10_low = agg_df.sort_values('avg_deviation', ascending=True).head(10)

print("\n===== 偏离分布统计 =====")
print(bucket_stats)

print("\n===== 平均偏离最高 Top 10 合约 =====")
print(top10_high[['symbol', 'avg_deviation', 'max_leverage', 'count']])

print("\n===== 平均偏离最低 Top 10 合约 =====")
print(top10_low[['symbol', 'avg_deviation', 'max_leverage', 'count']])

# ----------------------------
# 5. 输出不合理币对
# ----------------------------
too_high = kucoin_df.sort_values('ratio', ascending=False).head(10)
too_low = kucoin_df.sort_values('ratio', ascending=True).head(10)

print("\n===== ExcessiveHighRiskLimit（Top 10） =====")
print(too_high[['symbol', 'depth', 'leverage', 'actual_max_nominal',
                'predicted_max_nominal', 'ratio', 'deviation']])

print("\n===== ExcessiveLowRiskLimit（Top 10） =====")
print(too_low[['symbol', 'depth', 'leverage', 'actual_max_nominal',
               'predicted_max_nominal', 'ratio', 'deviation']])

# ----------------------------
# 6. 可视化：偏差条形图
# ----------------------------
plt.figure(figsize=(12, 6))
top_dev = kucoin_df.reindex(kucoin_df['deviation'].abs().sort_values(ascending=False).index)[:20]
sns.barplot(x='deviation', y='symbol', data=top_dev, palette='coolwarm')
plt.axvline(0, color='black', linestyle='--')
plt.title('KuCoin Top 20 of deviation from predicted model')
plt.xlabel('Deviation (%)')
plt.ylabel('Symblos')
plt.tight_layout()
plt.savefig("kucoin_risk_deviation_bar.png")
plt.show()

# ----------------------------
# 7. 可视化：Depth-Leverage 偏差散点图
# ----------------------------
plt.figure(figsize=(8, 6))
sc = plt.scatter(np.log10(kucoin_df['depth']),np.log10(kucoin_df['leverage']))
