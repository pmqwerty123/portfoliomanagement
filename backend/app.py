from flask import Flask, jsonify, request
from datetime import datetime, timedelta
import os
import pandas as pd
import numpy as np
import yfinance as yf
import torch
import torch.nn as nn
import joblib

app = Flask(__name__)

# Enable CORS
try:
    from flask_cors import CORS
    CORS(app)
except ImportError:
    @app.after_request
    def after_request(response):
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
        response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
        return response

# ==========================================
# 1. PYTORCH MODEL ARCHITECTURE
# ==========================================
class PositionalEncoding(nn.Module):
    def __init__(self, d_model, max_len=500):
        super().__init__()
        pe = torch.zeros(max_len, d_model)
        position = torch.arange(0, max_len).unsqueeze(1)
        div_term = torch.exp(torch.arange(0, d_model, 2) * (-np.log(10000.0) / d_model))
        pe[:, 0::2] = torch.sin(position * div_term)
        pe[:, 1::2] = torch.cos(position * div_term)
        self.pe = pe.unsqueeze(0)
        
    def forward(self, x):
        return x + self.pe[:, :x.size(1)].to(x.device)

class PatchTST(nn.Module):
    def __init__(self, input_dim, d_model=128, nhead=4, num_layers=3, dropout=0.1):
        super().__init__()
        self.proj = nn.Linear(input_dim, d_model)
        self.pos = PositionalEncoding(d_model)
        encoder_layer = nn.TransformerEncoderLayer(
            d_model=d_model, nhead=nhead, dim_feedforward=256, dropout=dropout, batch_first=True
        )
        self.encoder = nn.TransformerEncoder(encoder_layer, num_layers=num_layers)
        self.head = nn.Linear(d_model, input_dim)
        
    def forward(self, x):
        x = self.proj(x)
        x = self.pos(x)
        x = self.encoder(x)
        x = x[:, -1, :]  # Take the last sequence output
        return self.head(x)

# ==========================================
# 2. GLOBAL CACHE & CONSTANTS
# ==========================================
CACHE = {
    "last_fetch_date": None,
    "predicted_mu": None,
    "historical_prices": None,
    "daily_returns": None,
    "latest_prices": None
}

# The tickers we fetch from Yahoo Finance
ASSET_TICKERS = ['SPY', 'QQQ', 'IWM', 'GLD', 'TLT', 'IEF', 'LQD', 'VEA', 'VWO', 'BTC-USD']

# The exact column order your AI model and scaler were trained on
TRAINING_COLS = ['SPY', 'QQQ', 'IWM', 'GLD', 'TLT', 'IEF', 'LQD', 'VEA', 'VWO', 'BTC']

LOOKBACK = 64

# ==========================================
# 3. LIVE DATA FETCH & AI INFERENCE ENGINE
# ==========================================
def run_live_inference():
    """Fetches data, aligns columns, and runs PyTorch inference. Uses cache if already run today."""
    today = datetime.today().strftime("%Y-%m-%d")
    
    if CACHE["last_fetch_date"] == today and CACHE["predicted_mu"] is not None:
        return CACHE["predicted_mu"], CACHE["historical_prices"], CACHE["daily_returns"], CACHE["latest_prices"]

    print("Fetching live market data and running AI Inference...")
    start_date = (datetime.today() - timedelta(days=400)).strftime("%Y-%m-%d")
    
    # 1. Fetch Real Data
    raw_data = yf.download(ASSET_TICKERS, start=start_date, end=today, progress=False)
    if isinstance(raw_data.columns, pd.MultiIndex):
        close_prices = raw_data['Close'].copy()
    else:
        close_prices = raw_data.copy()

    # Clean missing values
    close_prices = close_prices[ASSET_TICKERS].ffill().dropna()
    latest_prices = close_prices.iloc[-1].to_dict()
    
    # Calculate log returns for the AI
    log_returns = np.log(close_prices / close_prices.shift(1)).dropna()
    daily_returns = close_prices.pct_change().dropna()
    
    if len(log_returns) < LOOKBACK:
        raise ValueError(f"Not enough data fetched. Got {len(log_returns)} days.")

    recent_log_returns = log_returns.tail(LOOKBACK).copy()

    # --- RENAME FIX ---
    # 2. Rename BTC-USD to BTC and align columns exactly for the scaler
    recent_log_returns.rename(columns={'BTC-USD': 'BTC'}, inplace=True)
    recent_log_returns = recent_log_returns[TRAINING_COLS]

    # 3. Load Scaler
    if not os.path.exists("scaler.pkl"):
        raise FileNotFoundError("scaler.pkl is missing! Please place it in the same folder.")
    scaler = joblib.load("scaler.pkl")
    recent_scaled = scaler.transform(recent_log_returns)

    # 4. Load Model & Predict
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if not os.path.exists("best.pt"):
        raise FileNotFoundError("best.pt is missing! Please place it in the same folder.")
        
    model = PatchTST(input_dim=len(TRAINING_COLS)).to(device)
    model.load_state_dict(torch.load("best.pt", map_location=device))
    model.eval()

    X_input = torch.tensor(recent_scaled, dtype=torch.float32).unsqueeze(0).to(device)
    with torch.no_grad():
        mu_scaled = model(X_input).cpu().numpy()

    mu_hat = scaler.inverse_transform(mu_scaled)[0]
    predicted_mu = pd.Series(mu_hat, index=TRAINING_COLS)

    # 5. Rename BTC back to BTC-USD for the frontend dashboard
    predicted_mu.rename({'BTC': 'BTC-USD'}, inplace=True)

    # 6. Save to Cache
    CACHE["last_fetch_date"] = today
    CACHE["predicted_mu"] = predicted_mu
    CACHE["historical_prices"] = close_prices.tail(252) # Keep last 1 year for backtest
    CACHE["daily_returns"] = daily_returns.tail(252)
    CACHE["latest_prices"] = latest_prices

    return predicted_mu, CACHE["historical_prices"], CACHE["daily_returns"], latest_prices


# ==========================================
# 4. PORTFOLIO & BACKTEST CALCULATOR
# ==========================================
def generate_dashboard_data(risk_level, initial_investment):
    # 1. Get Live AI Data
    mu_series, prices, daily_returns, latest_prices = run_live_inference()

    # 2. Base Long-Only Weights (Clip negative predictions to 0)
    mu_pos = mu_series.clip(lower=0)
    if mu_pos.sum() == 0:
        weights = pd.Series(1.0 / len(mu_series), index=mu_series.index)
    else:
        weights = mu_pos / mu_pos.sum()

    # 3. Apply Risk Strategy
    if risk_level == "careful":
        safe_bonds = ['TLT', 'IEF', 'LQD']
        weights = weights * 0.40
        for bond in safe_bonds:
            if bond in weights.index:
                weights[bond] += (0.60 / len(safe_bonds))
    elif risk_level == "attack":
        top_3 = weights.nlargest(3)
        weights = pd.Series(0.0, index=mu_series.index)
        weights[top_3.index] = top_3 / top_3.sum()

    # 4. Calculate REAL Historical Portfolio Value
    port_daily_returns = daily_returns.dot(weights)
    port_value = (1 + port_daily_returns).cumprod() * initial_investment
    spy_value = (1 + daily_returns['SPY']).cumprod() * initial_investment

    # 5. Calculate REAL Risk Metrics
    volatility = port_daily_returns.std() * np.sqrt(252)
    sharpe = (port_daily_returns.mean() * 252) / (volatility + 1e-6)
    
    roll_max = port_value.cummax()
    drawdown = port_value / roll_max - 1.0
    max_drawdown = drawdown.min()

    # 6. Returns Calculation Helper
    def calc_return(days):
        if len(port_value) > days:
            return (port_value.iloc[-1] / port_value.iloc[-days] - 1) * 100
        return (port_value.iloc[-1] / port_value.iloc[0] - 1) * 100

    def calc_bench(days):
        if len(spy_value) > days:
            return (spy_value.iloc[-1] / spy_value.iloc[-days] - 1) * 100
        return (spy_value.iloc[-1] / spy_value.iloc[0] - 1) * 100

    current_year = port_value.index[-1].year
    ytd_data = port_value[port_value.index.year == current_year]
    ytd_bench = spy_value[spy_value.index.year == current_year]

    real_returns = [
        {"name": "1M", "return": round(calc_return(21), 1), "benchmark": round(calc_bench(21), 1)},
        {"name": "3M", "return": round(calc_return(63), 1), "benchmark": round(calc_bench(63), 1)},
        {"name": "6M", "return": round(calc_return(126), 1), "benchmark": round(calc_bench(126), 1)},
        {"name": "1Y", "return": round(calc_return(252), 1), "benchmark": round(calc_bench(252), 1)},
        {"name": "YTD", "return": round((port_value.iloc[-1] / ytd_data.iloc[0] - 1)*100, 1) if not ytd_data.empty else 0, 
         "benchmark": round((spy_value.iloc[-1] / ytd_bench.iloc[0] - 1)*100, 1) if not ytd_bench.empty else 0},
    ]

    # 7. Generate Monthly History Chart Data
    try:
        monthly_port = port_value.resample('ME').last()
        monthly_spy = spy_value.resample('ME').last()
    except Exception:
        monthly_port = port_value.resample('M').last()
        monthly_spy = spy_value.resample('M').last()

    history = []
    for date in monthly_port.index:
        history.append({
            "name": date.strftime("%b '%y"),
            "value": int(monthly_port[date]),
            "benchmark": int(monthly_spy[date])
        })

    # 8. Assemble Next.js JSON Payload
    allocations_dict = (weights * 100).round(1).to_dict()
    current_val = port_value.iloc[-1]
    
    allocation_list = [
        {"name": k, "value": v, "amount": int(round(current_val * (v / 100)))}
        for k, v in allocations_dict.items() if v > 0
    ]
    allocation_list.sort(key=lambda x: x["value"], reverse=True)

    asset_names = {
        "SPY": "S&P 500 ETF", "QQQ": "Invesco QQQ", "IWM": "Russell 2000",
        "VEA": "Vanguard Dev Mkts", "VWO": "Emerging Mkts", "TLT": "20+ Yr Treasury",
        "IEF": "7-10 Yr Treasury", "LQD": "Inv Grade Corp Bond", "GLD": "SPDR Gold Shares",
        "BTC-USD": "Bitcoin",
    }

    holdings = []
    for asset in allocation_list:
        ticker = asset["name"]
        alloc_amount = asset["amount"]
        real_price = latest_prices.get(ticker, 1.0)
        actual_shares = int(alloc_amount / real_price)

        holdings.append({
            "ticker": ticker,
            "name": asset_names.get(ticker, "Asset"),
            "alloc": asset["value"],
            "perf": round(mu_series.get(ticker, 0.0) * 50 * 100, 1), # Annualized AI prediction
            "price": round(real_price, 2),
            "shares": actual_shares,
        })

    summary = {
        "totalValue": int(round(current_val)),
        "roi": round((current_val - initial_investment) / initial_investment * 100, 1),
        "volatility": round(volatility * 100, 1),
        "sharpe": round(sharpe, 2),
        "cash": 1000,
        "invested": int(round(current_val - 1000)),
    }

    risk_metrics = {
        "volatility": round(volatility * 100, 1),
        "drawdown": round(max_drawdown * 100, 1),
        "sharpe": round(sharpe, 2),
        "var": round(volatility * 100 * 1.645, 1), 
        "beta": 1.0 
    }

    return {
        "summary": summary,
        "history": history,
        "allocation": allocation_list,
        "returns": real_returns,
        "holdings": holdings,
        "riskMetrics": risk_metrics,
    }

# ==========================================
# 5. FLASK API ROUTES
# ==========================================
@app.route("/")
def index():
    return jsonify({"service": "portfolio-backend", "status": "ok"})

@app.route("/api/dashboard")
def dashboard():
    initial_investment = request.args.get('investment', default=100000, type=int)
    risk_level = request.args.get('risk', default='neutral', type=str)
    
    valid_risks = ["careful", "neutral", "attack"]
    if risk_level not in valid_risks:
        risk_level = "neutral"

    try:
        data = generate_dashboard_data(risk_level, initial_investment)
        return jsonify(data)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)