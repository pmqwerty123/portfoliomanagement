import yfinance as yf
import pandas as pd
import numpy as np
import time
import os
from scipy.stats.mstats import winsorize
from tqdm import tqdm
from datetime import datetime, timedelta

# Dynamic dates for live inference (fetches the last year up to today)
END_DATE = datetime.today().strftime("%Y-%m-%d")
START_DATE = (datetime.today() - timedelta(days=365)).strftime("%Y-%m-%d")

ASSET_TICKERS = [
    'SPY', 'QQQ', 'IWM', 'VEA', 'VWO', 'TLT', 'IEF', 'LQD', 'GLD', 
    'BTC-USD'
]

GLOBAL_TICKERS = {'VIX': '^VIX', 'DXY': 'DX-Y.NYB', 'Interest_Rate': '^TNX'}

def calculate_rsi(df, window=14):
    delta = df['Close'].diff()
    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)
    
    avg_gain = gain.ewm(alpha=1/window, min_periods=window, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1/window, min_periods=window, adjust=False).mean()
    
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))

def get_technical_indicators(df):
    df['RSI_14'] = calculate_rsi(df)
    # MACD
    ema_12 = df['Close'].ewm(span=12, adjust=False).mean()
    ema_26 = df['Close'].ewm(span=26, adjust=False).mean()
    df['MACD'] = ema_12 - ema_26
    df['MACD_Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
    return df

def clean_yfinance_formatting(df):
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df.columns.name = None
    return df

def main():
    # Ensure output directory exists
    os.makedirs("ticker_data", exist_ok=True)
    
    print(f"Fetching global data from {START_DATE} to {END_DATE}...")
    global_raw = yf.download(list(GLOBAL_TICKERS.values()), start=START_DATE, end=END_DATE, progress=False)

    if isinstance(global_raw.columns, pd.MultiIndex):
        global_data = global_raw['Close'].copy()
    else:
        global_data = global_raw['Close'].copy() if 'Close' in global_raw else global_raw

    inv_map = {v: k for k, v in GLOBAL_TICKERS.items()}
    global_data.rename(columns=inv_map, inplace=True)
    global_data.columns.name = None

    for ticker in tqdm(ASSET_TICKERS, desc="Processing Tickers"):
        try:
            df = yf.download(ticker, start=START_DATE, end=END_DATE, progress=False)
            
            if df.empty:
                print(f"Warning: No data for {ticker}")
                continue

            df = clean_yfinance_formatting(df)
            df.index.name = 'Date'

            df['log_return'] = np.log(df['Close'] / df['Close'].shift(1))
            df['volatility'] = df['log_return'].rolling(window=21).std() * np.sqrt(252)
            df['range_pct'] = (df['High'] - df['Low']) / df['Open']
            df['body_pct'] = (df['Close'] - df['Open']) / df['Open']
            df['gap_pct'] = (df['Open'] - df['Close'].shift(1)) / df['Close'].shift(1)
            df['close_loc'] = (df['Close'] - df['Low']) / (df['High'] - df['Low'] + 1e-9)
            df['intraday'] = (df['High'] - df['Low']) / df['Open']

            df = get_technical_indicators(df)
            df = df.join(global_data, how='left')
            df.ffill(inplace=True)
            df.dropna(inplace=True)

            cols_to_winsorize = [
                'intraday', 'log_return', 'volatility', 
                'RSI_14', 'MACD', 'MACD_Signal'
            ]
            cols_to_winsorize.extend(list(GLOBAL_TICKERS.keys()))

            for col in cols_to_winsorize:
                if col in df.columns:
                    df[col] = winsorize(df[col], limits=(0.01, 0.01)).data

            df = df.round(6)

            output_file = f"ticker_data/{ticker}.csv"
            df.to_csv(output_file)
            
        except Exception as e:
            print(f"Error processing {ticker}: {e}")

        time.sleep(0.2)

    print("\nData processing complete. Saved to 'ticker_data/' directory.")

if __name__ == "__main__":
    main()