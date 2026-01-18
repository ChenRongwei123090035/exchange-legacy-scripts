import requests
import pandas as pd
import logging

# ----------------------
# 日志配置
# ----------------------
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

# ----------------------
# 请求 Binance 抵押率 API
# ----------------------
def fetch_collateral_data():
    url = "https://www.binance.com/bapi/margin/v2/friendly/margin/collateral-rate"
    logging.info(f"请求数据: {url}")
    response = requests.get(url, timeout=10)
    response.raise_for_status()
    return response.json()

# ----------------------
# 处理数据
# ----------------------
def process_data(raw_json):
    collateral_rates = raw_json.get("data", {}).get("collateralRates", [])
    processed_rows = []

    for item in collateral_rates:
        assets = item.get("assetNames", [])
        rank = item.get("rank", None)
        collaterals = item.get("collaterals", [])

        for asset in assets:
            for tier_info in collaterals:
                processed_rows.append({
                    "asset": asset,
                    "rank": rank,
                    "tier": float(tier_info.get("tier", 0)),
                    "discountRate": float(tier_info.get("discountRate", 0)),
                    "fastNumber": float(tier_info.get("fastNumber", 0))
                })

    return pd.DataFrame(processed_rows)

# ----------------------
# 主函数
# ----------------------
def main():
    logging.info("开始从 Binance 前端接口获取资产阶梯质押率数据...")
    raw_data = fetch_collateral_data()
    df = process_data(raw_data)

    logging.info(f"数据处理完成，共 {len(df)} 行")
    print(df.head())

    # 可选：保存为 CSV
    df.to_csv("binance_collateral_rates.csv", index=False, encoding="utf-8")
    logging.info("已保存为 binance_collateral_rates.csv")

if __name__ == "__main__":
    main()
