# Email Automation - FastAPI Server

Quick scaffold of a minimal FastAPI server.

Run locally:

1. Create a virtual environment and activate it:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install dependencies:

```powershell
pip install -r requirements.txt
```

3. Start the server from the `Server` folder:

```powershell
python main.py
# or
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Endpoints:

- `GET /` — basic info
- `GET /health` — health check
- `POST /echo` — JSON body `{ "message": "..." }`, returns `{ "echo": "..." }`
