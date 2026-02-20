# Backend (minimal)

Quick steps to run the minimal Flask server locally (Windows PowerShell):

1. Create virtual environment

```powershell
python -m venv .venv
```

2. Activate (PowerShell)

```powershell
.venv\Scripts\Activate.ps1
```

3. Install dependencies

```powershell
pip install -r requirements.txt
```

4. Run server

```powershell
python app.py
```

Endpoints:

- `GET /` — service info
- `GET /health` — health check (200)
- `GET /api/portfolio` — sample portfolio JSON
