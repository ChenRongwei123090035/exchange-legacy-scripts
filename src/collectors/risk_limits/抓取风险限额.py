import requests
import pandas as pd
import time
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE_URL = "https://api-futures.kucoin.com"

# 创建带重试的 Session
session = requests.Session()
retry = Retry(
    total=3,
    backoff_factor=1,
    status_forcelist=[500, 502, 503, 504]
)
adapter = HTTPAdapter(max_retries=retry)
session.mount("https://", adapter)

# 获取所有合约 symbol 列表
def get_contract_symbols():
    url = f"{BASE_URL}/api/v1/contracts/active"
    resp = session.get(url, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    return [item["symbol"] for item in data["data"]]

# 获取单个合约风险限额
def get_risk_limits(symbol):
    url = f"{BASE_URL}/api/v1/contracts/risk-limit/{symbol}"
    resp = session.get(url, timeout=10)
    if resp.status_code != 200:
        print(f"Error fetching {symbol}: {resp.status_code}")
        return []
    return resp.json().get("data", [])

# 抓取全部风险限额
def fetch_all_risk_limits():
    all_data = []
    symbols = get_contract_symbols()

    for i, symbol in enumerate(symbols, start=1):
        print(f"Fetching risk limits for {symbol}")
        try:
            risk_limits = get_risk_limits(symbol)
            for item in risk_limits:
                all_data.append({
                    "symbol": item.get("symbol"),
                    "level": item.get("level"),
                    "minRiskLimit": float(item.get("minRiskLimit", 0)),
                    "maxRiskLimit": float(item.get("maxRiskLimit", 0)),
                    "maxLeverage": float(item.get("maxLeverage", 0)),
                    "initialMargin": float(item.get("initialMargin", 0)),
                    "maintainMargin": float(item.get("maintainMargin", 0))
                })
        except requests.exceptions.RequestException as e:
            print(f"Error fetching {symbol}: {e}")

        # 每次请求间隔
        time.sleep(0.2)

        # 每抓 50 个休息 3 秒，避免触发临时封锁
        if i % 50 == 0:
            print("Sleeping to avoid rate limits...")
            time.sleep(3)

    return pd.DataFrame(all_data)

if __name__ == "__main__":
    df = fetch_all_risk_limits()
    print(df)
    df.to_csv("kucoin_futures_risk_limits.csv", index=False)


