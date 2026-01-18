import pandas as pd

# ----------------------------
# 加载数据
# ----------------------------
binance_df = pd.read_csv('binance_collateral_rates.csv')
bybit_df = pd.read_csv('bybit_collateral_rates_20250822_161349.csv')

# ----------------------------
# Binance 数据处理
# ----------------------------
if 'discountRate' not in binance_df.columns:
    raise ValueError("缺少 discountRate 字段，请检查 Binance 返回数据")

binance_max = binance_df.loc[
    binance_df.groupby('asset')['discountRate'].idxmax()
].reset_index(drop=True)

binance_min = binance_df.loc[
    binance_df[binance_df['discountRate'] > 0]
    .groupby('asset')['discountRate'].idxmin()
].reset_index(drop=True)

binance_result = pd.merge(
    binance_max[['asset', 'discountRate', 'tier']].rename(columns={
        'discountRate': 'max_rate',
        'tier': 'max_tier'
    }),
    binance_min[['asset', 'discountRate', 'tier']].rename(columns={
        'discountRate': 'min_rate',
        'tier': 'min_tier'
    }),
    on='asset',
    how='outer'
)
binance_result['max_value_usd'] = None
binance_result['min_value_usd'] = None
binance_result['exchange'] = 'Binance'

# ----------------------------
# Bybit 数据处理
# ----------------------------
bybit_max = bybit_df.loc[
    bybit_df.groupby('currency')['collateral_ratio'].idxmax()
].reset_index(drop=True)

bybit_min = bybit_df.loc[
    bybit_df[bybit_df['collateral_ratio'] > 0]
    .groupby('currency')['collateral_ratio'].idxmin()
].reset_index(drop=True)

bybit_result = pd.merge(
    bybit_max[['currency', 'collateral_ratio', 'max_value_usd']].rename(columns={
        'currency': 'asset',
        'collateral_ratio': 'max_rate'
    }),
    bybit_min[['currency', 'collateral_ratio', 'max_value_usd']].rename(columns={
        'currency': 'asset',
        'collateral_ratio': 'min_rate'
    }),
    on='asset',
    how='outer'
)
bybit_result = bybit_result.rename(columns={
    'max_value_usd_x': 'max_value_usd',
    'max_value_usd_y': 'min_value_usd'
})
bybit_result['max_tier'] = None
bybit_result['min_tier'] = None
bybit_result['exchange'] = 'Bybit'

# ----------------------------
# 计算统一量级下的质押率
# ----------------------------
usd_levels = [100000, 300000, 500000, 1000000, 2000000, 3000000, 5000000, 50000000, 500000000]

def calculate_binance_rate(asset, amount):
    rows = binance_df[binance_df['asset'] == asset]
    row = rows[rows['tier'] >= amount].nsmallest(1, 'tier')
    return row['discountRate'].iloc[0] if not row.empty else None

def calculate_bybit_rate(asset, amount):
    rows = bybit_df[bybit_df['currency'] == asset]
    row = rows[rows['max_value_usd'] >= amount].nsmallest(1, 'max_value_usd')
    return row['collateral_ratio'].iloc[0] if not row.empty else None

for level in usd_levels:
    binance_result[f'rate@{level}USD'] = binance_result['asset'].apply(lambda a: calculate_binance_rate(a, level))
    bybit_result[f'rate@{level}USD'] = bybit_result['asset'].apply(lambda a: calculate_bybit_rate(a, level))

# ----------------------------
# 合并 Binance 和 Bybit 数据
# ----------------------------
merged_df = pd.merge(
    binance_result, 
    bybit_result, 
    on="asset", 
    how="outer", 
    suffixes=("_binance", "_bybit")
)

# 保存为 CSV
merged_df.to_csv("merged_collateral.csv", index=False, encoding="utf-8-sig")
print("合并后的数据已导出：merged_collateral.csv")

