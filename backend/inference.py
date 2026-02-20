import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import joblib
import os

# ==========================================
# 1. MODEL ARCHITECTURE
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
            d_model=d_model,
            nhead=nhead,
            dim_feedforward=256,
            dropout=dropout,
            batch_first=True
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
# 2. INFERENCE LOGIC
# ==========================================
def load_data(lookback=64):
    """
    Loads the processed log_returns from the ticker_data directory.
    Enforces the EXACT column order the scaler was originally trained on.
    """
    # Dictionary enforcing the exact training column order
    files = {
        "SPY": "SPY.csv", "QQQ": "QQQ.csv", "IWM": "IWM.csv",
        "GLD": "GLD.csv", "TLT": "TLT.csv", "IEF": "IEF.csv",
        "LQD": "LQD.csv", "VEA": "VEA.csv", "VWO": "VWO.csv",
        "BTC": "BTC-USD.csv"
    }
    
    dfs = []
    for model_name, filename in files.items():
        path = f"ticker_data/{filename}"
        if not os.path.exists(path):
            raise FileNotFoundError(f"Missing {path}. Did you run fetch_data.py?")
            
        df = pd.read_csv(path, index_col='Date', parse_dates=True)
        # Extract only the log_return column (which the model predicts)
        dfs.append(df[['log_return']].rename(columns={'log_return': model_name}))
            
    # Combine and drop missing dates
    data = pd.concat(dfs, axis=1, join='inner').dropna()
    
    # Return the last `LOOKBACK` days for inference
    return data.tail(lookback)


def run_inference(model_path="best.pt", scaler_path="scaler.pkl", lookback=64):
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Using device: {device}")

    # 1. Load recent market data
    print("Loading engineered market data...")
    recent_log_returns = load_data(lookback=lookback)
    asset_names = recent_log_returns.columns.tolist()
    num_assets = len(asset_names)
    
    if len(recent_log_returns) < lookback:
        raise ValueError(f"Not enough data. Need {lookback} days, but got {len(recent_log_returns)}.")

    # 2. Load the saved StandardScaler
    if not os.path.exists(scaler_path):
        raise FileNotFoundError(f"Scaler file '{scaler_path}' not found.")
    scaler = joblib.load(scaler_path)
    
    # 3. Scale the input data
    recent_scaled = scaler.transform(recent_log_returns)
    
    # 4. Prepare tensor (Shape: [Batch=1, Lookback=64, Features=10])
    X_input = torch.tensor(recent_scaled, dtype=torch.float32).unsqueeze(0).to(device)

    # 5. Initialize and load model
    print("Loading model weights...")
    model = PatchTST(input_dim=num_assets).to(device)
    model.load_state_dict(torch.load(model_path, map_location=device))
    model.eval()

    # 6. Run Forward Pass
    print("Running AI inference...")
    with torch.no_grad():
        mu_scaled = model(X_input).cpu().numpy()

    # 7. Inverse transform to get actual predicted log returns
    mu_hat = scaler.inverse_transform(mu_scaled)[0]
    
    # 8. Format as a clean Pandas Series
    predictions = pd.Series(mu_hat, index=asset_names, name="Predicted_Mu")
    return predictions

# ==========================================
# 3. EXECUTION
# ==========================================
if __name__ == "__main__":
    try:
        predicted_returns = run_inference(model_path="best.pt", scaler_path="scaler.pkl", lookback=64)
        
        print("\n=== Next Period Predicted Returns (Mu) ===")
        print(predicted_returns.round(6).sort_values(ascending=False))
        
        # Save to CSV for the Flask backend to pick up
        os.makedirs("saved_models", exist_ok=True)
        predicted_returns.to_csv("saved_models/patchtst_live_mu.csv")
        print("\n✅ Predictions saved to saved_models/patchtst_live_mu.csv")
        
    except Exception as e:
        print(f"\n❌ Error during inference: {e}")