import pandas as pd
import os

# 1. 读取所有每日结果文件
folder_path = "/Users/samuelchen/Desktop/指数差值/差值分布"  # 存放每日导出CSV的文件夹
all_files = [f for f in os.listdir(folder_path) if f.startswith("9.") and f.endswith(".csv")]

# 2. 合并14天原始数据
dfs = []
for file in all_files:
    file_path = os.path.join(folder_path, file)
    # 读取单个文件（确保列名与SQL输出一致）
    df = pd.read_csv(
        file_path,
        usecols=["合约", "diff_median(%)", "diff_95_perc(%)", "diff_max(%)", "数据日期"],
        parse_dates=["数据日期"],  # 解析日期格式
        dtype={
            "diff_median(%)": float,
            "diff_95_perc(%)": float,
            "diff_max(%)": float
        }  # 确保数值类型正确
    )
    dfs.append(df)

# 合并为完整数据集
merged_df = pd.concat(dfs, ignore_index=True)

# 3. 按「合约」分组计算汇总统计值（用英文/拼音命名，符合Python语法）
contract_stats = merged_df.groupby("合约").agg(
    # 均值：14天平均波动水平（对应原“14天diff中位数均值”）
    avg_14d_diff_median=("diff_median(%)", lambda x: round(x.mean(), 6)),
    # 14天diff95分位数均值
    avg_14d_diff_95perc=("diff_95_perc(%)", lambda x: round(x.mean(), 6)),
    # 14天diff最大值均值
    avg_14d_diff_max=("diff_max(%)", lambda x: round(x.mean(), 6)),
    
    # 最大值：14天极端波动（对应原“14天diff中位数最大值”）
    max_14d_diff_median=("diff_median(%)", lambda x: round(x.max(), 6)),
    # 14天diff95分位数最大值
    max_14d_diff_95perc=("diff_95_perc(%)", lambda x: round(x.max(), 6)),
    # 14天diff最大值峰值
    max_14d_diff_max=("diff_max(%)", lambda x: round(x.max(), 6)),
    
    # 标准差：14天波动稳定性
    std_14d_diff_median=("diff_median(%)", lambda x: round(x.std(), 8)),
    
    # 有效统计天数
    valid_days=("数据日期", "nunique")
).reset_index()  # 重置索引，让“合约”列变为普通列

# 4. 按“14天diff中位数均值”降序排序（关注波动大的合约）
contract_stats = contract_stats.sort_values(by="avg_14d_diff_median", ascending=False)

# 5. （可选）给列名添加中文注释（Excel中更易读）
# 定义列名映射：英文列名→中文注释
column_mapping = {
    "合约": "合约",
    "avg_14d_diff_median": "14天diff中位数均值(%)",
    "avg_14d_diff_95perc": "14天diff95分位数均值(%)",
    "avg_14d_diff_max": "14天diff最大值均值(%)",
    "max_14d_diff_median": "14天diff中位数最大值(%)",
    "max_14d_diff_95perc": "14天diff95分位数最大值(%)",
    "max_14d_diff_max": "14天diff最大值峰值(%)",
    "std_14d_diff_median": "14天diff中位数标准差",
    "valid_days": "有效统计天数"
}
# 重命名列（Excel中显示中文，更易理解）
contract_stats_zh = contract_stats.rename(columns=column_mapping)

# 6. 输出结果（控制台打印前10条）
print("14天合约价差汇总统计结果（前10条）：")
print(contract_stats_zh.head(10))

# 7. 保存为Excel（中文列名，方便汇报）
contract_stats_zh.to_excel("./14天价差汇总统计结果.xlsx", index=False)
print("\n汇总结果已保存至：./14天价差汇总统计结果.xlsx")