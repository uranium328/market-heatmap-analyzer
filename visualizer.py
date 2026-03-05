import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

def set_style():
    """Set global plotting style for a premium light look."""
    plt.style.use('default') # Reset dark bg
    sns.set_theme(style="whitegrid", rc={"axes.facecolor": "#ffffff", "figure.facecolor": "#f0f2f5"})
    # 使支援中文字體 (優先使用微軟正黑體)
    plt.rcParams['font.sans-serif'] = ['Microsoft JhengHei', 'PingFang HK', 'Arial', 'sans-serif']
    plt.rcParams['axes.unicode_minus'] = False # 讓負號正常顯示

def format_large_number(num):
    """Format large numbers to readable string (e.g., 1.5M, 20K) to save space."""
    if pd.isna(num):
        return ""
    if num >= 1_000_000_000:
        return f"{num / 1_000_000_000:.1f}B"
    elif num >= 1_000_000:
        return f"{num / 1_000_000:.1f}M"
    elif num >= 1_000:
        return f"{num / 1_000:.1f}K"
    else:
        return f"{num:.0f}"
    plt.rcParams['text.color'] = '#333333'
    plt.rcParams['axes.labelcolor'] = '#333333'
    plt.rcParams['xtick.color'] = '#555555'
    plt.rcParams['ytick.color'] = '#555555'
    plt.rcParams['grid.color'] = '#e0e0e0'

def plot_heatmaps(volume_df: pd.DataFrame, volatility_df: pd.DataFrame, symbol: str) -> plt.Figure:
    """
    Plot 7x24 Volume and Volatility heatmaps and return the Figure object.
    """
    if volatility_df.empty:
        print("沒有圖表資料可供繪製。")
        return None

    set_style()
    
    has_volume = not volume_df.empty
    
    # Adjust subplots based on whether volume is available
    if has_volume:
        fig, axes = plt.subplots(2, 1, figsize=(14, 10))
        ax_vol = axes[0]
        ax_volat = axes[1]
    else:
        fig, ax_volat = plt.subplots(1, 1, figsize=(14, 5))
        
    fig.suptitle(f"{symbol} - 7x24 活躍度熱力圖", fontsize=18, fontweight='bold', color='#1a73e8', y=0.96)
    
    if has_volume:
        sns.heatmap(
            volume_df, 
            ax=ax_vol, 
            cmap='Blues', # Clean light theme palette
            annot=False,
            fmt=".0f",
            annot_kws={"size": 9},
            linewidths=0.5,
            linecolor='#e0e0e0',
            cbar_kws={'label': '平均交易量'}
        )
        ax_vol.set_title("各小時平均交易量熱區 (本地時間)", fontsize=14, pad=10)
        ax_vol.set_xlabel("小時 (本地時間)", fontsize=11)
        ax_vol.set_ylabel("星期", fontsize=11)
        
    sns.heatmap(
        volatility_df, 
        ax=ax_volat, 
        cmap='YlOrRd', # Warm distinct colors for volatility in light mode
        annot=True, 
        annot_kws={"size": 8},
        fmt=".2f", 
        linewidths=0.5,
        linecolor='#e0e0e0',
        cbar_kws={'label': '平均波動率 (%)'}
    )
    ax_volat.set_title("各小時平均波動率熱區 (%) (本地時間)", fontsize=14, pad=10)
    ax_volat.set_xlabel("小時 (本地時間)", fontsize=11)
    ax_volat.set_ylabel("星期", fontsize=11)
    
    # Instead of tight_layout which can sometimes fail with Tkinter embedding, use subplots_adjust
    fig.subplots_adjust(left=0.1, right=0.95, top=0.9, bottom=0.1, hspace=0.3)
    return fig
    
def plot_bar_charts(weekly_df: pd.DataFrame, monthly_df: pd.DataFrame, symbol: str) -> plt.Figure:
    """
    Plot 2x2 Bar charts for Weekly and Monthly aggregates and return the Figure object.
    """
    if weekly_df.empty or monthly_df.empty:
        return None
        
    set_style()
    
    has_volume = 'volume' in weekly_df.columns
    
    if has_volume:
        fig, axes = plt.subplots(2, 2, figsize=(14, 10))
        axes_week_vol = axes[0, 0]
        axes_week_volat = axes[0, 1]
        axes_month_vol = axes[1, 0]
        axes_month_volat = axes[1, 1]
    else:
        fig, axes = plt.subplots(2, 1, figsize=(14, 10))
        axes_week_volat = axes[0]
        axes_month_volat = axes[1]
        
    fig.suptitle(f"{symbol} - 季節性慣性分析", fontsize=18, fontweight='bold', color='#1a73e8', y=0.96)
    
    # Weekly
    if has_volume:
        sns.barplot(x=weekly_df.index, y=weekly_df['volume'], ax=axes_week_vol, palette="Blues_d", hue=weekly_df.index, legend=False)
        axes_week_vol.set_title("每週各天平均交易量", fontsize=13)
        axes_week_vol.set_ylabel("交易量")
        axes_week_vol.set_xlabel("")
    
    sns.barplot(x=weekly_df.index, y=weekly_df['volatility'], ax=axes_week_volat, palette="YlOrRd_d", hue=weekly_df.index, legend=False)
    axes_week_volat.set_title("每週各天平均波動率 (%)", fontsize=13)
    axes_week_volat.set_ylabel("波動率 (%)")
    axes_week_volat.set_xlabel("")
    
    # Monthly
    if has_volume:
        sns.barplot(x=monthly_df.index, y=monthly_df['volume'], ax=axes_month_vol, palette="Blues_d", hue=monthly_df.index, legend=False)
        axes_month_vol.set_title("每月平均交易量", fontsize=13)
        axes_month_vol.set_ylabel("交易量")
        axes_month_vol.set_xlabel("")
    
    sns.barplot(x=monthly_df.index, y=monthly_df['volatility'], ax=axes_month_volat, palette="YlOrRd_d", hue=monthly_df.index, legend=False)
    axes_month_volat.set_title("每月平均波動率 (%)", fontsize=13)
    axes_month_volat.set_ylabel("波動率 (%)")
    axes_month_volat.set_xlabel("")
    
    # Add static text labels on top of the bars
    if has_volume:
        for container in axes_week_vol.containers:
            labels = [format_large_number(v.get_height()) for v in container]
            axes_week_vol.bar_label(container, labels=labels, fontsize=8, color='#333333', padding=2)
        
    for container in axes_week_volat.containers:
        axes_week_volat.bar_label(container, fmt='%.2f', fontsize=8, color='#333333', padding=2)

    if has_volume:
        for container in axes_month_vol.containers:
            # Monthly bars are denser, rotating the labels slightly helps
            labels = [format_large_number(v.get_height()) for v in container]
            axes_month_vol.bar_label(container, labels=labels, fontsize=8, color='#333333', padding=2)
        
    for container in axes_month_volat.containers:
        axes_month_volat.bar_label(container, fmt='%.2f', fontsize=8, color='#333333', padding=2)

    # Subplots adjust gives more explicit control over the left margin to prevent '交易量' text from cutting off
    fig.subplots_adjust(left=0.08, right=0.95, top=0.9, bottom=0.08, wspace=0.2, hspace=0.3)
    return fig

def show_plots():
    """Display all generated plots interactively."""
    plt.show()
