import requests
import json
import time
import pandas as pd
from bs4 import BeautifulSoup
from datetime import datetime

# 配置日志
import logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# 浏览器请求头，解决403 Forbidden问题
DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
    "Referer": "https://www.google.com/",
    "DNT": "1",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1"
}

class CollateralRatioScraper:
    def __init__(self):
        # 交易所API端点
        self.binance_api_url = "https://api.binance.com"
        self.bybit_api_url = "https://api.bybit.com"
        
        # 网页URL
        self.binance_faq_url = "https://www.binance.com/en/support/faq/detail/29b45c485d664028b9ca1cdf90b24f6f"
        self.binance_margin_fee_url = "https://www.binance.com/en/margin-fee"
        self.bybit_uta_url = "https://www.bybit.com/en/help-center/article/Introduction-to-Bybit-Unified-Trading-Account"
        self.bybit_uta_announcement_url = "https://www.bybit.com/en/announcement-info/fullstock-leverage-uta/"
        
        # 存储数据
        self.binance_data = {}
        self.bybit_data = {}
        
        # 用于价格转换的USD汇率
        self.usd_rates = {}

    def _send_request(self, url, is_api=False, params=None):
        """通用请求发送方法，处理headers和错误"""
        try:
            headers = DEFAULT_HEADERS if not is_api else {}
            response = requests.get(url, headers=headers, params=params, timeout=10)
            response.raise_for_status()  # 抛出HTTP错误
            return response
        except requests.exceptions.HTTPError as e:
            logger.error(f"HTTP错误: {str(e)}")
            # 尝试处理403错误，添加更多 headers
            if response.status_code == 403:
                logger.info("尝试使用增强的headers重新请求...")
                enhanced_headers = DEFAULT_HEADERS.copy()
                enhanced_headers["Cookie"] = "cookie_consent=1; _ga=GA1.2.1234567890.1234567890"
                try:
                    response = requests.get(url, headers=enhanced_headers, params=params, timeout=10)
                    response.raise_for_status()
                    return response
                except Exception as e:
                    logger.error(f"增强headers请求仍失败: {str(e)}")
        except Exception as e:
            logger.error(f"请求失败: {str(e)}")
        return None

    def get_binance_collateral_rates(self):
        """从Binance获取抵押率数据 - 优化逻辑：API成功则跳过网页抓取"""
        try:
            logger.info("开始获取Binance抵押率数据...")
            api_success = False  # 标记API是否成功获取关键数据
            
            # 尝试API方式获取抵押率数据（优先方式）
            try:
                # 获取Binance的杠杆资产信息（包含抵押率）
                response = self._send_request(
                    f"{self.binance_api_url}/sapi/v1/margin/allAssets",
                    is_api=True
                )
                if response:
                    margin_assets = response.json()
                    # 检查是否是有效的数据列表
                    if isinstance(margin_assets, list) and len(margin_assets) > 0:
                        self.binance_data['margin_assets'] = margin_assets
                        logger.info(f"从Binance API成功获取{len(margin_assets)}个杠杆资产数据（包含抵押率）")
                        api_success = True  # API获取成功
                    else:
                        logger.warning("Binance API返回的数据格式不正确")
            except Exception as e:
                logger.warning(f"Binance杠杆资产API调用失败: {str(e)}")
            
            # 只有API获取失败时，才进行网页抓取
            if not api_success:
                logger.info("API获取失败，尝试网页抓取...")
                try:
                    response = self._send_request(self.binance_margin_fee_url)
                    if not response:
                        logger.warning("无法获取Binance保证金费率页面")
                        return self.binance_data
                        
                    soup = BeautifulSoup(response.text, 'html.parser')
                    
                    # 查找包含抵押率数据的表格
                    tables = soup.find_all('table')
                    margin_table = None
                    
                    # 遍历表格寻找包含"Collateral Rate"或"抵押率"的表格
                    for table in tables:
                        if "collateral" in table.text.lower() or "抵押率" in table.text:
                            margin_table = table
                            break
                    
                    if margin_table:
                        rows = margin_table.find_all('tr')
                        if len(rows) < 2:
                            logger.warning("找到的Binance表格数据不足")
                            return self.binance_data
                        
                        # 提取表头
                        headers = [th.text.strip() for th in rows[0].find_all('th')]
                        
                        # 提取数据行
                        data = []
                        for row in rows[1:]:
                            cols = [td.text.strip() for td in row.find_all('td')]
                            if cols and len(cols) == len(headers):
                                data.append(dict(zip(headers, cols)))
                        
                        self.binance_data['margin_fee'] = data
                        logger.info(f"从Binance网页成功获取{len(data)}条抵押率相关数据")
                    else:
                        logger.warning("在Binance网页上未找到包含抵押率数据的表格")
                        
                except Exception as e:
                    logger.error(f"Binance网页抓取失败: {str(e)}")
            else:
                logger.info("API已成功获取数据，跳过网页抓取")
                
            # 无论API是否成功，都抓取FAQ补充信息（非关键数据）
            try:
                response = self._send_request(self.binance_faq_url)
                if response:
                    soup = BeautifulSoup(response.text, 'html.parser')
                    
                    # 通用的内容提取方式
                    content_div = soup.find('div', class_=lambda x: x and 'content' in x.lower())
                    if not content_div:
                        content_div = soup.find('div', id=lambda x: x and 'content' in x.lower())
                    
                    if content_div:
                        self.binance_data['faq_content'] = content_div.text.strip()[:500]  # 限制长度
                        logger.info("成功获取Binance FAQ中的抵押率说明")
            except Exception as e:
                logger.warning(f"Binance FAQ页面抓取失败: {str(e)}")
                
            return self.binance_data
            
        except Exception as e:
            logger.error(f"获取Binance抵押率数据时发生错误: {str(e)}")
            return None

    def get_bybit_collateral_rates(self):
        """从Bybit获取抵押率数据 - 优化逻辑：API成功则跳过网页抓取"""
        try:
            logger.info("开始获取Bybit抵押率数据...")
            api_success = False  # 标记API是否成功获取关键数据
            
            # 尝试API方式获取交易对和抵押率信息
            try:
                # 先获取交易对信息
                response = self._send_request(
                    f"{self.bybit_api_url}/v5/market/instruments-info",
                    is_api=True,
                    params={"category": "spot"}
                )
                
                if response:
                    instruments = response.json()
                    
                    if instruments.get("retCode") == 0:
                        instruments_list = instruments.get("result", {}).get("list", [])
                        if instruments_list and len(instruments_list) > 0:
                            self.bybit_data['instruments'] = instruments_list
                            logger.info(f"成功获取Bybit {len(instruments_list)}个交易对信息")
                            
                            # 获取价格用于转换
                            self._get_usd_conversion_rates()
                            
                            # 尝试获取抵押率的专门API
                            response = self._send_request(
                                f"{self.bybit_api_url}/v5/asset/collateral-info",
                                is_api=True,
                                params={"coin": ""}  # 获取所有币种的抵押信息
                            )
                            
                            if response:
                                collateral_info = response.json()
                                if collateral_info.get("retCode") == 0:
                                    collateral_list = collateral_info.get("result", {}).get("list", [])
                                    if collateral_list and len(collateral_list) > 0:
                                        self.bybit_data['collateral_info'] = collateral_list
                                        logger.info(f"成功获取Bybit {len(collateral_list)}个币种的抵押率信息")
                                        api_success = True  # API获取成功
                else:
                    logger.warning("Bybit API请求无响应")
                        
            except Exception as e:
                logger.warning(f"Bybit API调用失败: {str(e)}")
            
            # 只有API获取失败时，才进行网页抓取
            if not api_success:
                logger.info("API获取失败，尝试网页抓取...")
                try:
                    response = self._send_request(self.bybit_uta_url)
                    if not response:
                        logger.warning("无法获取Bybit UTA页面")
                        return self.bybit_data
                        
                    soup = BeautifulSoup(response.text, 'html.parser')
                    
                    # 查找包含抵押率数据的表格
                    tables = soup.find_all('table')
                    if tables:
                        uta_data = []
                        for table in tables:
                            rows = table.find_all('tr')
                            if len(rows) < 2:
                                continue
                                
                            # 提取表头
                            headers = [th.text.strip() for th in rows[0].find_all('th')]
                            if not headers:  # 如果没有表头，尝试从第一行数据作为表头
                                headers = [td.text.strip() for td in rows[0].find_all('td')]
                                data_rows = rows[1:]
                            else:
                                data_rows = rows[1:]
                            
                            # 提取数据行
                            for row in data_rows:
                                cols = [td.text.strip() for td in row.find_all('td')]
                                if cols and len(cols) == len(headers):
                                    uta_data.append(dict(zip(headers, cols)))
                        
                        self.bybit_data['uta_data'] = uta_data
                        logger.info(f"从Bybit UTA页面成功获取{len(uta_data)}条抵押率相关数据")
                        
                        # 转换为USD计价
                        self._convert_bybit_data_to_usd()
                        
                    else:
                        logger.warning("在Bybit UTA网页上未找到数据表格")
                        
                except Exception as e:
                    logger.error(f"Bybit UTA网页抓取失败: {str(e)}")
            else:
                logger.info("API已成功获取数据，跳过网页抓取")
                
            # 无论API是否成功，都抓取公告补充信息
            try:
                response = self._send_request(self.bybit_uta_announcement_url)
                if response:
                    soup = BeautifulSoup(response.text, 'html.parser')
                    
                    content = soup.find('div', class_=lambda x: x and 'article' in x.lower())
                    if not content:
                        content = soup.find('div', class_=lambda x: x and 'content' in x.lower())
                        
                    if content:
                        self.bybit_data['announcement_content'] = content.text.strip()[:500]
                        logger.info("成功获取Bybit UTA公告中的抵押率说明")
            except Exception as e:
                logger.warning(f"Bybit公告页面抓取失败: {str(e)}")
                
            return self.bybit_data
            
        except Exception as e:
            logger.error(f"获取Bybit抵押率数据时发生错误: {str(e)}")
            return None

    def _get_usd_conversion_rates(self):
        """获取USD转换汇率"""
        try:
            logger.info("获取USD转换汇率...")
            
            # 尝试多种方式获取汇率
            rate_sources = [
                # Bybit API
                {
                    "url": f"{self.bybit_api_url}/v5/market/tickers",
                    "params": {"category": "spot"},
                    "parser": self._parse_bybit_tickers
                },
                # 备选：Binance API
                {
                    "url": f"{self.binance_api_url}/api/v3/ticker/price",
                    "params": {},
                    "parser": self._parse_binance_tickers
                }
            ]
            
            for source in rate_sources:
                if self.usd_rates:  # 如果已经获取到汇率，就停止
                    break
                    
                response = self._send_request(source["url"], is_api=True, params=source["params"])
                if response:
                    try:
                        data = response.json()
                        source["parser"](data)  # 调用对应的解析函数
                    except Exception as e:
                        logger.warning(f"解析{source['url']}的汇率数据失败: {str(e)}")
            
            logger.info(f"成功获取{len(self.usd_rates)}种USD转换汇率")
        except Exception as e:
            logger.error(f"获取USD转换汇率失败: {str(e)}")

    def _parse_bybit_tickers(self, data):
        """解析Bybit的ticker数据"""
        if data.get("retCode") == 0:
            for ticker in data.get("result", {}).get("list", []):
                symbol = ticker.get("symbol")
                price = ticker.get("lastPrice")
                if symbol and price and "USD" in symbol:
                    try:
                        self.usd_rates[symbol] = float(price)
                    except ValueError:
                        continue

    def _parse_binance_tickers(self, data):
        """解析Binance的ticker数据"""
        for ticker in data:
            symbol = ticker.get("symbol")
            price = ticker.get("price")
            if symbol and price and "USDT" in symbol:
                try:
                    # 保存如BTCUSDT的价格作为BTC对USD的近似值
                    self.usd_rates[symbol.replace("USDT", "USD")] = float(price)
                except ValueError:
                    continue

    def _convert_bybit_data_to_usd(self):
        """将Bybit数据转换为USD计价"""
        if not self.bybit_data.get('uta_data'):
            logger.warning("没有Bybit数据需要转换")
            return
            
        # 如果没有获取到汇率，尝试使用默认汇率
        if not self.usd_rates:
            logger.warning("没有获取到USD汇率，使用默认汇率")
            self.usd_rates = {
                "BTCUSD": 30000,  # 默认BTC价格
                "ETHUSD": 1800,   # 默认ETH价格
                "USDTUSD": 1.0,
                "USDCUSD": 1.0
            }
            
        try:
            logger.info("开始将Bybit数据转换为USD计价...")
            converted_data = []
            
            for item in self.bybit_data['uta_data']:
                # 尝试从不同字段名获取资产和数量信息
                asset = None
                quantity = None
                
                # 尝试多种可能的字段名
                for asset_key in ['Asset', 'Cryptocurrency', 'Coin', '币种']:
                    asset = item.get(asset_key, '').strip()
                    if asset:
                        break
                        
                for qty_key in ['Quantity', 'Amount', '数量', '金额']:
                    quantity = item.get(qty_key, '').strip()
                    if quantity:
                        break
                
                if asset and quantity:
                    try:
                        quantity_value = float(quantity.replace(',', '').replace('$', ''))
                        
                        # 查找对应的USD汇率
                        rate = 1.0
                        # 尝试精确匹配
                        for symbol in self.usd_rates:
                            if asset in symbol and "USD" in symbol:
                                rate = self.usd_rates[symbol]
                                break
                        
                        # 特殊情况处理
                        if asset == 'USDT' or asset == 'USDC':
                            rate = 1.0
                            
                        usd_value = quantity_value * rate
                        item['USD_Value'] = round(usd_value, 2)
                        converted_data.append(item)
                    except ValueError:
                        logger.warning(f"无法转换 {asset} 的数量 {quantity} 为数值")
                        item['USD_Value'] = None
                        converted_data.append(item)
                else:
                    logger.warning(f"数据缺少资产或数量信息: {item}")
                    converted_data.append(item)
            
            self.bybit_data['uta_data_usd'] = converted_data
            logger.info(f"成功转换{len(converted_data)}条Bybit数据为USD计价")
            
        except Exception as e:
            logger.error(f"转换Bybit数据为USD计价时发生错误: {str(e)}")

    def save_data_to_csv(self):
        """将获取的数据保存为CSV文件"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # 保存Binance数据
            if self.binance_data.get('margin_fee'):
                df_binance = pd.DataFrame(self.binance_data['margin_fee'])
                binance_filename = f"binance_collateral_rates_{timestamp}.csv"
                df_binance.to_csv(binance_filename, index=False)
                logger.info(f"Binance数据已保存至 {binance_filename}")
            elif self.binance_data.get('margin_assets'):
                # 保存API获取的杠杆资产数据
                df_binance = pd.DataFrame(self.binance_data['margin_assets'])
                binance_filename = f"binance_margin_assets_{timestamp}.csv"
                df_binance.to_csv(binance_filename, index=False)
                logger.info(f"Binance杠杆资产数据已保存至 {binance_filename}")
            
            # 保存Bybit数据
            if self.bybit_data.get('collateral_info'):
                # 保存API获取的抵押率数据
                df_bybit = pd.DataFrame(self.bybit_data['collateral_info'])
                bybit_filename = f"bybit_collateral_info_{timestamp}.csv"
                df_bybit.to_csv(bybit_filename, index=False)
                logger.info(f"Bybit API抵押率数据已保存至 {bybit_filename}")
            elif self.bybit_data.get('uta_data_usd'):
                df_bybit = pd.DataFrame(self.bybit_data['uta_data_usd'])
                bybit_filename = f"bybit_collateral_rates_usd_{timestamp}.csv"
                df_bybit.to_csv(bybit_filename, index=False)
                logger.info(f"Bybit USD转换后数据已保存至 {bybit_filename}")
                
            return True
        except Exception as e:
            logger.error(f"保存数据到CSV时发生错误: {str(e)}")
            return False

    def run(self):
        """运行整个数据获取流程"""
        logger.info("开始执行交易所抵押率数据获取流程...")
        
        # 获取Binance数据
        self.get_binance_collateral_rates()
        
        # 等待一会儿，避免请求过于频繁
        time.sleep(5)
        
        # 获取Bybit数据
        self.get_bybit_collateral_rates()
        
        # 保存数据
        self.save_data_to_csv()
        
        logger.info("数据获取流程执行完毕")
        
        # 返回整理后的数据
        return {
            'binance': self.binance_data,
            'bybit': self.bybit_data
        }

if __name__ == "__main__":
    scraper = CollateralRatioScraper()
    result = scraper.run()
    
    # 简单打印获取到的数据量
    if result:
        print("\n获取到的数据统计:")
        if result['binance'].get('margin_fee'):
            print(f"Binance: {len(result['binance']['margin_fee'])} 条网页抵押率数据")
        if result['binance'].get('margin_assets'):
            print(f"Binance: {len(result['binance']['margin_assets'])} 条API杠杆资产数据")
        if result['bybit'].get('collateral_info'):
            print(f"Bybit: {len(result['bybit']['collateral_info'])} 条API抵押率数据")
        if result['bybit'].get('uta_data_usd'):
            print(f"Bybit: {len(result['bybit']['uta_data_usd'])} 条网页抵押率数据 (已转换为USD)")

