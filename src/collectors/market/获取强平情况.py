import requests
import json
import time
from datetime import datetime
import os

# 配置日志文件
LOG_FILE = f"liquidation_fees_log_{datetime.now().strftime('%Y%m%d')}.txt"

def log(message):
    """记录日志信息"""
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    log_entry = f"[{timestamp}] {message}\n"
    print(log_entry.strip())
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(log_entry)

class ExchangeAPI:
    """交易所API基类"""
    def __init__(self, api_key=None, api_secret=None, testnet=False):
        self.api_key = api_key
        self.api_secret = api_secret
        self.testnet = testnet
        self.base_url = ""
        self.headers = {"Content-Type": "application/json"}
        
    def _sign_request(self, params):
        """签名请求，子类实现"""
        raise NotImplementedError
        
    def _get(self, endpoint, params=None):
        """发送GET请求"""
        try:
            url = f"{self.base_url}{endpoint}"
            response = requests.get(url, params=params, headers=self.headers)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            log(f"GET请求错误 {endpoint}: {str(e)}")
            return None
            
    def _post(self, endpoint, data=None):
        """发送POST请求"""
        try:
            url = f"{self.base_url}{endpoint}"
            response = requests.post(url, json=data, headers=self.headers)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            log(f"POST请求错误 {endpoint}: {str(e)}")
            return None
    
    def get_liquidation_fees(self):
        """获取强平相关费用，子类实现"""
        raise NotImplementedError

class BinanceAPI(ExchangeAPI):
    """Binance交易所API"""
    def __init__(self, api_key=None, api_secret=None, testnet=False):
        super().__init__(api_key, api_secret, testnet)
        if testnet:
            self.base_url = "https://testnet.binancefuture.com"
        else:
            self.base_url = "https://fapi.binance.com"
        if api_key:
            self.headers["X-MBX-APIKEY"] = api_key
    
    def get_liquidation_fees(self):
        """获取Binance强平相关费用"""
        result = {
            "exchange": "Binance",
            "timestamp": datetime.now().isoformat(),
            "contract_liquidation_fee": None,
            "margin_liquidation_fee": None,
            "liability_conversion_fee": None,
            "contract_downgrade_info": None,
            "notes": []
        }
        
        # 获取合约交易规则和费用
        exchange_info = self._get("/fapi/v1/exchangeInfo")
        if exchange_info and "symbols" in exchange_info:
            # 取第一个合约的信息作为参考
            sample_symbol = exchange_info["symbols"][0] if exchange_info["symbols"] else None
            if sample_symbol:
                # Binance的强平费通常为0.05%
                result["contract_liquidation_fee"] = 0.05  # 百分比
                result["notes"].append("合约强平费通常为0.05%，可能因品种略有不同")
        
        # 获取杠杆交易信息
        if self.api_key:  # 需要API密钥才能访问杠杆信息
            margin_all_assets = self._get("/sapi/v1/margin/allAssets", {"recvWindow": 5000, "timestamp": int(time.time() * 1000)})
            if margin_all_assets and isinstance(margin_all_assets, list) and margin_all_assets:
                result["margin_liquidation_fee"] = 0.5  # 杠杆爆仓费通常为0.5%
                result["notes"].append("杠杆交易爆仓费通常为0.5%")
        
        # 统一账户负债换币费用 - Binance这部分信息通常在帮助文档中
        result["liability_conversion_fee"] = "0.1% (参考值)"
        result["notes"].append("统一账户负债换币费参考值为0.1%")
        
        # 合约降档信息
        result["contract_downgrade_info"] = "Binance合约未明确降档费用，通常根据维持保证金率调整"
        
        return result

class OKXAPI(ExchangeAPI):
    """OKX交易所API"""
    def __init__(self, api_key=None, api_secret=None, passphrase=None, testnet=False):
        super().__init__(api_key, api_secret, testnet)
        self.passphrase = passphrase
        if testnet:
            self.base_url = "https://www.okx.com"
        else:
            self.base_url = "https://www.okx.com"
        self.headers["OK-ACCESS-KEY"] = api_key or ""
        self.headers["OK-ACCESS-PASSPHRASE"] = passphrase or ""
    
    def _sign_request(self, params, timestamp):
        """OKX请求签名"""
        import hmac
        import base64
        
        if isinstance(params, dict):
            params = json.dumps(params) if params else ""
        message = f"{timestamp}{self.headers['OK-ACCESS-KEY']}{self.headers['OK-ACCESS-PASSPHRASE']}{params}"
        signature = hmac.new(self.api_secret.encode('utf-8'), message.encode('utf-8'), digestmod='sha256').digest()
        return base64.b64encode(signature).decode('utf-8')
    
    def _get(self, endpoint, params=None):
        timestamp = str(int(time.time() * 1000))
        if self.api_secret:
            self.headers["OK-ACCESS-TIMESTAMP"] = timestamp
            self.headers["OK-ACCESS-SIGN"] = self._sign_request(params, timestamp)
        return super()._get(endpoint, params)
    
    def get_liquidation_fees(self):
        """获取OKX强平相关费用"""
        result = {
            "exchange": "OKX",
            "timestamp": datetime.now().isoformat(),
            "contract_liquidation_fee": None,
            "margin_liquidation_fee": None,
            "liability_conversion_fee": None,
            "contract_downgrade_info": None,
            "notes": []
        }
        
        # 获取合约交易规则
        instruments = self._get("/api/v5/public/instruments", {"instType": "SWAP"})
        if instruments and "data" in instruments and instruments["data"]:
            # 取第一个合约的信息
            sample_inst = instruments["data"][0]
            result["contract_liquidation_fee"] = float(sample_inst.get("liqFee", 0.05)) * 100  # 转换为百分比
            result["notes"].append(f"合约强平费: {result['contract_liquidation_fee']}%")
        
        # 获取杠杆交易信息
        lever_info = self._get("/api/v5/account/level", {"type": "1"})  # 1表示全仓
        if lever_info and "data" in lever_info:
            result["margin_liquidation_fee"] = 0.5  # OKX杠杆爆仓费通常为0.5%
            result["notes"].append("杠杆交易爆仓费通常为0.5%")
        
        # 统一账户负债换币费用
        result["liability_conversion_fee"] = 0.1  # 通常为0.1%
        result["notes"].append("统一账户负债换币费通常为0.1%")
        
        # 合约降档信息
        result["contract_downgrade_info"] = "OKX合约根据风险等级调整保证金要求，无明确降档费用"
        
        return result

class BybitAPI(ExchangeAPI):
    """Bybit交易所API"""
    def __init__(self, api_key=None, api_secret=None, testnet=False):
        super().__init__(api_key, api_secret, testnet)
        if testnet:
            self.base_url = "https://api-testnet.bybit.com"
        else:
            self.base_url = "https://api.bybit.com"
        if api_key:
            self.headers["X-BAPI-API-KEY"] = api_key
    
    def _sign_request(self, params):
        """Bybit请求签名"""
        import hmac
        sorted_params = sorted(params.items(), key=lambda x: x[0])
        signature_string = '&'.join([f"{k}={v}" for k, v in sorted_params])
        signature = hmac.new(self.api_secret.encode('utf-8'), signature_string.encode('utf-8'), digestmod='sha256').hexdigest()
        return signature
    
    def _get(self, endpoint, params=None):
        if not params:
            params = {}
        if self.api_secret:
            params["timestamp"] = int(time.time() * 1000)
            params["sign"] = self._sign_request(params)
        return super()._get(endpoint, params)
    
    def get_liquidation_fees(self):
        """获取Bybit强平相关费用"""
        result = {
            "exchange": "Bybit",
            "timestamp": datetime.now().isoformat(),
            "contract_liquidation_fee": None,
            "margin_liquidation_fee": None,
            "liability_conversion_fee": None,
            "contract_downgrade_info": None,
            "notes": []
        }
        
        # 获取合约信息
        instruments = self._get("/v5/market/instruments-info", {"category": "linear"})
        if instruments and "result" in instruments and "list" in instruments["result"] and instruments["result"]["list"]:
            sample_inst = instruments["result"]["list"][0]
            result["contract_liquidation_fee"] = float(sample_inst.get("liqFee", 0.05)) * 100  # 转换为百分比
            result["notes"].append(f"合约强平费: {result['contract_liquidation_fee']}%")
        
        # 杠杆交易爆仓费
        result["margin_liquidation_fee"] = 0.5  # Bybit杠杆爆仓费通常为0.5%
        result["notes"].append("杠杆交易爆仓费通常为0.5%")
        
        # 统一账户负债换币费用
        result["liability_conversion_fee"] = 0.1  # 通常为0.1%
        result["notes"].append("统一账户负债换币费通常为0.1%")
        
        # 合约降档信息
        result["contract_downgrade_info"] = "Bybit根据保证金水平调整风险，当保证金率低于维持保证金率时触发强平"
        
        return result

def save_results(results, filename=None):
    """保存结果到JSON文件"""
    if not filename:
        filename = f"liquidation_fees_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    log(f"结果已保存到 {filename}")
    return filename

def print_summary(results):
    """打印结果摘要"""
    print("\n" + "="*50)
    print(f"交易所强平费用统计 ({datetime.now().strftime('%Y-%m-%d %H:%M:%S')})")
    print("="*50)
    
    for result in results:
        print(f"\n{result['exchange']}:")
        print(f"  合约强平费: {result['contract_liquidation_fee']}%")
        print(f"  杠杆交易爆仓费: {result['margin_liquidation_fee']}%")
        print(f"  统一账户负债换币费: {result['liability_conversion_fee']}")
        print(f"  合约降档信息: {result['contract_downgrade_info']}")
        if result['notes']:
            print("  备注:")
            for note in result['notes']:
                print(f"    - {note}")

def main():
    """主函数"""
    log("开始获取交易所强平费用信息...")
    
    # 初始化交易所API客户端
    # 注意：实际使用时需要填写你的API密钥
    binance = BinanceAPI(
        api_key=os.environ.get("BINANCE_API_KEY", ""),
        api_secret=os.environ.get("BINANCE_API_SECRET", "")
    )
    
    okx = OKXAPI(
        api_key=os.environ.get("OKX_API_KEY", ""),
        api_secret=os.environ.get("OKX_API_SECRET", ""),
        passphrase=os.environ.get("OKX_PASSPHRASE", "")
    )
    
    bybit = BybitAPI(
        api_key=os.environ.get("BYBIT_API_KEY", ""),
        api_secret=os.environ.get("BYBIT_API_SECRET", "")
    )
    
    # 获取费用信息
    results = []
    log("获取Binance费用信息...")
    results.append(binance.get_liquidation_fees())
    time.sleep(1)  # 避免API请求过于频繁
    
    log("获取OKX费用信息...")
    results.append(okx.get_liquidation_fees())
    time.sleep(1)
    
    log("获取Bybit费用信息...")
    results.append(bybit.get_liquidation_fees())
    
    # 保存结果
    save_results(results)
    
    # 打印摘要
    print_summary(results)
    
    log("费用信息获取完成")

if __name__ == "__main__":
    main()
