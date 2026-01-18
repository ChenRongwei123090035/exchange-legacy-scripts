import requests
import pandas as pd

url = 'https://www.binance.com/bapi/futures/v1/friendly/future/common/brackets'
resp = requests.get(url)
data = resp.json()

# ✅ 正确提取 brackets 列表
brackets_list = data.get("data", {}).get("brackets", [])

# ✅ 检查一下结构
print("总共有多少币种：", len(brackets_list))
print("第一个币种 symbol：", brackets_list[0]['symbol'])
print("其风险分层数量：", len(brackets_list[0]['riskBrackets']))

# 构建 DataFrame
all_rows = []

for item in brackets_list:
    symbol = item.get("symbol")
    risk_brackets = item.get("riskBrackets", [])

    for i, bracket in enumerate(risk_brackets):
        row = bracket.copy()
        row["symbol"] = symbol
        row["bracket_index"] = i + 1
        row["leverage_range"] = f"{row['minOpenPosLeverage']}x~{row['maxOpenPosLeverage']}x"
        row["notional_range"] = f"{row['bracketNotionalFloor']:,} ~ {row['bracketNotionalCap']:,}"
        row["is_max_risk"] = (i == len(risk_brackets) - 1)
        all_rows.append(row)

df = pd.DataFrame(all_rows)
print(df.head())

# ✅ 保存
df.to_excel("leverage_brackets_final.xlsx", index=False)
