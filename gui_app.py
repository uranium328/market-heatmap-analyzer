import customtkinter as ctk
import threading
import sys
import io
import matplotlib
matplotlib.use('Agg') # Prevent RuntimeError: main thread is not in main loop when drawing in background
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# Import our backend modules
from data_fetcher import fetch_crypto_data, fetch_forex_data
from data_processor import process_data, aggregate_for_heatmap, aggregate_for_bar_charts, calculate_summary_stats
from visualizer import plot_heatmaps, plot_bar_charts

# --- Define Market Categories and Symbols ---
MARKET_CATEGORIES = {
    "加密貨幣 (Crypto)": {
        "type": "crypto",
        "symbols": ["BTC/USDT", "ETH/USDT", "SOL/USDT", "BNB/USDT", "DOGE/USDT", "XRP/USDT"]
    },
    "美股 (US Stocks)": {
        "type": "forex",
        "symbols": ["AAPL", "TSLA", "NVDA", "MSFT", "AMZN", "GOOGL", "META", "NFLX", "AMD"]
    },
    "台股 (Taiwan Stocks)": {
        "type": "forex",
        "symbols": ["2330.TW", "2317.TW", "2454.TW", "2881.TW", "2308.TW", "2382.TW", "2603.TW", "0050.TW"]
    },
    "期貨 (Futures)": {
        "type": "forex",
        "symbols": ["ES=F", "NQ=F", "CL=F", "GC=F", "SI=F"]
    },
    "外匯 (Forex)": {
        "type": "forex",
        "symbols": ["EURUSD=X", "JPY=X", "GBPUSD=X", "AUDUSD=X", "USDCAD=X", "EURJPY=X"]
    }
}

class StdoutRedirector(io.StringIO):
    """A helper class to redirect stdout to a CustomTkinter textbox."""
    def __init__(self, textbox):
        super().__init__()
        self.textbox = textbox

    def write(self, string):
        # We need to use after() to insert into the GUI thread safely
        self.textbox.after(0, self.update_textbox, string)

    def update_textbox(self, string):
        try:
            self.textbox.configure(state="normal")
            self.textbox.insert("end", string)
            self.textbox.see("end")
            self.textbox.configure(state="disabled")
        except Exception:
            pass # Ignore if textbox or app is already destroyed

class MarketAnalyzerApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # --- Window Setup ---
        self.title("市場熱力圖分析器 (Market Heatmap Analyzer)")
        self.geometry("1400x900")
        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")

        # --- Layout Configuration ---
        self.grid_columnconfigure(0, weight=1, minsize=280) # Left panel (Controls & Logs - narrower)
        self.grid_columnconfigure(1, weight=5)              # Right panel (Charts - wider)
        self.grid_rowconfigure(0, weight=1)

        # ---------------------------------------------------------
        # Left Panel: Controls and Logs
        # ---------------------------------------------------------
        self.left_frame = ctk.CTkFrame(self, corner_radius=10)
        self.left_frame.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        self.left_frame.grid_rowconfigure(4, weight=1) # Log box expands

        # 1. Title
        title_label = ctk.CTkLabel(self.left_frame, text="設定控制台", font=ctk.CTkFont(size=20, weight="bold"))
        title_label.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="w")

        # 2. Category Selection (Dropdown/OptionMenu)
        cat_label = ctk.CTkLabel(self.left_frame, text="請選擇市場分類", font=ctk.CTkFont(size=14))
        cat_label.grid(row=1, column=0, padx=20, pady=(10, 0), sticky="w")
        
        self.category_var = ctk.StringVar(value="加密貨幣 (Crypto)")
        self.category_menu = ctk.CTkOptionMenu(
            self.left_frame, 
            values=list(MARKET_CATEGORIES.keys()),
            variable=self.category_var,
            command=self.update_symbol_options,
            width=250
        )
        self.category_menu.grid(row=2, column=0, padx=20, pady=(5, 10), sticky="w")

        # 3. Symbol Selection (ComboBox)
        symbol_label = ctk.CTkLabel(self.left_frame, text="請選擇或輸入代碼", font=ctk.CTkFont(size=14))
        symbol_label.grid(row=3, column=0, padx=20, pady=(5, 0), sticky="w")
        
        self.symbol_var = ctk.StringVar(value="BTC/USDT")
        self.symbol_combo = ctk.CTkComboBox(
            self.left_frame, 
            values=MARKET_CATEGORIES["加密貨幣 (Crypto)"]["symbols"],
            variable=self.symbol_var,
            width=250
        )
        self.symbol_combo.grid(row=4, column=0, padx=20, pady=(5, 20), sticky="w")

        # 4. Analyze Button
        self.analyze_button = ctk.CTkButton(self.left_frame, text="開始分析", command=self.start_analysis_thread, font=ctk.CTkFont(size=14, weight="bold"))
        self.analyze_button.grid(row=6, column=0, padx=20, pady=(0, 20), sticky="ew")

        # 5. Log Output Box
        log_label = ctk.CTkLabel(self.left_frame, text="執行日誌", font=ctk.CTkFont(size=14))
        log_label.grid(row=7, column=0, padx=20, pady=(0, 0), sticky="w")
        
        self.log_textbox = ctk.CTkTextbox(self.left_frame, width=300, height=300, state="disabled", font=ctk.CTkFont(family="Consolas", size=12))
        self.log_textbox.grid(row=8, column=0, padx=20, pady=(5, 20), sticky="nsew")

        # Redirect standard output to our textbox
        sys.stdout = StdoutRedirector(self.log_textbox)

        # ---------------------------------------------------------
        # Right Panel: Visualizations
        # ---------------------------------------------------------
        self.right_frame = ctk.CTkFrame(self, corner_radius=10)
        self.right_frame.grid(row=0, column=1, padx=(0, 10), pady=10, sticky="nsew")
        self.right_frame.grid_propagate(False) # Fix: Prevent children from resizing the frame, which causes layout jumping
        self.right_frame.grid_rowconfigure(0, weight=1)
        self.right_frame.grid_columnconfigure(0, weight=1)

        self.tabview = ctk.CTkTabview(self.right_frame)
        self.tabview.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        
        self.tab_heatmaps = self.tabview.add("熱力圖 (Heatmaps)")
        self.tab_barcharts = self.tabview.add("長條圖 (Bar Charts)")
        self.tab_stats = self.tabview.add("統計數據 (Statistics)")
        
        # We will store the canvas widgets so we can destroy them before redrawing
        self.canvas_heatmaps = None
        self.canvas_barcharts = None
        
        # Create text box for stats tab
        self.stats_textbox = ctk.CTkTextbox(self.tab_stats, font=ctk.CTkFont(family="Consolas", size=14))
        self.stats_textbox.pack(fill="both", expand=True, padx=20, pady=20)
        self.stats_textbox.configure(state="disabled")

    def clear_logs(self):
        self.log_textbox.configure(state="normal")
        self.log_textbox.delete("1.0", "end")
        self.log_textbox.configure(state="disabled")

    def update_symbol_options(self, choice):
        """Update ComboBox values based on the selected market category."""
        new_symbols = MARKET_CATEGORIES[choice]["symbols"]
        self.symbol_combo.configure(values=new_symbols)
        self.symbol_var.set(new_symbols[0])

    def start_analysis_thread(self):
        symbol = self.symbol_var.get().strip().upper()
        if not symbol:
            print("錯誤: 交易代碼不能為空。")
            return

        category_name = self.category_var.get()
        market_type = MARKET_CATEGORIES[category_name]["type"]
        
        # Disable button during processing
        self.analyze_button.configure(state="disabled", text="分析中...")
        self.clear_logs()
        
        print("=" * 40)
        print(f" 開始分析: {symbol} ({category_name})")
        print("=" * 40 + "\n")

        # Run backend logic in a separate thread 
        threading.Thread(target=self.run_analysis, args=(market_type, symbol), daemon=True).start()

    def run_analysis(self, market_type, symbol):
        try:
            # 1. Fetch
            if market_type == 'crypto':
                df_raw = fetch_crypto_data(symbol, days=365)
            else:
                df_raw = fetch_forex_data(symbol, days=729)
                
            if df_raw.empty:
                print(f"\n❌ 獲取資料失敗，或找不到 {symbol} 的數據。")
                self.reset_button()
                return
                
            # 2. Process
            print("\n正在轉換至亞洲/台北 (Asia/Taipei) 時區並處理數據...")
            df_processed = process_data(df_raw, timezone='Asia/Taipei')
            
            # 3. Aggregate
            print("正在聚合數據...")
            vol_heat, volat_heat = aggregate_for_heatmap(df_processed)
            weekly_bar, monthly_bar = aggregate_for_bar_charts(df_processed)
            stats_text = calculate_summary_stats(df_processed)
            
            # 4. Generate Figures
            print("正在生成視覺化圖表...")
            fig_heatmaps = plot_heatmaps(vol_heat, volat_heat, symbol)
            fig_barcharts = plot_bar_charts(weekly_bar, monthly_bar, symbol)
            
            # 5. Render inside GUI
            print("\n分析完成！正在將圖表渲染至介面...")
            self.after(0, self.render_plots, fig_heatmaps, fig_barcharts, stats_text)

        except Exception as e:
            print(f"\n分析過程中發生未預期的錯誤: {e}")
            import traceback
            traceback.print_exc(file=sys.stdout)
        finally:
            self.reset_button()

    def render_plots(self, fig_heatmaps, fig_barcharts, stats_text):
        """Must be called in the main thread using after()"""
        
        # Clean up old canvases if they exist
        if self.canvas_heatmaps:
            self.canvas_heatmaps.get_tk_widget().destroy()
        if self.canvas_barcharts:
            self.canvas_barcharts.get_tk_widget().destroy()
            
        # Ensure older matplotlib figures are closed to save memory
        plt.close('all')
            
        if fig_heatmaps:
            self.canvas_heatmaps = FigureCanvasTkAgg(fig_heatmaps, master=self.tab_heatmaps)
            widget = self.canvas_heatmaps.get_tk_widget()
            widget.pack(fill="both", expand=True)
            
        if fig_barcharts:
            self.canvas_barcharts = FigureCanvasTkAgg(fig_barcharts, master=self.tab_barcharts)
            widget = self.canvas_barcharts.get_tk_widget()
            widget.pack(fill="both", expand=True)
            
        # Update text output in stats tab
        self.stats_textbox.configure(state="normal")
        self.stats_textbox.delete("1.0", "end")
        self.stats_textbox.insert("end", stats_text)
        self.stats_textbox.configure(state="disabled")

    def reset_button(self):
        """Must be called to re-enable the button after thread finishes"""
        self.after(0, lambda: self.analyze_button.configure(state="normal", text="開始分析"))

if __name__ == "__main__":
    app = MarketAnalyzerApp()
    app.mainloop()
