import logging
import math
from typing import Dict, List, Optional

import pandas as pd
import requests

# --- 配置 ---
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

COMMON_QUOTES = ["USDT", "USDC", "USD", "BTC", "ETH", "BUSD", "TUSD", "TRY", "EUR"]
OUTPUT_CSV = "kucoin_funding_rate_review.csv"
MAPPING_FILE = "sqllab_untitled_query_6_20251010T081515.csv"


def safe_get(url, params=None, headers=None, timeout=15):
    try:
        r = requests.get(url, params=params, headers=headers, timeout=timeout)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        logger.warning("GET %s failed: %s", url, e)
        return None


def parse_symbol(sym: Optional[str]):
    if not sym or not isinstance(sym, str):
        return (None, None)
    s = sym.strip().upper()
    s = s.replace("PERP", "").replace("M", "")
    for sep in ("-", "_", "/"):
        if sep in s:
            parts = s.split(sep)
            if len(parts) >= 2:
                return (parts[0], parts[1])
    for q in COMMON_QUOTES:
        if s.endswith(q):
            base = s[:-len(q)]
            if base:
                return (base, q)
    return (None, None)


def normalize_symbol(base, quote):
    if not base or not quote:
        return None
    return f"{base.upper()}-{quote.upper()}"


def extract_list(json_obj):
    if json_obj is None:
        return []
    if isinstance(json_obj, list):
        return json_obj
    if isinstance(json_obj, dict):
        for key in ("data", "result", "symbols", "list", "rows", "pairs", "vipCoinList"):
            v = json_obj.get(key)
            if isinstance(v, list):
                return v
    return []


def load_and_prepare_mapping(file_path=MAPPING_FILE, kucoin_symbols: Optional[List[str]] = None):
    try:
        df_map = pd.read_csv(file_path)
        df_map = df_map[["exchange", "trading_pair", "trading_pair_mapping"]].drop_duplicates().copy()

        mapping_dict: Dict[str, Dict[str, str]] = {}

        for _, row in df_map.iterrows():
            kucoin_raw = str(row["trading_pair"]).strip()
            exchange = str(row["exchange"]).strip()
            external_raw = str(row["trading_pair_mapping"]).strip()

            b_kc, q_kc = parse_symbol(kucoin_raw)
            k_symbol = normalize_symbol(b_kc, q_kc)
            if not k_symbol:
                continue

            mapping_dict.setdefault(k_symbol, {})

            b_ext, q_ext = parse_symbol(external_raw)
            external_symbol = normalize_symbol(b_ext, q_ext)

            if external_symbol and exchange in {"Binance", "Bybit"}:
                mapping_dict[k_symbol][exchange] = external_symbol

        logger.info("✅ 精确映射加载完成：%s 个 KuCoin 对应关系。", len(mapping_dict))

        if kucoin_symbols:
            mapped_keys = set(mapping_dict.keys())
            normalized_universe = {
                normalize_symbol(*parse_symbol(sym)): sym for sym in kucoin_symbols
            }
            unmatched = [
                norm for norm in normalized_universe.keys() if norm and norm not in mapped_keys
            ]

            all_external_symbols = set()
            for exchange_map in mapping_dict.values():
                all_external_symbols.update(exchange_map.values())

            for symbol in unmatched:
                if symbol in all_external_symbols:
                    mapping_dict.setdefault(symbol, {})["AutoMatched"] = symbol

            logger.info("🔁 自动补充匹配 %s 个未在映射表中的 KuCoin 合约。", len(unmatched))

        return mapping_dict

    except FileNotFoundError:
        logger.error("❌ 映射文件未找到：%s", file_path)
        return {}
    except Exception as e:
        logger.error("⚠️ 处理映射表出错：%s", e)
        return {}


def fetch_kucoin_futures():
    records = []
    KUCOIN_UPPER_FIELD = "fundingRateCap"
    KUCOIN_LOWER_FIELD = "fundingRateFloor"

    payload = safe_get("https://api-futures.kucoin.com/api/v1/contracts/active")
    for it in extract_list(payload):
        sym_raw = it.get("symbol")
        upper = it.get(KUCOIN_UPPER_FIELD)
        lower = it.get(KUCOIN_LOWER_FIELD)
        if sym_raw and upper is not None and lower is not None:
            base, quote = parse_symbol(sym_raw)
            norm_symbol = normalize_symbol(base, quote)
            if not norm_symbol:
                continue
            try:
                records.append(
                    {
                        "symbol_raw": sym_raw.strip(),
                        "symbol": norm_symbol,
                        "K_upper": float(upper),
                        "K_lower": float(lower),
                    }
                )
            except ValueError:
                logger.warning("KuCoin: Skipping %s due to non-numeric rate limits.", sym_raw)

    logger.info("KuCoin Futures: Fetched %s contracts.", len(records))
    if not records:
        return pd.DataFrame(columns=["symbol_raw", "symbol", "K_upper", "K_lower"])
    return pd.DataFrame(records)


def fetch_binance_futures():
    data = {}
    payload = safe_get("https://fapi.binance.com/fapi/v1/fundingInfo")
    for it in extract_list(payload):
        sym_raw = it.get("symbol")
        upper_str = it.get("adjustedFundingRateCap")
        lower_str = it.get("adjustedFundingRateFloor")
        if sym_raw and upper_str and lower_str:
            base, quote = parse_symbol(sym_raw)
            norm_symbol = normalize_symbol(base, quote)
            if not norm_symbol:
                continue
            try:
                data[norm_symbol] = {
                    "symbol_raw": sym_raw.strip(),
                    "B_upper": float(upper_str),
                    "B_lower": float(lower_str),
                }
            except ValueError:
                continue

    logger.info("Binance Futures: Fetched %s special-adjusted contracts.", len(data))
    return data


def fetch_bybit_futures():
    data = {}
    payload = safe_get(
        "https://api.bybit.com/v5/market/instruments-info", params={"category": "linear", "limit": 1000}
    )
    if payload and "result" in payload and "list" in payload["result"]:
        for it in extract_list(payload["result"]["list"]):
            if (
                it.get("contractType") == "LinearPerpetual"
                and it.get("status") == "Trading"
                and it.get("quoteCoin") == "USDT"
            ):
                sym_raw = it.get("symbol")
                upper = it.get("upperFundingRate")
                lower = it.get("lowerFundingRate")
                if sym_raw and upper is not None and lower is not None:
                    base, quote = parse_symbol(sym_raw)
                    norm_symbol = normalize_symbol(base, quote)
                    if not norm_symbol:
                        continue
                    try:
                        data[norm_symbol] = {
                            "symbol_raw": sym_raw.strip(),
                            "Y_upper": float(upper),
                            "Y_lower": float(lower),
                        }
                    except ValueError:
                        continue

    logger.info("Bybit Futures: Fetched %s contracts.", len(data))
    return data


def build_comparison():
    logger.info("Fetching all futures data...")
    df_ku = fetch_kucoin_futures()
    dict_bi = fetch_binance_futures()
    dict_by = fetch_bybit_futures()

    mapping_table = load_and_prepare_mapping(
        file_path=MAPPING_FILE, kucoin_symbols=df_ku["symbol"].tolist() if not df_ku.empty else None
    )

    review_list = []

    for _, row in df_ku.iterrows():
        ku_norm_symbol = row["symbol"]
        ku_raw_symbol = row["symbol_raw"]
        k_upper = row["K_upper"]
        k_lower = row["K_lower"]

        mappings = mapping_table.get(ku_norm_symbol, {})

        bi_symbol = mappings.get("Binance", ku_norm_symbol)
        by_symbol = mappings.get("Bybit", ku_norm_symbol)

        bi_entry = dict_bi.get(bi_symbol) or dict_bi.get(ku_norm_symbol)
        by_entry = dict_by.get(by_symbol) or dict_by.get(ku_norm_symbol)

        b_upper = bi_entry["B_upper"] if bi_entry else float("nan")
        b_lower = bi_entry["B_lower"] if bi_entry else float("nan")
        y_upper = by_entry["Y_upper"] if by_entry else float("nan")
        y_lower = by_entry["Y_lower"] if by_entry else float("nan")

        external_uppers = [r for r in (b_upper, y_upper) if not math.isnan(r)]
        max_ext_upper = max(external_uppers) if external_uppers else float("nan")
        diff_value = max_ext_upper - k_upper if not math.isnan(max_ext_upper) else float("nan")

        needs_review = False
        if not math.isnan(max_ext_upper):
            needs_review = not math.isclose(k_upper, max_ext_upper, rel_tol=1e-9)

        review_list.append(
            {
                "symbol": ku_raw_symbol,
                "needs_review": needs_review,
                "diff_K_vs_External": diff_value,
                "K_upper": k_upper,
                "B_upper": b_upper,
                "Y_upper": y_upper,
                "K_lower": k_lower,
                "B_lower": b_lower,
                "Y_lower": y_lower,
            }
        )

    df_review = pd.DataFrame(review_list)
    if df_review.empty:
        logger.info("No contracts found that need review based on upper limit comparison.")
        return df_review

    return df_review.sort_values(by=["needs_review", "K_upper"], ascending=[False, False])[
        [
            "symbol",
            "needs_review",
            "diff_K_vs_External",
            "K_upper",
            "B_upper",
            "Y_upper",
            "K_lower",
            "B_lower",
            "Y_lower",
        ]
    ]


if __name__ == "__main__":
    print("正在加载映射表并获取资金费率数据...")
    df = build_comparison()
    print(df)
    if df is not None and not df.empty:
        df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8-sig")
        print("\n--- 任务完成 ---")
        print(f"已成功生成待审查合约文件: {OUTPUT_CSV}")
        print(f"需要审查和调整的合约数量: {df.shape[0]}")
        print("\n--- 待审查合约（KuCoin 上限降序 - 前10行） ---")
        print(df.head(10).to_string())
    elif df is not None and df.empty:
        print("\n--- 任务完成 ---")
        print("未发现需要审查或调整的合约。")
    else:
        print("\n--- 任务失败 ---")
        print("资金费率数据抓取或映射表加载失败，请检查网络连接或CSV文件路径。")
