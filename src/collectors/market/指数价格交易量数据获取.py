import requests
import pandas as pd
from typing import Dict, List
import time

class CoinGeckoSpotData:
    """修正版现货数据获取（含验证后的币种ID）"""
    
    BASE_URL = "https://api.coingecko.com/api/v3"
    
    # 修正后的币种ID映射（根据您的验证结果更新）
    COIN_ID_MAP = {
    'BTC': 'bitcoin',
    'SOL': 'solana',
    'AVAX': 'avalanche-2',
    'ADA': 'cardano',
    'DOGE': 'dogecoin',
    'SUI': 'sui',
    'ENA': 'ethena',   # 修正
    # 'ARB': 'arb',
    # 'INJ': 'injective',    # 修正
    'APT': 'aptos',
    # 'ZORA': 'zora'       # 这个在 CoinGecko 里没有
    }

    
    # 目标交易所名单（全小写）
    TARGET_EXCHANGES = {
        'okex', 'binance', 'gateio', 'kucoin', 'bybit', 'coinbase',
        'mexc', 'bitget', 'kraken', 'gemini', 'bingx', 'bitmart',
        'bitfinex', 'bitstamp', 'lbank', 'crypto', 'coinex'
    }
    
    # 交易所别名映射
    EXCHANGE_ALIAS = {
        'gate.io': 'gateio',
        'binance us': 'binance',
        'kucoin futures': 'kucoin'
    }

    @classmethod
    def normalize_exchange(cls, name: str) -> str:
        """标准化交易所名称"""
        name = name.lower()
        for alias, standard in cls.EXCHANGE_ALIAS.items():
            if alias in name:
                return standard
        return name

    @classmethod
    def get_spot_volumes(cls, symbol: str, retry: int = 3) -> dict:
        """获取指定币种的现货交易量"""
        coin_id = cls.COIN_ID_MAP.get(symbol.upper())
        if not coin_id:
            print(f"❌ 未知币种符号: {symbol}")
            return {}

        url = f"{cls.BASE_URL}/coins/{coin_id}/tickers"

        for attempt in range(retry):
            try:
                response = requests.get(url, timeout=15)
                if response.status_code == 429:  # 限流
                    wait_time = 10 * (attempt + 1)
                    print(f"⚠️ {symbol} 请求太频繁，等待 {wait_time} 秒后重试...")
                    time.sleep(wait_time)
                    continue

                response.raise_for_status()
                data = response.json()

                volumes = {}
                for ticker in data.get('tickers', []):
                    exchange = cls.normalize_exchange(ticker['market']['name'])
                    if exchange not in cls.TARGET_EXCHANGES:
                        continue

                    pair = f"{ticker['base']}/{ticker['target']}".lower()
                    if any(q in pair for q in ['usdt', 'usd', 'busd', 'btc', 'eth']):
                        volumes[exchange] = volumes.get(exchange, 0) + ticker['converted_volume']['usd']

                print(f"✅ {symbol} 获取到 {len(volumes)}/{len(cls.TARGET_EXCHANGES)} 家交易所数据")
                time.sleep(6)  # 限流保护：每次请求后等 6 秒
                return volumes

            except Exception as e:
                print(f"❌ {symbol} 获取失败: {e}")
                time.sleep(5)

        return {}


def generate_report(symbol: str, volumes: Dict[str, float]) -> pd.DataFrame:
    """生成全量交易所报告（包含0值交易所）"""
    if not volumes:
        return pd.DataFrame()
    
    # 补全所有目标交易所（缺失的填充0）
    all_exchanges = CoinGeckoSpotData.TARGET_EXCHANGES
    complete_volumes = {exch: volumes.get(exch, 0.0) for exch in all_exchanges}
    
    total_vol = sum(complete_volumes.values())
    df = pd.DataFrame(
        [(exch, f"${vol:,.0f}", f"{vol/total_vol:.2%}" if total_vol > 0 else "0.00%") 
         for exch, vol in complete_volumes.items()],
        columns=['Exchange', '24h Volume(USD)', 'Market Share']
    )
    return df.sort_values('24h Volume(USD)', ascending=False)

if __name__ == "__main__":
    # 目标币种列表
    TARGET_SYMBOLS = ['ENA', 'ARB', 'INJ', 'APT']
    
    for symbol in TARGET_SYMBOLS:
        print(f"\n=== Processing {symbol} ===")
        volumes = CoinGeckoSpotData.get_spot_volumes(symbol)
        report = generate_report(symbol, volumes)
        
        if not report.empty:
            # 保存CSV
            csv_file = f"{symbol}_spot_volumes.csv"
            report.to_csv(csv_file, index=False)
            print(f"✅ 数据已保存到 {csv_file}")
            
            # 打印完整结果
            with pd.option_context('display.max_rows', None):
                print(f"\n{symbol} 现货交易量分布:")
                print(report.to_string(index=False))
        else:
            print("⚠️ 未获取到有效数据")