import customtkinter as ctk
import threading
import sys
import io
import matplotlib
matplotlib.use('Agg') # Prevent RuntimeError: main thread is not in main loop when drawing in background
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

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
        ctk.set_appearance_mode("dark")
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

        # 1. Title & Theme Switch
        title_frame = ctk.CTkFrame(self.left_frame, fg_color="transparent")
        title_frame.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="ew")
        title_frame.grid_columnconfigure(0, weight=1)
        
        title_label = ctk.CTkLabel(title_frame, text="設定控制台", font=ctk.CTkFont(size=20, weight="bold"))
        title_label.grid(row=0, column=0, sticky="w")
        
        self.appearance_switch = ctk.CTkSwitch(title_frame, text="深色模式", command=self.change_appearance_mode_event, width=80)
        self.appearance_switch.grid(row=0, column=1, sticky="e")
        self.appearance_switch.select()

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

        # 4. Analyze Button & Progress
        self.analyze_button = ctk.CTkButton(self.left_frame, text="開始分析", command=self.start_analysis_thread, font=ctk.CTkFont(size=14, weight="bold"))
        self.analyze_button.grid(row=6, column=0, padx=20, pady=(0, 10), sticky="ew")
        
        self.progressbar = ctk.CTkProgressBar(self.left_frame)
        self.progressbar.grid(row=7, column=0, padx=20, pady=(0, 20), sticky="ew")
        self.progressbar.set(0)

        # 5. Log Output Box (Collapsible)
        log_header_frame = ctk.CTkFrame(self.left_frame, fg_color="transparent")
        log_header_frame.grid(row=8, column=0, padx=20, pady=(0, 5), sticky="ew")
        log_header_frame.grid_columnconfigure(0, weight=1)
        
        log_label = ctk.CTkLabel(log_header_frame, text="執行日誌", font=ctk.CTkFont(size=14))
        log_label.grid(row=0, column=0, sticky="w")
        
        self.toggle_log_btn = ctk.CTkButton(log_header_frame, text="隱藏日誌", width=80, height=24, fg_color="transparent", border_width=1, text_color=("gray10", "gray90"), command=self.toggle_logs)
        self.toggle_log_btn.grid(row=0, column=1, sticky="e")
        
        self.log_textbox = ctk.CTkTextbox(self.left_frame, width=300, height=300, state="disabled", font=ctk.CTkFont(family="Consolas", size=12))
        self.log_textbox.grid(row=9, column=0, padx=20, pady=(0, 20), sticky="nsew")
        self.logs_visible = True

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
        # Dashboard for stats tab
        self.stats_scrollable_frame = ctk.CTkScrollableFrame(self.tab_stats, fg_color="transparent")
        self.stats_scrollable_frame.pack(fill="both", expand=True, padx=10, pady=10)
        self.stats_scrollable_frame.grid_columnconfigure((0, 1), weight=1)
        
        # We will populate this dynamically in render_plots
        self.stat_cards = []

    def change_appearance_mode_event(self):
        if self.appearance_switch.get() == 1:
            ctk.set_appearance_mode("dark")
        else:
            ctk.set_appearance_mode("light")

    def toggle_logs(self):
        if self.logs_visible:
            self.log_textbox.grid_remove()
            self.toggle_log_btn.configure(text="顯示日誌")
            self.logs_visible = False
        else:
            self.log_textbox.grid()
            self.toggle_log_btn.configure(text="隱藏日誌")
            self.logs_visible = True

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
        
        self.analyze_button.configure(state="disabled", text="分析中...")
        self.progressbar.set(0)
        self.progressbar.start()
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
                print(f"\n[錯誤] 獲取資料失敗，或找不到 {symbol} 的數據。")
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

    def create_metric_card(self, parent, row, col, title, value, subtitle=""):
        card = ctk.CTkFrame(parent, corner_radius=8)
        card.grid(row=row, column=col, padx=10, pady=10, sticky="nsew")
        
        title_lbl = ctk.CTkLabel(card, text=title, font=ctk.CTkFont(size=14, weight="bold"), text_color=("gray50", "gray40"))
        title_lbl.pack(padx=15, pady=(15, 5), anchor="w")
        
        val_lbl = ctk.CTkLabel(card, text=value, font=ctk.CTkFont(size=24, weight="bold"))
        val_lbl.pack(padx=15, pady=0, anchor="w")
        
        if subtitle:
            sub_lbl = ctk.CTkLabel(card, text=subtitle, font=ctk.CTkFont(size=12), text_color=("gray50", "gray40"))
            sub_lbl.pack(padx=15, pady=(5, 15), anchor="w")
        else:
            # Just add padding at the bottom
            padding = ctk.CTkLabel(card, text="", font=ctk.CTkFont(size=1))
            padding.pack(padx=15, pady=(0, 15), anchor="w")
            
        return card

    def render_plots(self, fig_heatmaps, fig_barcharts, stats_data):
        """Must be called in the main thread using after()"""
        
        self.progressbar.stop()
        self.progressbar.set(1)
        
        # Clean up old canvases if they exist
        for child in self.tab_heatmaps.winfo_children():
            child.destroy()
        for child in self.tab_barcharts.winfo_children():
            child.destroy()
        if self.canvas_heatmaps:
            self.canvas_heatmaps = None
        if self.canvas_barcharts:
            self.canvas_barcharts = None
            
        # Ensure older matplotlib figures are closed to save memory
        plt.close('all')
            
        if fig_heatmaps:
            self.canvas_heatmaps = FigureCanvasTkAgg(fig_heatmaps, master=self.tab_heatmaps)
            widget = self.canvas_heatmaps.get_tk_widget()
            widget.pack(fill="both", expand=True)
            toolbar = NavigationToolbar2Tk(self.canvas_heatmaps, self.tab_heatmaps)
            toolbar.update()
            
        if fig_barcharts:
            self.canvas_barcharts = FigureCanvasTkAgg(fig_barcharts, master=self.tab_barcharts)
            widget = self.canvas_barcharts.get_tk_widget()
            widget.pack(fill="both", expand=True)
            toolbar = NavigationToolbar2Tk(self.canvas_barcharts, self.tab_barcharts)
            toolbar.update()
            
        # Update Dashboard Metric Cards
        for card in self.stat_cards:
            card.destroy()
        self.stat_cards = []
        
        if not stats_data or not isinstance(stats_data, dict):
            lbl = ctk.CTkLabel(self.stats_scrollable_frame, text="無效的統計數據或無數據")
            lbl.grid(row=0, column=0, padx=20, pady=20)
            self.stat_cards.append(lbl)
            return
            
        # Row 0: Overall metrics
        card1 = self.create_metric_card(self.stats_scrollable_frame, 0, 0, "最大波動率時段", stats_data.get('max_volatility_val', 'N/A'), f"時段: {stats_data.get('max_volatility_time', 'N/A')}")
        self.stat_cards.append(card1)

        card2 = self.create_metric_card(self.stats_scrollable_frame, 0, 1, "最大交易量時段", stats_data.get('max_volume_val', 'N/A'), f"時段: {stats_data.get('max_volume_time', 'N/A')}")
        self.stat_cards.append(card2)
        
        card3 = self.create_metric_card(self.stats_scrollable_frame, 1, 0, "總平均波動率", stats_data.get('avg_volatility', 'N/A'), f"資料筆數: {stats_data.get('total_hours', 'N/A')} 小時")
        self.stat_cards.append(card3)

        card4 = self.create_metric_card(self.stats_scrollable_frame, 1, 1, "每小時平均交易量", stats_data.get('avg_volume', 'N/A'), "")
        self.stat_cards.append(card4)
        
        # Row 2: Daily Top Volatility (List)
        d_volat = stats_data.get('daily_top_volatility', [])
        d_volat_text = "\n".join(d_volat) if d_volat else "無數據"
        card5 = self.create_metric_card(self.stats_scrollable_frame, 2, 0, "每日最大波動時段", d_volat_text, "")
        self.stat_cards.append(card5)
        
        # Row 2: Daily Top Volume (List)
        d_vol = stats_data.get('daily_top_volume', [])
        d_vol_text = "\n".join(d_vol) if d_vol else "無數據"
        card6 = self.create_metric_card(self.stats_scrollable_frame, 2, 1, "每日最大交易量時段", d_vol_text, "")
        self.stat_cards.append(card6)

    def reset_button(self):
        """Must be called to re-enable the button after thread finishes"""
        self.after(0, lambda: [
            self.analyze_button.configure(state="normal", text="開始分析"),
            self.progressbar.stop(),
            self.progressbar.set(0)
        ])

if __name__ == "__main__":
    app = MarketAnalyzerApp()
    app.mainloop()
