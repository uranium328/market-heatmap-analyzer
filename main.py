import sys
from data_fetcher import fetch_crypto_data, fetch_forex_data
from data_processor import process_data, aggregate_for_heatmap, aggregate_for_bar_charts
from visualizer import plot_heatmaps, plot_bar_charts, show_plots

def main():
    print("\n" + "=" * 50)
    print("  市場熱力圖分析器 (MVP)  ")
    print("=" * 50)
    
    while True:
        print("\n請選擇市場類型：")
        print("1: 加密貨幣 (例如：BTC/USDT)")
        print("2: 外匯/美股 (例如：EURUSD=X, AAPL)")
        print("q: 退出")
        market_type = input("> ").strip()
        
        if market_type.lower() == 'q':
            print("正在退出...")
            sys.exit(0)
            
        if market_type not in ['1', '2']:
            print("無效的選擇，請重新輸入。")
            continue
            
        symbol = input("請輸入交易代碼： ").strip().upper()
        if not symbol:
            print("代碼不能為空。")
            continue
            
        if market_type == '1':
            df_raw = fetch_crypto_data(symbol, days=365)
        else:
            df_raw = fetch_forex_data(symbol, days=729) # Max 729 days for 1h in yfinance
            
        if df_raw.empty:
            print(f"\n獲取資料失敗，或找不到 {symbol} 的數據。")
            continue
            
        print("\n正在轉換至亞洲/台北 (Asia/Taipei) 時區並處理數據...")
        df_processed = process_data(df_raw, timezone='Asia/Taipei')
        
        print("正在聚合數據...")
        vol_heat, volat_heat = aggregate_for_heatmap(df_processed)
        weekly_bar, monthly_bar = aggregate_for_bar_charts(df_processed)
        
        print("正在生成視覺化圖表...")
        plot_heatmaps(vol_heat, volat_heat, symbol)
        plot_bar_charts(weekly_bar, monthly_bar, symbol)
        
        print("\n顯示圖表中... (請關閉圖表視窗以繼續)")
        show_plots()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n正在退出...")
        sys.exit(0)
