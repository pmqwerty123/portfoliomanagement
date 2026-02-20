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
        self.register_buffer('pe', pe.unsqueeze(0))
        
    def forward(self, x):
        return x + self.pe[:, :x.size(1)]

class PatchTST(nn.Module):
    def __init__(self, input_dim):
        super().__init__()
        self.proj = nn.Linear(input_dim, 128)
        self.pos = PositionalEncoding(128)
        encoder_layer = nn.TransformerEncoderLayer(128, 4, 256, 0.1, batch_first=True)
        self.encoder = nn.TransformerEncoder(encoder_layer, 3)
        self.head = nn.Linear(128, input_dim)
        
    def forward(self, x):
        x = self.proj(x)
        x = self.pos(x)
        x = self.encoder(x)
        return self.head(x[:, -1, :])

# ==========================================
# 2. GLOBAL CACHE & CONSTANTS
# ==========================================
CACHE = {"last_fetch_date": None, "predicted_mu": None, "historical_prices": None, "daily_returns": None, "latest_prices": None}
ASSET_TICKERS = ['SPY', 'QQQ', 'IWM', 'GLD', 'TLT', 'IEF', 'LQD', 'VEA', 'VWO', 'BTC-USD']
TRAINING_COLS = ['SPY', 'QQQ', 'IWM', 'GLD', 'TLT', 'IEF', 'LQD', 'VEA', 'VWO', 'BTC']
LOOKBACK = 64

def run_live_inference():
    today = datetime.today().strftime("%Y-%m-%d")
    if CACHE["last_fetch_date"] == today and CACHE["predicted_mu"] is not None:
        return CACHE["predicted_mu"], CACHE["historical_prices"], CACHE["daily_returns"], CACHE["latest_prices"]

    start_date = (datetime.today() - timedelta(days=400)).strftime("%Y-%m-%d")
    raw_data = yf.download(ASSET_TICKERS, start=start_date, end=today, progress=False)
    close_prices = raw_data['Close'].copy() if isinstance(raw_data.columns, pd.MultiIndex) else raw_data.copy()
    close_prices = close_prices[ASSET_TICKERS].ffill().dropna()
    latest_prices = close_prices.iloc[-1].to_dict()
    
    log_returns = np.log(close_prices / close_prices.shift(1)).dropna()
    daily_returns = close_prices.pct_change().dropna()
    
    recent_log_returns = log_returns.tail(LOOKBACK).copy()
    recent_log_returns.rename(columns={'BTC-USD': 'BTC'}, inplace=True)
    scaler = joblib.load("scaler.pkl")
    recent_scaled = scaler.transform(recent_log_returns[TRAINING_COLS])

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = PatchTST(input_dim=len(TRAINING_COLS)).to(device)
    model.load_state_dict(torch.load("best.pt", map_location=device))
    model.eval()

    X_input = torch.tensor(recent_scaled, dtype=torch.float32).unsqueeze(0).to(device)
    with torch.no_grad():
        mu_scaled = model(X_input).cpu().numpy()

    mu_hat = scaler.inverse_transform(mu_scaled)[0]
    predicted_mu = pd.Series(mu_hat, index=TRAINING_COLS).rename({'BTC': 'BTC-USD'})

    CACHE.update({"last_fetch_date": today, "predicted_mu": predicted_mu, "historical_prices": close_prices, "daily_returns": daily_returns, "latest_prices": latest_prices})
    return predicted_mu, close_prices, daily_returns, latest_prices

# ==========================================
# 4. PORTFOLIO CALCULATOR (DAILY GRANULARITY)
# ==========================================
def generate_dashboard_data(risk_level, initial_investment):
    mu_series, prices, daily_returns, latest_prices = run_live_inference()

    # --- DECISION MAKING ---
    mu_pos = mu_series.clip(lower=0)
    recent_var = daily_returns.tail(LOOKBACK).var()
    recent_std = daily_returns.tail(LOOKBACK).std()

    if risk_level == "careful":
        raw_weights = mu_pos / (recent_var ** 1.5 + 1e-6)
    elif risk_level == "attack":
        raw_weights = mu_pos / (recent_std + 1e-6)
    else:
        raw_weights = mu_pos / (recent_var + 1e-6)

    target_weights = raw_weights / raw_weights.sum() if raw_weights.sum() != 0 else pd.Series(1.0/len(mu_series), index=mu_series.index)

    # --- CONTINUOUS HEDGING ---
    safe_havens = ['TLT', 'IEF', 'GLD']
    hedge_weights = pd.Series(0.0, index=target_weights.index)
    hedge_weights[safe_havens] = 1.0 / len(safe_havens)

    rolling_vol = daily_returns['SPY'].rolling(window=21).std() * np.sqrt(252)
    stress_index = ((rolling_vol - rolling_vol.mean()) / rolling_vol.std()).fillna(0)
    
    threshold = 0.5 if risk_level == "careful" else 1.5 if risk_level == "attack" else 1.0
    hedge_ratio = (stress_index - threshold).clip(lower=0, upper=1.0)
    
    dynamic_weights = pd.DataFrame(index=daily_returns.index, columns=target_weights.index)
    for asset in target_weights.index:
        dynamic_weights[asset] = (1 - hedge_ratio) * target_weights[asset] + hedge_ratio * hedge_weights[asset]

    # Shift weights to avoid look-ahead bias
    port_daily_ret = (daily_returns * dynamic_weights.shift(1)).sum(axis=1).tail(252)
    spy_ret = daily_returns['SPY'].tail(252)
    
    port_value = (1 + port_daily_ret).cumprod() * initial_investment
    spy_value = (1 + spy_ret).cumprod() * initial_investment

    # --- DAILY CHART HISTORY (FIX) ---
    # Instead of resampling to 'ME', we iterate through every daily point
    history = []
    for date in port_value.index:
        history.append({
            "name": date.strftime("%Y-%m-%d"),
            "value": int(port_value[date]),
            "benchmark": int(spy_value[date])
        })

    # Keep Allocation History monthly for readability
    try:
        monthly_weights = dynamic_weights.tail(252).resample('ME').last().dropna()
    except:
        monthly_weights = dynamic_weights.tail(252).resample('M').last().dropna()

    alloc_hist = []
    for d in monthly_weights.index:
        entry = {"date": d.strftime("%b '%y")}
        entry.update({k: round(v*100, 1) for k, v in monthly_weights.loc[d].items() if v > 0.01})
        alloc_hist.append(entry)

    # --- RISK METRICS ---
    max_drawdown = float(((port_value / port_value.cummax()) - 1.0).min())
    covariance_matrix = np.cov(port_daily_ret, spy_ret)
    beta = float(covariance_matrix[0, 1] / covariance_matrix[1, 1])
    vol_annual = float(port_daily_ret.std() * np.sqrt(252))
    var_95 = float(port_daily_ret.std() * 1.645)
    sharpe = float((port_daily_ret.mean() * 252) / (vol_annual + 1e-6))

    current_weights = dynamic_weights.iloc[-1]
    holdings = []
    for ticker, weight in current_weights.items():
        if weight > 0.01:
            holdings.append({
                "ticker": ticker,
                "alloc": round(weight * 100, 1),
                "price": round(float(latest_prices.get(ticker, 0)), 2),
                "perf": round(float(mu_series.get(ticker, 0)) * 100, 1)
            })

    return {
        "summary": {
            "totalValue": int(port_value.iloc[-1]), 
            "volatility": round(vol_annual*100, 1), 
            "roi": round(((port_value.iloc[-1]/initial_investment)-1)*100, 1),
            "sharpe": round(sharpe, 2),
            "cash": 1000,
            "invested": int(port_value.iloc[-1] - 1000)
        },
        "history": history,
        "allocation": [{"name": k, "value": round(v*100, 1)} for k, v in current_weights.items() if v > 0.01],
        "allocationHistory": alloc_hist,
        "holdings": holdings,
        "returns": [
            {"name": "1M", "return": round((port_value.iloc[-1]/port_value.iloc[-21]-1)*100, 1), "benchmark": round((spy_value.iloc[-1]/spy_value.iloc[-21]-1)*100, 1)},
            {"name": "1Y", "return": round((port_value.iloc[-1]/port_value.iloc[0]-1)*100, 1), "benchmark": round((spy_value.iloc[-1]/spy_value.iloc[0]-1)*100, 1)}
        ],
        "riskMetrics": {
            "drawdown": round(max_drawdown * 100, 1), 
            "volatility": round(vol_annual * 100, 1),
            "sharpe": round(sharpe, 2),
            "beta": round(beta, 2),
            "var": round(var_95 * 100, 1)
        }
    }

@app.route("/api/dashboard")
def dashboard():
    try:
        risk = request.args.get('risk', 'neutral')
        inv = request.args.get('investment', 100000, type=int)
        return jsonify(generate_dashboard_data(risk, inv))
    except Exception as e:
        import traceback; traceback.print_exc()
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)