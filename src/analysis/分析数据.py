import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy.stats import pearsonr, spearmanr
import statsmodels.api as sm

# 设置中文显示
plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
plt.rcParams["axes.unicode_minus"] = False

def enhanced_analysis():
    """修复后的增强版深度与质押率相关性分析"""
    # 核心参数
    depth_num = 5  # 5%深度
    fix_investment = 300000
    key_threshold = 100000  # 关键阈值10万u
    outlier_cutoff = 0.1  # 质押率低于此值视为异常
    
    # 1. 数据读取与基础处理
    try:
        spot_details = pd.read_excel('明细数据 Details-2025-08-26 10-35-15.xlsx')
        staking_rates = pd.read_csv('collateral_rates_with_staking.csv')
    except Exception as e:
        print(f"数据读取错误: {e}")
        return
    
    # 提取必要字段
    spot_details['asset'] = spot_details['交易对 Symbol'].apply(
        lambda x: x.split('/')[0] if '/' in x else x
    )
    depth_col = f'{depth_num}%深度 {depth_num}% Depth'
    rate_col = f'rate@{fix_investment}USD_binance'
    
    # 合并与初步清洗
    merged_data = pd.merge(
        spot_details[spot_details['币种分层 Coin Type'] != '头部币'],
        staking_rates[['asset', rate_col]],
        on='asset',
        how='inner'
    )[['asset', depth_col, rate_col, '币种分层 Coin Type']].dropna()
    
    # 2. 异常值清洗
    clean_data = merged_data[
        (merged_data[rate_col] > outlier_cutoff) &
        (merged_data[depth_col] > 0) &
        (merged_data[rate_col] <= 1)
    ].copy()
    
    # 关键修复：提前创建深度对数列（在分段回归前）
    clean_data['深度对数'] = np.log10(clean_data[depth_col] + 1)
    
    print(f"原始数据量: {len(merged_data)} 条")
    print(f"清洗异常值后数据量: {len(clean_data)} 条（剔除质押率≤{outlier_cutoff}的异常点）")
    
    # 3. 细化区间划分
    bins = [0, 50000, 60000, 70000, 80000, 90000, 100000, float('inf')]
    labels = ['<5万u', '5-6万u', '6-7万u', '7-8万u', '8-9万u', '9-10万u', '>10万u']
    clean_data['深度细分区间'] = pd.cut(clean_data[depth_col], bins=bins, labels=labels, right=False)
    
    # 4. 反向分析：按质押率区间统计深度分布
    rate_bins = [0.1, 0.3, 0.5, 0.7, 0.9, 1.0]
    rate_labels = ['0.1-0.3', '0.3-0.5', '0.5-0.7', '0.7-0.9', '0.9-1.0']
    clean_data['质押率区间'] = pd.cut(clean_data[rate_col], bins=rate_bins, labels=rate_labels, right=False)
    
    # 修复分组警告：添加observed=True
    rate_depth_stats = clean_data.groupby('质押率区间', observed=True)[depth_col].agg(
        平均深度=('mean'), 中位数深度=('median'), 样本量=('count')
    )
    
    # 5. 分段回归分析（现在可以正常访问深度对数列）
    below_threshold = clean_data[clean_data[depth_col] <= key_threshold]
    above_threshold = clean_data[clean_data[depth_col] > key_threshold]
    
    # 阈值前回归模型
    x_below = sm.add_constant(below_threshold['深度对数'])
    model_below = sm.OLS(below_threshold[rate_col], x_below).fit()
    
    # 阈值后回归模型
    x_above = sm.add_constant(above_threshold['深度对数'])
    model_above = sm.OLS(above_threshold[rate_col], x_above).fit()
    
    print("\n===== 分段回归系数（对数深度） =====")
    print(f"阈值前（≤10万u）斜率: {model_below.params['深度对数']:.4f}, R²: {model_below.rsquared:.4f}")
    print(f"阈值后（>10万u）斜率: {model_above.params['深度对数']:.4f}, R²: {model_above.rsquared:.4f}")
    
    # 6. 相关性计算
    log_pearson, _ = pearsonr(clean_data['深度对数'], clean_data[rate_col])
    print(f"\n清洗后对数深度与质押率的皮尔逊系数: {log_pearson:.4f}")
    
    # 7. 可视化
    plt.figure(figsize=(20, 16))
    
    # 7.1 细化区间的质押率分布
    plt.subplot(2, 2, 1)
    sns.boxplot(data=clean_data, x='深度细分区间', y=rate_col, order=labels)
    plt.axhline(y=1, color='r', linestyle='--', label='质押率=1')
    plt.axvline(x=5.5, color='g', linestyle='--', label='10万u阈值线')
    plt.title('细化深度区间的质押率分布（剔除极端低质押率）')
    plt.xlabel(f'{depth_num}%深度细分区间')
    plt.ylabel('质押率')
    plt.xticks(rotation=30)
    plt.legend()
    plt.grid(alpha=0.3)
    
    # 7.2 分段回归可视化
    plt.subplot(2, 2, 2)
    sns.scatterplot(data=clean_data, x='深度对数', y=rate_col, 
                   hue=clean_data[depth_col] > key_threshold,
                   palette={True: 'red', False: 'blue'}, alpha=0.6)
    
    # 绘制两段回归线
    x_range = np.linspace(clean_data['深度对数'].min(), clean_data['深度对数'].max(), 100)
    plt.plot(x_range, model_below.params['const'] + model_below.params['深度对数'] * x_range, 
             'b--', label=f'阈值前回归（斜率={model_below.params["深度对数"]:.4f}）')
    plt.plot(x_range, model_above.params['const'] + model_above.params['深度对数'] * x_range, 
             'r--', label=f'阈值后回归（斜率={model_above.params["深度对数"]:.4f}）')
    
    plt.axvline(x=np.log10(key_threshold + 1), color='g', linestyle='-', label='10万u对数阈值')
    plt.title(f'分段回归对比（皮尔逊系数：{log_pearson:.4f}）')
    plt.xlabel(f'log10({depth_num}%深度 + 1)')
    plt.ylabel('质押率')
    plt.legend()
    plt.grid(alpha=0.3)
    
    # 7.3 反向分析：质押率区间的深度分布
    plt.subplot(2, 2, 3)
    sns.barplot(data=rate_depth_stats.reset_index(), x='质押率区间', y='平均深度')
    plt.axhline(y=key_threshold, color='g', linestyle='--', label='10万u阈值')
    plt.title('不同质押率区间的平均深度对比')
    plt.xlabel('质押率区间')
    plt.ylabel(f'平均{depth_num}%深度（u）')
    plt.legend()
    plt.grid(alpha=0.3, axis='y')
    
    # 7.4 各区间样本量与质押率均值
    interval_stats = clean_data.groupby('深度细分区间', observed=True)[rate_col].agg(
        质押率均值=('mean'), 样本量=('count')
    ).reset_index()
    
    plt.subplot(2, 2, 4)
    ax = sns.barplot(data=interval_stats, x='深度细分区间', y='质押率均值', color='skyblue')
    plt.xticks(rotation=30)
    plt.title('各深度区间的质押率均值与样本量')
    plt.xlabel(f'{depth_num}%深度细分区间')
    plt.ylabel('质押率均值')
    
    # 标注样本量
    for i, row in enumerate(interval_stats.itertuples()):
        ax.text(i, row.质押率均值 + 0.02, f'n={row.样本量}', 
                ha='center', fontsize=9)
    
    plt.grid(alpha=0.3, axis='y')
    
    plt.tight_layout()
    plt.savefig('enhanced_correlation_analysis.png', dpi=300, bbox_inches='tight')
    print("\n增强分析图表已保存为 'enhanced_correlation_analysis.png'")
    print("\n===== 质押率区间的深度统计 =====")
    print(rate_depth_stats)
    plt.show()

if __name__ == "__main__":
    enhanced_analysis()
