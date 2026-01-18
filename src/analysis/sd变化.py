import pandas as pd
import os

# 1. 读取14天的每日结果文件
folder_path = "/Users/samuelchen/Desktop/指数差值/变化差值"
all_files = [f for f in os.listdir(folder_path) if f.startswith("9.") and f.endswith(".csv")]

# 2. 合并每日数据 + 新增【旧sd大于新sd(Y/N)】列（关键：先算这列才能统计）
dfs = []
for file in all_files:
    file_path = os.path.join(folder_path, file)
    df = pd.read_csv(
        file_path,
        usecols=['合约', '旧指数单日sd', '新指数单日sd', '日期'],
        parse_dates=["日期"],
        dtype={
            '旧指数单日sd': float,
            '新指数单日sd': float
        }
    )
    # -------------------------- 新增：计算每日的比较结果 --------------------------
    # 当天旧指数sd > 新指数sd → 标记'Y'，否则'N'
    df['旧sd大于新sd(Y/N)'] = df.apply(
        lambda x: 'Y' if x['旧指数单日sd'] > x['新指数单日sd'] else 'N',
        axis=1  # axis=1 表示按“行”计算
    )
    # -----------------------------------------------------------------------------
    dfs.append(df)

merged_df = pd.concat(dfs, ignore_index=True)

# 3. 按合约分组计算14天汇总统计（现在可以加比较列的统计了）
summary_stats = merged_df.groupby("合约").agg(
    # 均值：14天平均波动水平
    旧指数14天平均sd=('旧指数单日sd', lambda x: round(x.mean(), 8)),
    新指数14天平均sd=('新指数单日sd', lambda x: round(x.mean(), 8)),
    
    # 最大值：14天内的极端波动
    旧指数14天最大sd=('旧指数单日sd', lambda x: round(x.max(), 8)),
    新指数14天最大sd=('新指数单日sd', lambda x: round(x.max(), 8)),
    
    # -------------------------- 新增：比较列的统计 --------------------------
    旧sd大于新sd的天数=('旧sd大于新sd(Y/N)', lambda x: sum(x == 'Y')),  # 统计'Y'的次数（即符合条件的天数）
    总有效天数=('日期', lambda x: x.nunique()),  # 统计不重复的日期数（避免某天多条数据重复计算）
    旧sd大于新sd的占比=('旧sd大于新sd(Y/N)', lambda x: round(sum(x == 'Y') / len(x) * 100, 2))  # 转成百分比，更直观
    # -----------------------------------------------------------------------------
).reset_index()

# 4. 计算新旧指数平均sd的差值
summary_stats["sd差值(旧-新)"] = round(
    summary_stats['旧指数14天平均sd'] - summary_stats['新指数14天平均sd'],
    8
)

# 5. 按“sd差值(旧-新)”降序排序
summary_stats = summary_stats.sort_values(by="sd差值(旧-新)", ascending=False)

# 6. 输出结果并保存
print("14天标准差汇总统计结果（前10条）：")
print(summary_stats.head(10))

summary_stats.to_excel("./14天标准差汇总统计.xlsx", index=False)
print("\n结果已保存至：./14天标准差汇总统计.xlsx")


