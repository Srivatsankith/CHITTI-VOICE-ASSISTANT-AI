# CHITTI Web

FastAPI + Gemini with the original CHITTI animated interface. Chrome recommended for voice recognition. Browser voice support varies; text input remains available. Website and YouTube commands return clickable links. Windows automation is not exposed.

## Local setup (PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
$env:GEMINI_API_KEY = 'YOUR_KEY'
.venv\Scripts\python -m uvicorn main:app --reload
```

Open http://localhost:8000. Never commit API keys.

## Render

Create a Web Service from this repository or use the render.yaml Blueprint. Set GEMINI_API_KEY in Render, optionally override GEMINI_MODEL, and deploy. Health endpoint: /api/health. Free service may sleep. The demo has basic in-memory request limits, not authentication or a durable quota; configure provider spending limits before public sharing. Conversation context stays in each browser tab and is sent with each request. Legacy desktop engine files are retained but not imported by the web server.
