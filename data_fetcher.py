import ccxt
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
import time

def fetch_crypto_data(symbol: str, days: int = 365) -> pd.DataFrame:
    """
    Fetch 1h OHLCV data for a crypto symbol using ccxt.binance.
    Handles pagination.
    """
    print(f"正在從 Binance 獲取 {symbol} 過去 {days} 天的資料...")
    exchange = ccxt.binance({
        'enableRateLimit': True,
    })
    
    timeframe = '1h'
    end_time = exchange.milliseconds()
    start_time = end_time - (days * 24 * 60 * 60 * 1000)
    
    all_ohlcv = []
    current_start = start_time
    
    while current_start < end_time:
        try:
            # Fetch up to 1000 candles at a time (Binance limit is usually 1000)
            ohlcv = exchange.fetch_ohlcv(symbol, timeframe, since=current_start, limit=1000)
            if not ohlcv:
                break
            
            all_ohlcv.extend(ohlcv)
            # Update current_start to the timestamp of the last fetched candle + 1 ms
            current_start = ohlcv[-1][0] + 1
            
            # Simple progress indicator
            print(".", end="", flush=True)
            time.sleep(exchange.rateLimit / 1000) # Respect rate limit
            
        except ccxt.NetworkError as e:
            print(f"\n網路錯誤: {e}。5 秒後重試...")
            time.sleep(5)
        except ccxt.ExchangeError as e:
            print(f"\n交易所錯誤: {e}")
            break
        except Exception as e:
            print(f"\n發生未知的錯誤: {e}")
            break
            
    print("\n資料獲取完成。")
    
    if not all_ohlcv:
        return pd.DataFrame()
        
    df = pd.DataFrame(all_ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['datetime'] = pd.to_datetime(df['timestamp'], unit='ms', utc=True)
    df.set_index('datetime', inplace=True)
    df.drop(columns=['timestamp'], inplace=True)
    
    return df

def fetch_forex_data(symbol: str, days: int = 729) -> pd.DataFrame:
    """
    Fetch 1h OHLCV data for a forex/stock symbol using yfinance.
    Note: yfinance limit for 1h data is 730 days.
    """
    # Max days for 1h interval in yfinance is 730
    days = min(days, 729)
    print(f"正在透過 yfinance 獲取 {symbol} 過去 {days} 天的資料...")
    
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    
    ticker = yf.Ticker(symbol)
    try:
        # yfinance history handles its own pagination/fetching up to intervals limits
        df = ticker.history(interval="1h", start=start_date, end=end_date)
        
        if df.empty:
            print(f"找不到 {symbol} 的資料。")
            return pd.DataFrame()
            
        # yfinance returns index as DatetimeIndex, usually with timezone based on the exchange.
        # Let's convert index to UTC to be consistent with Crypto.
        if df.index.tz is None:
            df.index = df.index.tz_localize('UTC')
        else:
            df.index = df.index.tz_convert('UTC')
            
        # Standardize column names to lowercase
        df.columns = [col.lower() for col in df.columns]
        
        # We only need open, high, low, close, volume (if available)
        cols_to_keep = ['open', 'high', 'low', 'close']
        if 'volume' in df.columns:
            cols_to_keep.append('volume')
            
        df = df[cols_to_keep]
        
        print("資料獲取完成。")
        return df
        
    except Exception as e:
        print(f"透過 yfinance 獲取資料時發生錯誤: {e}")
        return pd.DataFrame()
