"""
Script to fetch insurance fund (risk reserve) data from Bybit and OKX via their public REST APIs.

The script defines functions to query:
- Bybit insurance pools: GET /v5/market/insurance
- OKX insurance fund: GET /api/v5/public/insurance-fund

Usage:
    python get_insurance_funds.py

Note: This script requires outbound internet connectivity to call the exchanges' APIs. It may not run
inside restricted environments (e.g., the assistant's sandbox). Run it in your own environment.
"""

import requests
from typing import List, Dict


def fetch_bybit_insurance_pool(coin: str = None) -> Dict:
    """Fetch insurance pool data from Bybit.

    Args:
        coin: Optional coin symbol (uppercase). If provided, returns data for that coin only.

    Returns:
        Parsed JSON response from Bybit API.
    """
    base_url = "https://api.bybit.com/v5/market/insurance"
    params = {}
    if coin:
        params["coin"] = coin.upper()

    response = requests.get(base_url, params=params, timeout=10)
    response.raise_for_status()
    return response.json()


def fetch_okx_insurance_fund(inst_type: str = "SWAP", uly: str = None) -> Dict:
    """Fetch insurance fund data from OKX.

    Args:
        inst_type: Instrument type ("SWAP", "FUTURES", "OPTION"). Defaults to "SWAP" for perpetual swaps.
        uly: Optional underlying symbol for the instrument (e.g., "BTC-USD", "ETH-USD").

    Returns:
        Parsed JSON response from OKX API.
    """
    base_url = "https://www.okx.com/api/v5/public/insurance-fund"
    params = {"instType": inst_type}
    if uly:
        params["uly"] = uly

    response = requests.get(base_url, params=params, timeout=10)
    response.raise_for_status()
    return response.json()


def main():
    # Example: Fetch Bybit insurance pool for all coins
    try:
        bybit_data = fetch_bybit_insurance_pool()
        print("Bybit insurance pool data:")
        print(bybit_data)
    except Exception as e:
        print(f"Error fetching Bybit data: {e}")

    # Example: Fetch OKX insurance fund for multiple underlyings
    underlyings = ["BTC-USDT", "ETH-USDT", "SOL-USDT", "PEPE-USDT"]
    for uly in underlyings:
        try:
            okx_data = fetch_okx_insurance_fund(inst_type="SWAP", uly=uly)
            print(f"\nOKX insurance fund data for {uly}:")
            print(okx_data)
        except Exception as e:
            print(f"Error fetching OKX data for {uly}: {e}")


if __name__ == "__main__":
    main()
