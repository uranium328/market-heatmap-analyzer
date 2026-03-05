import pandas as pd
import pytz

def process_data(df: pd.DataFrame, timezone: str = 'Asia/Taipei') -> pd.DataFrame:
    """
    Process the raw OHLCV DataFrame:
    1. Convert timezone to local timezone.
    2. Calculate volatility.
    """
    if df.empty:
        return df
        
    print(f"正在轉換時區至 {timezone}...")
    target_tz = pytz.timezone(timezone)
    df = df.copy()
    
    # Ensure index is UTC before converting (should be set in fetcher)
    if df.index.tz is None:
        df.index = df.index.tz_localize('UTC')
    
    df.index = df.index.tz_convert(target_tz)
    
    # 2. Feature engineering: Volatility calculation
    print("正在計算波動率...")
    # Volatility = (High - Low) / Open * 100
    # Add a small epsilon to denominator to prevent division by zero just in case
    epsilon = 1e-9
    df['volatility'] = ((df['high'] - df['low']) / (df['open'] + epsilon)) * 100.0
    
    # Calculate some derived time features for grouping later
    df['day_of_week'] = df.index.dayofweek # 0=Monday, 6=Sunday
    df['hour'] = df.index.hour
    df['month'] = df.index.month
    
    return df

def aggregate_for_heatmap(df: pd.DataFrame) -> tuple:
    """
    Aggregate data for 7x24 heatmap.
    Returns:
        tuple: (volume_heatmap_df, volatility_heatmap_df)
    """
    if df.empty:
        return pd.DataFrame(), pd.DataFrame()
        
    # Check if volume exists (some yfinance symbols might lack it)
    has_volume = 'volume' in df.columns
    
    grouped = df.groupby(['day_of_week', 'hour'])
    
    agg_dict = {'volatility': 'mean'}
    if has_volume:
        agg_dict['volume'] = 'mean'
        
    agg_df = grouped.agg(agg_dict).reset_index()
    
    volatility_pivot = agg_df.pivot(index='day_of_week', columns='hour', values='volatility')
    
    volume_pivot = pd.DataFrame()
    if has_volume:
        volume_pivot = agg_df.pivot(index='day_of_week', columns='hour', values='volume')
    
    # Map day of week integers to names for better readability
    day_names = {0: '週一', 1: '週二', 2: '週三', 3: '週四', 4: '週五', 5: '週六', 6: '週日'}
    day_order = ['週一', '週二', '週三', '週四', '週五', '週六', '週日']
    
    volatility_pivot.index = volatility_pivot.index.map(day_names)
    volatility_pivot = volatility_pivot.reindex(day_order)
    
    if has_volume:
        volume_pivot.index = volume_pivot.index.map(day_names)
        volume_pivot = volume_pivot.reindex(day_order)
    
    return volume_pivot, volatility_pivot

def aggregate_for_bar_charts(df: pd.DataFrame) -> tuple:
    """
    Aggregate data for weekly and monthly bar charts.
    Returns:
        tuple: (weekly_agg, monthly_agg)
    """
    if df.empty:
        return pd.DataFrame(), pd.DataFrame()
        
    has_volume = 'volume' in df.columns
    agg_dict = {'volatility': 'mean'}
    if has_volume:
        agg_dict['volume'] = 'mean'
        
    weekly_agg = df.groupby('day_of_week').agg(agg_dict)
    
    day_names = {0: '週一', 1: '週二', 2: '週三', 3: '週四', 4: '週五', 5: '週六', 6: '週日'}
    weekly_agg.index = weekly_agg.index.map(day_names)
    day_order = ['週一', '週二', '週三', '週四', '週五', '週六', '週日']
    weekly_agg = weekly_agg.reindex(day_order)
    
    monthly_agg = df.groupby('month').agg(agg_dict)
    
    month_names = {
        1: '1月', 2: '2月', 3: '3月', 4: '4月', 5: '5月', 6: '6月', 
        7: '7月', 8: '8月', 9: '9月', 10: '10月', 11: '11月', 12: '12月'
    }
    monthly_agg.index = monthly_agg.index.map(month_names)
    month_order = ['1月', '2月', '3月', '4月', '5月', '6月', '7月', '8月', '9月', '10月', '11月', '12月']
    monthly_agg = monthly_agg.reindex(month_order).dropna()
    
    return weekly_agg, monthly_agg

def calculate_summary_stats(df: pd.DataFrame) -> str:
    """
    Calculate high-level summary statistics and return a formatted string report.
    """
    if df.empty:
        return "無資料可用以計算統計數據。"
        
    stats = []
    
    # helper for names
    day_names = {0: '週一', 1: '週二', 2: '週三', 3: '週四', 4: '週五', 5: '週六', 6: '週日'}
    
    # calculate grouped by day and hour for heatmaps equivalents
    hourly_stats = df.groupby(['day_of_week', 'hour']).agg(
        volatility=('volatility', 'mean'),
        **({'volume': ('volume', 'mean')} if 'volume' in df.columns else {})
    ).reset_index()

    stats.append("=" * 30)
    stats.append(" 🎯 最佳交易時段指南 ")
    stats.append("=" * 30 + "\n")
    
    # Overall Most Volatile Hour
    if not hourly_stats['volatility'].isna().all():
        max_volat_idx = hourly_stats['volatility'].idxmax()
        best_v_day = day_names[hourly_stats.loc[max_volat_idx, 'day_of_week']]
        best_v_hour = hourly_stats.loc[max_volat_idx, 'hour']
        best_v_val = hourly_stats.loc[max_volat_idx, 'volatility']
        stats.append(f"🔥 整週波動最大時段: {best_v_day} {int(best_v_hour):02d}:00 (平均 {best_v_val:.2f}%)")
    
    # Overall Highest Volume Hour
    if 'volume' in df.columns and not hourly_stats['volume'].isna().all():
        max_vol_idx = hourly_stats['volume'].idxmax()
        best_dv_day = day_names[hourly_stats.loc[max_vol_idx, 'day_of_week']]
        best_dv_hour = hourly_stats.loc[max_vol_idx, 'hour']
        best_dv_val = hourly_stats.loc[max_vol_idx, 'volume']
        stats.append(f"💰 整週交易量最大時段: {best_dv_day} {int(best_dv_hour):02d}:00 (平均 {best_dv_val:,.0f})")
    
    if 'volume' in df.columns:
        stats.append("\n" + "-" * 30)
        stats.append(" 📊 每日最高交易量時段 (依星期) ")
        stats.append("-" * 30)
        
        for d in range(7):
            day_data = hourly_stats[hourly_stats['day_of_week'] == d]
            if not day_data.empty and not day_data['volume'].isna().all():
                max_row = day_data.loc[day_data['volume'].idxmax()]
                stats.append(f"{day_names[d]}: {int(max_row['hour']):02d}:00 (量: {max_row['volume']:,.0f})")

    stats.append("\n" + "-" * 30)
    stats.append(" ⚡ 每日最大波動率時段 (依星期) ")
    stats.append("-" * 30)
    for d in range(7):
        day_data = hourly_stats[hourly_stats['day_of_week'] == d]
        if not day_data.empty and not day_data['volatility'].isna().all():
            max_row = day_data.loc[day_data['volatility'].idxmax()]
            stats.append(f"{day_names[d]}: {int(max_row['hour']):02d}:00 (波動: {max_row['volatility']:.2f}%)")
            
    stats.append("\n" + "=" * 30)
    stats.append(" 📈 基礎概況數據 ")
    stats.append("=" * 30 + "\n")
    
    stats.append(f"總資料筆數 (小時): {len(df)}")
    stats.append(f"總平均波動率: {df['volatility'].mean():.4f}%")
    if 'volume' in df.columns:
        stats.append(f"每小時平均交易量: {df['volume'].mean():,.0f}")
        
    return "\n".join(stats)
