import requests
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import re
import statsmodels.api as sm
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.stats.diagnostic import het_breuschpagan
from scipy.stats import shapiro, jarque_bera
from sklearn.model_selection import KFold, cross_val_score
from sklearn.linear_model import LinearRegression
from mpl_toolkits.mplot3d import Axes3D

# =========================
# ======== 函数区 =========
# =========================

def load_data(depth_file, leverage_file):
    """读取深度数据和杠杆风险限额数据"""
    depth_df = pd.read_excel(depth_file)
    leverage_df = pd.read_csv(leverage_file)
    return depth_df, leverage_df

def preprocess_depth_data(depth_df):
    """过滤KuCoin数据并聚合不同深度"""
    depth_kucoin = depth_df[depth_df["交易所 Exchange"] == "Kucoin"].copy()
    depth_kucoin["交易对 Symbol"] = depth_kucoin["交易对 Symbol"].str.replace("_SWAP", "", regex=False)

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
        {v: "mean" for _, v in depth_columns}
    ).reset_index()
    depth_agg.columns = ["交易对 Symbol"] + [f"Avg {k}% Depth" for k, _ in depth_columns]
    return depth_agg

def clean_leverage_data(leverage_df):
    """清洗杠杆数据"""
    def clean_leverage_symbol(sym):
        sym = re.sub(r"^\d+", "", sym)
        sym = re.sub(r"M$", "", sym)
        return sym

    leverage_df["交易对 Symbol"] = leverage_df["symbol"].apply(clean_leverage_symbol)
    return leverage_df.drop(columns=["symbol"], errors="ignore")

def fetch_kucoin_prices():
    """批量获取KuCoin合约价格"""
    url = "https://api-futures.kucoin.com/api/v1/contracts/active"
    response = requests.get(url)
    data = response.json()
    contracts = data.get("data", [])
    price_map = {}

    for contract in contracts:
        raw_symbol = contract.get("symbol", "")
        normalized_symbol = raw_symbol[:-1] if raw_symbol.endswith("M") else raw_symbol
        price = contract.get("markPrice") or contract.get("lastTradePrice")
        if price:
            try:
                price_map[normalized_symbol] = float(price)
            except ValueError:
                pass
    return price_map

def merge_data(depth_agg, leverage_df, price_map):
    """合并深度、杠杆、价格数据并计算风险限额（USDT计价）"""
    merged = pd.merge(leverage_df, depth_agg, on="交易对 Symbol", how="inner")
    merged["is_coin_margined"] = merged["交易对 Symbol"].apply(lambda s: not s.endswith("USDT"))
    merged["kucoin_symbol"] = merged["交易对 Symbol"]

    prices = []
    risk_limits_usdt = []

    for _, row in merged.iterrows():
        ks = row["kucoin_symbol"]
        price = price_map.get(ks, np.nan)
        prices.append(price)

        if row["is_coin_margined"] and not np.isnan(price):
            risk_limit_usdt = row["maxRiskLimit"] * price
        else:
            risk_limit_usdt = row["maxRiskLimit"]

        risk_limits_usdt.append(risk_limit_usdt)

    merged["price_USDT_USD"] = prices
    merged["maxRiskLimit_USDT"] = risk_limits_usdt
    return merged

def add_effective_depth(df):
    """根据杠杆匹配有效深度"""
    def match_depth_column(leverage, depth_levels=[0.05, 0.1, 0.3, 0.5, 0.8, 1, 2, 5]):
        target = 100 / leverage
        return min(depth_levels, key=lambda x: abs(x - target))

    df = df.copy()
    df["Target Depth %"] = 100 / df["maxLeverage"]

    depths = df.apply(lambda row: (
        row[f"Avg {match_depth_column(row['maxLeverage'])}% Depth"],
        match_depth_column(row["maxLeverage"])
    ), axis=1)

    df["Effective Depth"] = [d[0] for d in depths]
    df["Matched Depth %"] = [d[1] for d in depths]
    return df

def merge_binance_max_leverage(raw_file, binance_file, output_file="merged_with_binance.xlsx"):
    """
    从币安杠杆分层文件中提取最大杠杆，并合并到 KuCoin 偏离结果里
    """
    # 读取 KuCoin 数据
    kucoin_df = pd.read_excel(raw_file)
    
    # 读取币安杠杆分层数据
    binance_df = pd.read_excel(binance_file)

    binance_max = binance_df.groupby("symbol")["maxOpenPosLeverage"].max().reset_index()

    binance_max.rename(columns={"symbol": "交易对 Symbol",
                                "maxOpenPosLeverage": "Binance_maxLeverage"}, inplace=True)

    # 合并
    merged = pd.merge(kucoin_df, binance_max, on="交易对 Symbol", how="left")

    # 保存
    merged.to_excel(output_file, index=False)
    print(f"✅ 已保存合并结果到 {output_file}")

    return merged

# 主要修复点：

def calculate_deviation(df, beta0=4.8161, beta1=0.8769, beta2=-1.8646):
    """计算实际风险限额与模型预测的偏离程度"""
    # 确保数据有效
    df = df[(df["Effective Depth"] > 0) & 
           (df["maxLeverage"] > 0) & 
           (df["maxRiskLimit_USDT"] > 0)].copy()
    
    # 计算预测值
    df['predicted_max_nominal'] = np.exp(
        beta0 + beta1 * np.log(df['Effective Depth']) + 
        beta2 * np.log(df['maxLeverage'])
    )
    
    # 计算偏离指标
    df['deviation_pct'] = (df['maxRiskLimit_USDT'] / df['predicted_max_nominal'] - 1) * 100
    
    # 按合约聚合偏离统计量
    agg_deviation = df.groupby('交易对 Symbol').agg(
        avg_deviation=('deviation_pct', 'mean'),
        max_leverage=('maxLeverage', 'max'),  # 使用每个合约自身的最大杠杆值
        count=('deviation_pct', 'count')
    ).reset_index()
    
    # ===========================================
    # 新增：按偏离百分比分段统计
    # ===========================================
    # 定义偏离分段
    bins = [-np.inf, -100, -50, -20, 0, 50, 100, 200, 500, 1000, np.inf]
    labels = [
        '< -100%', '-100% ~ -50%', '-50% ~ -20%', '-20% ~ 0%',
        '0% ~ 50%', '50% ~ 100%', '100% ~ 200%', '200% ~ 500%',
        '500% ~ 1000%', '> 1000%'
    ]
    
    # 添加分段标签
    agg_deviation['deviation_segment'] = pd.cut(
        agg_deviation['avg_deviation'],
        bins=bins,
        labels=labels
    )
    
    # 统计各分段分布
    segment_stats = agg_deviation['deviation_segment'].value_counts().sort_index()
    
    # ===========================================
    # 修改：直接使用合约自身的最大杠杆值进行分组
    # ===========================================
    # 获取所有存在的杠杆值并排序
    unique_leverages = sorted(agg_deviation['max_leverage'].unique())
    
    # 创建杠杆分组标签（直接使用实际杠杆值）
    agg_deviation['leverage_group'] = agg_deviation['max_leverage'].astype(str) + 'x'
    
    # ===========================================
    # 输出统计结果
    # ===========================================
    print("\n=== 风险限额偏离分析 ===")
    print(f"全样本平均偏离: {df['deviation_pct'].mean():.2f}%")
    
    # 1. 输出偏离分段统计
    print("\n=== 偏离百分比分段统计 ===")
    print(segment_stats.to_string())
    
    # 2. 输出各偏离分段内的杠杆分布（使用实际杠杆值）
    print("\n=== 各偏离分段内的实际杠杆分布 ===")
    leverage_dist = pd.crosstab(
        agg_deviation['deviation_segment'],
        agg_deviation['leverage_group'],
        margins=True
    )
    print(leverage_dist.to_string())
    
    return df, agg_deviation

def print_deviation(df, agg_deviation):
    df = df.copy()
    agg_deviation = agg_deviation.copy()
    segment_stats = agg_deviation['deviation_segment'].value_counts().sort_index()
    # 3. 输出极端偏离合约
    print("\n=== 偏离最高 Top 10 合约 ===")
    print(agg_deviation.nlargest(10, 'avg_deviation')[['交易对 Symbol', 'avg_deviation', 'max_leverage']])
    
    print("\n=== 偏离最低 Top 10 合约 ===")
    print(agg_deviation.nsmallest(10, 'avg_deviation')[['交易对 Symbol', 'avg_deviation', 'max_leverage']])
    
    # ===========================================
    # 可视化
    # ===========================================
    # 1. 偏离分段分布柱状图
    plt.figure(figsize=(12, 6))
    segment_stats.sort_index().plot(kind='bar', color='steelblue')
    plt.title('RiskDeviation pct distribution')
    plt.xlabel('Percentage deviation interval​​')
    plt.ylabel('Number of Contracts')
    plt.xticks(rotation=45)
    plt.grid(axis='y', linestyle='--')
    plt.tight_layout()
    plt.show()
    
    # 2. 各分段杠杆分布热力图（使用实际杠杆值）
    plt.figure(figsize=(14, 8))
    sns.heatmap(
        pd.crosstab(
            agg_deviation['deviation_segment'],
            agg_deviation['leverage_group'],
            normalize='index'
        ) * 100,
        annot=True,
        fmt='.1f',
        cmap='YlGnBu',
        cbar_kws={'label': '占比 (%)'}
    )
    plt.title('Actual Leverage Distribution Across Deviation Segments (%)')
    plt.xlabel('Actual Leverage Value​​')
    plt.ylabel('Percentage deviation interva')
    plt.tight_layout()
    plt.show()
    
    # 3. 保留原有可视化
    plt.figure(figsize=(12, 6))
    top20 = df.nlargest(20, 'deviation_pct')
    sns.barplot(x='deviation_pct', y='交易对 Symbol', 
            data=top20, palette='coolwarm')
    plt.axvline(0, color='black', linestyle='--')
    plt.title('KuCoin Top 20 Risk Limit Deviation Model Forecast')
    plt.xlabel('Deviation percentage (%)')
    plt.ylabel('合约符号')
    plt.tight_layout()
    plt.show()
    
    return df, agg_deviation

def run_regression(df):
    """执行双因子回归及诊断"""
    # 筛选有效数据
    df = df[
        (df["Effective Depth"] > 0) & 
        (df["maxLeverage"] > 0) & 
        (df["maxRiskLimit_USDT"] > 0)
    ].copy()  # 添加.copy()
    
    # 准备变量（使用一致的列名）
    df['log_MaxNominal'] = np.log(df["maxRiskLimit_USDT"])
    df['log_Depth'] = np.log(df['Effective Depth'])
    df['log_Leverage'] = np.log(df['maxLeverage'])
    
    # 其余代码保持不变...

    X = df[['log_Depth', 'log_Leverage']]
    y = df['log_MaxNominal']
    X_const = sm.add_constant(X)

    ols_model = sm.OLS(y, X_const).fit()
    robust_model = ols_model.get_robustcov_results(cov_type='HC3')

    # 输出结果
    print("\n=== 回归结果 ===")
    print(ols_model.summary())
    print("\n=== 异方差稳健标准误 (HC3) 结果 ===")
    print(robust_model.summary())

    # VIF 检测
    vif_data = pd.DataFrame({
        "变量": X_const.columns,
        "VIF": [variance_inflation_factor(X_const.values, i) for i in range(X_const.shape[1])]
    })
    print("\n=== 多重共线性检测（VIF） ===")
    print(vif_data)

    # 异方差检验
    bp_labels = ['LM统计量', 'LM的p值', 'F统计量', 'F的p值']
    bp_test = het_breuschpagan(ols_model.resid, X_const)
    print("\n=== 异方差检验（Breusch–Pagan） ===")
    print(dict(zip(bp_labels, bp_test)))

    # 残差正态性检验
    jb_stat, jb_p = jarque_bera(ols_model.resid)
    shapiro_stat, shapiro_p = shapiro(ols_model.resid)
    print("\n=== 残差正态性检验 ===")
    print(f"Jarque-Bera: 统计量={jb_stat:.4f}, p值={jb_p:.4f}")
    print(f"Shapiro-Wilk: 统计量={shapiro_stat:.4f}, p值={shapiro_p:.4f}")

    # 绘图
    fig, axes = plt.subplots(1, 3, figsize=(15, 4))
    sns.histplot(ols_model.resid, kde=True, ax=axes[0])
    axes[0].set_title("Residuals_Distribution")
    sm.qqplot(ols_model.resid, line='45', fit=True, ax=axes[1])
    axes[1].set_title("QQ Plot")
    axes[2].scatter(ols_model.fittedvalues, ols_model.resid)
    axes[2].axhline(0, color='red', linestyle='--')
    axes[2].set_xlabel("Predicted_Value")
    axes[2].set_ylabel("Residuals")
    axes[2].set_title("PredictedValue vs Residuals")
    plt.tight_layout()
    plt.show()

    # 交叉验证
    kf = KFold(n_splits=5, shuffle=True, random_state=42)
    cv_model = LinearRegression()
    cv_scores = cross_val_score(cv_model, X, y, cv=kf, scoring='r2')
    print("\n=== 交叉验证 R² ===")
    print(f"平均 R²: {cv_scores.mean():.4f}, 各折 R²: {cv_scores}")


# =========================
# ======== 主程序 =========
# =========================
if __name__ == "__main__":
    # 1. 读取数据
    depth_df, leverage_df = load_data("明细数据 Details-2025-07-31 11-28-36.xlsx", "kucoin_futures_risk_limits.csv")

    # 2. 预处理深度数据
    depth_agg = preprocess_depth_data(depth_df)

    # 3. 清洗杠杆数据
    leverage_df = clean_leverage_data(leverage_df)

    # 4. 获取价格
    price_map = fetch_kucoin_prices()

    # 5. 合并数据
    merged = merge_data(depth_agg, leverage_df, price_map)

    # 6. 添加有效深度
    df = add_effective_depth(merged)

    # 7. 计算偏离度
    df, agg_deviation = calculate_deviation(df)
    
    df.to_excel("raw_deviation_data.xlsx", index=False)
    agg_deviation.to_excel("agg_deviation_data.xlsx", index=False)

    print("✅ 已保存 raw_deviation_data.xlsx 和 agg_deviation_data.xlsx")

    merged = merge_binance_max_leverage("agg_deviation_data.xlsx", "leverage_brackets_final.xlsx")
    # 8. 输出偏离分析图
    # print_deviation(df, agg_deviation)
    # 8. 回归分析
    # run_regression(df)
    