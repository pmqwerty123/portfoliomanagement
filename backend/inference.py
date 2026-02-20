import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import joblib
import os

# ==========================================
# 1. MODEL ARCHITECTURE EXTRACTION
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
        x = self.head(x)
        return x


# ==========================================
# 2. INFERENCE LOGIC
# ==========================================
def load_data(lookback=64):
    """
    Loads the most recent data for the 10 assets to form the inference window.
    """
    files = {
        "SPY": "SPY.csv", "QQQ": "QQQ.csv", "IWM": "IWM.csv",
        "GLD": "GLD.csv", "TLT": "TLT.csv", "IEF": "IEF.csv",
        "LQD": "LQD.csv", "VEA": "VEA.csv", "VWO": "VWO.csv",
        "BTC": "BTC-USD.csv"
    }
    
    dfs = []
    for name, path in files.items():
        if os.path.exists(path):
            df = pd.read_csv(path)
            df.columns = [c.strip().lower().replace(' ', '_') for c in df.columns]
            date_col = [c for c in df.columns if 'date' in c][0]
            price_col = 'adj_close' if 'adj_close' in df.columns else 'close'
            df[date_col] = pd.to_datetime(df[date_col])
            df = df.set_index(date_col).sort_index()
            dfs.append(df[[price_col]].rename(columns={price_col: name}))
            
    if not dfs:
        raise FileNotFoundError("Market data CSVs not found.")

    # Combine and calculate log returns
    data = pd.concat(dfs, axis=1, join='inner').dropna()
    log_ret = np.log(data / data.shift(1)).dropna()
    
    # We only need the last `LOOKBACK` days for inference
    return log_ret.tail(lookback)


def run_inference(model_path="best_patchtst.pt", scaler_path="scaler.pkl", lookback=64):
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Using device: {device}")

    # 1. Load recent market data
    print("Loading recent market data...")
    recent_log_returns = load_data(lookback=lookback)
    asset_names = recent_log_returns.columns.tolist()
    num_assets = len(asset_names)
    
    if len(recent_log_returns) < lookback:
        raise ValueError(f"Not enough data. Need {lookback} days, but got {len(recent_log_returns)}.")

    # 2. Load the saved StandardScaler
    # Note: Ensure you saved it during training using: joblib.dump(scaler, 'scaler.pkl')
    if not os.path.exists(scaler_path):
        raise FileNotFoundError(f"Scaler file '{scaler_path}' not found. Please save it in your training script.")
    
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
    print("Running inference...")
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
        # Run inference
        predicted_returns = run_inference(model_path="best_patchtst.pt", scaler_path="scaler.pkl", lookback=64)
        
        print("\n=== Next Period Predicted Returns (Mu) ===")
        print(predicted_returns.round(6).sort_values(ascending=False))
        
        # Save to CSV for your Java backtester or portfolio allocator
        os.makedirs("saved_models", exist_ok=True)
        predicted_returns.to_csv("saved_models/patchtst_live_mu.csv")
        print("\nPredictions saved to saved_models/patchtst_live_mu.csv")
        
    except Exception as e:
        print(f"Error during inference: {e}")