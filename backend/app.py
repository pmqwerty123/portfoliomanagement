from flask import Flask, jsonify, request
from datetime import datetime, timedelta
import random

# IMPORT THE HELPER FUNCTION HERE
from helper import get_live_prices 

app = Flask(__name__)

# Enable CORS if available, otherwise add headers manually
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

@app.route("/")
def index():
    return jsonify({"service": "portfolio-backend", "status": "ok"})

@app.route("/health")
def health():
    return ("", 200)

@app.route("/api/portfolio")
def portfolio():
    # Base holdings without prices
    holdings_data = [
        {"symbol": "AAPL", "shares": 10},
        {"symbol": "TSLA", "shares": 5},
    ]
    
    # Fetch real prices using the helper
    symbols = [h["symbol"] for h in holdings_data]
    live_prices = get_live_prices(symbols)
    
    # Attach real prices to our holdings
    for h in holdings_data:
        h["price"] = live_prices.get(h["symbol"], 0.0)

    sample = {
        "holdings": holdings_data,
        "cash": 1000.0,
    }
    return jsonify(sample)

@app.route("/api/dashboard")
def dashboard():
    """Return full dashboard data using live market prices for share calculations"""
    initial_investment = request.args.get('investment', default=100000, type=int)
    risk_level = request.args.get('risk', default='neutral', type=str)
    
    valid_risks = ["careful", "neutral", "attack"]
    if risk_level not in valid_risks:
        risk_level = "neutral"

    profile_data = {
        "careful": {
            "allocations": {"TLT": 20, "IEF": 20, "LQD": 15, "SPY": 15, "VEA": 10, "GLD": 10, "QQQ": 5, "IWM": 3, "VWO": 2, "BTC-USD": 0},
            "volatility": 0.05,
            "return_rate": 1.06,
        },
        "neutral": {
            "allocations": {"SPY": 25, "QQQ": 15, "VEA": 10, "TLT": 10, "IEF": 10, "LQD": 10, "IWM": 5, "VWO": 5, "GLD": 5, "BTC-USD": 5},
            "volatility": 0.12,
            "return_rate": 1.12,
        },
        "attack": {
            "allocations": {"BTC-USD": 25, "QQQ": 25, "IWM": 15, "SPY": 10, "VWO": 10, "VEA": 5, "GLD": 5, "TLT": 2, "IEF": 2, "LQD": 1},
            "volatility": 0.25,
            "return_rate": 1.22,
        },
    }
    
    profile = profile_data[risk_level]
    total_value = initial_investment * profile["return_rate"]
    
    # Generate historical data
    history = []
    current_value = initial_investment
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    
    for index, month in enumerate(months):
        change = 1 + ((random.random() * profile["volatility"]) - (profile["volatility"] / 2.5))
        trend = 1 + ((profile["return_rate"] - 1) / 12)
        current_value = current_value * change * trend
        history.append({
            "name": month,
            "value": int(round(current_value)),
            "benchmark": int(round(initial_investment * (1 + (0.10 / 12 * (index + 1))))),
        })
    
    # Generate allocation data
    allocation = [
        {"name": k, "value": v, "amount": int(round(total_value * (v / 100)))}
        for k, v in profile["allocations"].items() if v > 0
    ]
    allocation.sort(key=lambda x: x["value"], reverse=True)
    
    # ----------------------------------------------------------------
    # FETCH REAL PRICES FOR THE DASHBOARD HOLDINGS VIA HELPER
    # ----------------------------------------------------------------
    asset_names = {
        "SPY": "S&P 500 ETF", "QQQ": "Invesco QQQ", "IWM": "Russell 2000",
        "VEA": "Vanguard Dev Mkts", "VWO": "Emerging Mkts", "TLT": "20+ Yr Treasury",
        "IEF": "7-10 Yr Treasury", "LQD": "Inv Grade Corp Bond", "GLD": "SPDR Gold Shares",
        "BTC-USD": "Bitcoin",
    }
    
    symbols_to_fetch = [asset["name"] for asset in allocation]
    live_prices = get_live_prices(symbols_to_fetch)

    holdings = []
    for asset in allocation:
        ticker = asset["name"]
        alloc_amount = asset["amount"]
        
        real_price = live_prices.get(ticker, 1.0)
        actual_shares = int(alloc_amount / real_price)

        holdings.append({
            "ticker": ticker,
            "name": asset_names.get(ticker, "Asset"),
            "alloc": asset["value"],
            "perf": round(random.random() * 30 - 5, 1), 
            "price": real_price,
            "shares": actual_shares,
        })
    # ----------------------------------------------------------------
    
    # Generate returns data
    returns = [
        {"name": "1M", "return": round((profile["return_rate"] - 1) * 10, 1), "benchmark": 2.5},
        {"name": "3M", "return": round((profile["return_rate"] - 1) * 25, 1), "benchmark": 6.2},
        {"name": "6M", "return": round((profile["return_rate"] - 1) * 50, 1), "benchmark": 9.8},
        {"name": "1Y", "return": round((profile["return_rate"] - 1) * 100, 1), "benchmark": 15.2},
        {"name": "YTD", "return": round((profile["return_rate"] - 1) * 90, 1), "benchmark": 14.1},
    ]
    
    # Risk metrics
    risk_metrics = {
        "var": round(profile["volatility"] * 15, 1),
        "drawdown": round(profile["volatility"] * -40, 1),
        "beta": round(profile["volatility"] * 4, 2),
        "correlation": round(0.9 - profile["volatility"], 2),
    }
    
    # Summary
    summary = {
        "totalValue": int(round(current_value)),
        "roi": round((current_value - initial_investment) / initial_investment * 100, 1),
        "volatility": round(profile["volatility"] * 100, 1),
        "sharpe": round(profile["return_rate"] / (profile["volatility"] * 10), 2),
        "cash": 1000,
        "invested": int(round(current_value - 1000)),
    }
    
    return jsonify({
        "summary": summary,
        "history": history,
        "allocation": allocation,
        "returns": returns,
        "holdings": holdings,
        "riskMetrics": risk_metrics,
    })

@app.route("/api/strategy", methods=["POST"])
def save_strategy():
    try:
        data = request.get_json()
        investment = data.get("investment", 100000)
        risk = data.get("risk", "neutral")
        
        valid_risks = ["careful", "neutral", "attack"]
        if risk not in valid_risks:
            return jsonify({"error": f"Invalid risk level. Must be one of {valid_risks}"}), 400
        
        return jsonify({
            "status": "ok",
            "message": "Strategy saved successfully",
            "strategy": {
                "investment": investment,
                "risk": risk
            },
            "appliedAt": datetime.now().isoformat()
        }), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)