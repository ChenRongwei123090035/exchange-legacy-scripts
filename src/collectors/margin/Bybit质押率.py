import requests
import time
import pandas as pd
from datetime import datetime

# 配置日志
import logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class BybitCollateralScraper:
    def __init__(self):
        # Bybit API端点
        self.bybit_api_url = "https://api.bybit.com"
        self.collateral_endpoint = "/v5/crypto-loan-common/collateral-data"
        
        # 存储数据
        self.collateral_data = {}
        self.liquidation_data = {}
        
        # 用于价格转换的USD汇率
        self.usd_rates = {}

    def _send_api_request(self, endpoint, params=None):
        """发送API请求的通用方法"""
        try:
            url = f"{self.bybit_api_url}{endpoint}"
            logger.info(f"调用Bybit API: {url}")
            
            # 不需要鉴权，无需API密钥
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()  # 抛出HTTP错误
            return response.json()
        except requests.exceptions.HTTPError as e:
            logger.error(f"API HTTP错误: {str(e)}")
            logger.error(f"响应内容: {response.text[:200]}")  # 显示部分响应内容
        except Exception as e:
            logger.error(f"API请求失败: {str(e)}")
        return None

    def get_collateral_data(self, currency=None):
        """获取质押币种数据"""
        try:
            logger.info("开始获取Bybit质押币种数据...")
            
            # 构建请求参数
            params = {}
            if currency:
                params["currency"] = currency  # 可选：指定单个币种
            
            # 调用API
            response = self._send_api_request(self.collateral_endpoint, params)
            
            if response and response.get("retCode") == 0:
                result = response.get("result", {})
                
                # 提取抵押率配置数据
                if "collateralRatioConfigList" in result:
                    self.collateral_data = result["collateralRatioConfigList"]
                    logger.info(f"成功获取{len(self.collateral_data)}组抵押率配置数据")
                
                # 提取清算顺序数据
                if "currencyLiquidationList" in result:
                    self.liquidation_data = result["currencyLiquidationList"]
                    logger.info(f"成功获取{len(self.liquidation_data)}个币种的清算顺序数据")
                
                # 处理数据格式，便于后续使用
                self._process_collateral_data()
                
                # 获取USD汇率用于价值转换
                self._get_usd_conversion_rates()
                
                return True
            else:
                error_msg = response.get("retMsg", "未知错误") if response else "无响应"
                logger.warning(f"获取质押币种数据失败: {error_msg}")
                return False
                
        except Exception as e:
            logger.error(f"获取质押币种数据时发生错误: {str(e)}")
            return False

    def _process_collateral_data(self):
        """处理抵押率数据，转换为更易用的格式"""
        try:
            processed = []
            
            for config in self.collateral_data:
                # 拆分币种列表
                currencies = config.get("currencies", "").split(",")
                
                # 处理每个抵押率区间
                for ratio_info in config.get("collateralRatioList", []):
                    for currency in currencies:
                        if currency:  # 确保币种不为空
                            processed.append({
                                "currency": currency.strip(),
                                "collateral_ratio": float(ratio_info.get("collateralRatio", 0)),
                                "min_value": float(ratio_info.get("minValue", 0)),
                                "max_value": float(ratio_info.get("maxValue", 0))
                            })
            
            # 保存处理后的数据
            self.processed_collateral = processed
            logger.info(f"已处理{len(processed)}条抵押率数据记录")
            
        except Exception as e:
            logger.error(f"处理抵押率数据时发生错误: {str(e)}")
            self.processed_collateral = []

    def _get_usd_conversion_rates(self):
        """从API获取USD转换汇率"""
        try:
            logger.info("获取USD转换汇率...")
            
            # 调用Bybit的ticker API获取价格
            ticker_response = self._send_api_request(
                "/v5/market/tickers",
                params={"category": "spot"}
            )
            
            if ticker_response and ticker_response.get("retCode") == 0:
                for ticker in ticker_response.get("result", {}).get("list", []):
                    symbol = ticker.get("symbol")
                    price = ticker.get("lastPrice")
                    if symbol and price and "USD" in symbol:
                        try:
                            self.usd_rates[symbol] = float(price)
                        except ValueError:
                            continue
            
            logger.info(f"成功获取{len(self.usd_rates)}种USD转换汇率")
        except Exception as e:
            logger.error(f"获取USD转换汇率失败: {str(e)}")

    def add_usd_values(self):
        """为抵押率数据添加USD价值计算"""
        if not hasattr(self, 'processed_collateral') or not self.processed_collateral:
            logger.warning("没有可处理的抵押率数据")
            return
            
        if not self.usd_rates:
            logger.warning("没有USD汇率数据，无法计算USD价值")
            return
            
        try:
            logger.info("为抵押率数据添加USD价值计算...")
            
            for item in self.processed_collateral:
                currency = item['currency']
                usd_price = None
                
                # 查找对应的USD汇率
                for symbol, rate in self.usd_rates.items():
                    if currency in symbol and "USD" in symbol:
                        usd_price = rate
                        break
                
                # 稳定币处理
                if currency in ["USDT", "USDC", "TUSD", "DAI"]:
                    usd_price = 1.0
                    
                if usd_price:
                    # 计算该区间的USD价值范围
                    item['min_value_usd'] = round(item['min_value'] * usd_price, 2)
                    item['max_value_usd'] = round(item['max_value'] * usd_price, 2)
                    item['usd_price'] = round(usd_price, 4)
                else:
                    item['min_value_usd'] = None
                    item['max_value_usd'] = None
                    item['usd_price'] = None
                
        except Exception as e:
            logger.error(f"添加USD价值计算时发生错误: {str(e)}")

    def save_data_to_csv(self):
        """将获取的数据保存为CSV文件"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # 保存抵押率数据
            if hasattr(self, 'processed_collateral') and self.processed_collateral:
                df_collateral = pd.DataFrame(self.processed_collateral)
                collateral_filename = f"bybit_collateral_rates_{timestamp}.csv"
                df_collateral.to_csv(collateral_filename, index=False)
                logger.info(f"Bybit抵押率数据已保存至 {collateral_filename}")
            
            # 保存清算顺序数据
            if self.liquidation_data:
                df_liquidation = pd.DataFrame(self.liquidation_data)
                liquidation_filename = f"bybit_liquidation_order_{timestamp}.csv"
                df_liquidation.to_csv(liquidation_filename, index=False)
                logger.info(f"Bybit清算顺序数据已保存至 {liquidation_filename}")
                
            return True
        except Exception as e:
            logger.error(f"保存数据到CSV时发生错误: {str(e)}")
            return False

    def run(self, currency=None):
        """运行整个数据获取流程"""
        logger.info("开始执行Bybit质押币种数据获取流程...")
        
        # 获取质押币种数据
        success = self.get_collateral_data(currency)
        
        if success:
            # 添加USD价值计算
            self.add_usd_values()
            
            # 保存数据
            self.save_data_to_csv()
        
        logger.info("数据获取流程执行完毕")
        
        return {
            'collateral_data': self.processed_collateral if hasattr(self, 'processed_collateral') else [],
            'liquidation_data': self.liquidation_data
        }

if __name__ == "__main__":
    # 初始化抓取器
    scraper = BybitCollateralScraper()
    
    # 运行抓取器，可以指定单个币种，如scraper.run("BTC")，不指定则获取所有币种
    result = scraper.run()  # 获取所有币种
    # 如需获取单个币种，使用: result = scraper.run("BTC")
    
    # 打印获取到的数据量
    if result:
        print("\n获取到的数据统计:")
        print(f"抵押率数据: {len(result['collateral_data'])} 条记录")
        print(f"清算顺序数据: {len(result['liquidation_data'])} 条记录")
