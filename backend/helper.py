import yfinance as yf

def get_live_prices(symbols):
    """Fetches the latest prices for a list of ticker symbols using Yahoo Finance."""
    prices = {}
    for sym in symbols:
        try:
            ticker = yf.Ticker(sym)
            # fast_info is much faster than fetching the full .info dictionary
            prices[sym] = round(ticker.fast_info['last_price'], 2)
        except Exception as e:
            print(f"Failed to fetch price for {sym}: {e}")
            prices[sym] = 1.0  # Fallback price to prevent division by zero
    return prices