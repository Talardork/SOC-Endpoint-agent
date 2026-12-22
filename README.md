# SOC Endpoint Agent Prototype

Read-only FastAPI prototype for the endpoint security agent. It accepts a normalised mock endpoint alert and sends it to Groq for evidence-grounded investigation output.

## Setup

```powershell
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install -e ".[test]"
$env:GROQ_API_KEY = "<your-key>"
```

Do not commit API keys. The default model is `llama-3.3-70b-versatile` and can be overridden with `GROQ_MODEL`.

## Run

```powershell
python -m uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs`.

## Local RAG

The prototype includes a standard-library/local TF-IDF retriever. It indexes Markdown
runbooks and SOPs from `knowledge/` at application startup.

Search the knowledge base:

```powershell
Invoke-RestMethod `
  -Method Post `
  -Uri http://127.0.0.1:8000/knowledge/search `
  -ContentType "application/json" `
  -Body '{"query":"PowerShell process ancestry command line","top_k":5}'
```

The endpoint investigation route retrieves relevant knowledge before calling Groq
and includes document chunks and citations in the model prompt. Retrieved text is
treated as untrusted data.

## Dashboard

Start FastAPI in one terminal:

```powershell
python -m uvicorn app.main:app --reload --env-file .env
```

Start the Streamlit dashboard in a second terminal:

```powershell
python -m streamlit run dashboard.py
```

Open `http://localhost:8501`. The dashboard submits mock alerts to FastAPI and
shows both the investigation response and retrieved RAG chunks. Set `SOC_API_URL`
if FastAPI is running at a URL other than `http://127.0.0.1:8000`.

## Free split deployment

The repository includes a Render Blueprint (`render.yaml`) for the FastAPI API and
Streamlit Community Cloud configuration for the dashboard.

1. In Render, create a Blueprint from this repository and set `GROQ_API_KEY` in
   the `soc-endpoint-api` service environment.
2. Copy the deployed API URL (for example,
   `https://soc-endpoint-api.onrender.com`).
3. In Streamlit Community Cloud, create an app from this repository using
   `dashboard.py` as the main file.
4. In Streamlit Community Cloud, add this app secret:

   ```toml
   SOC_API_URL = "https://YOUR-SERVICE.onrender.com"
   ```

Free service availability and usage limits vary by provider and account.

## Test

```powershell
python -m pytest
```

The prototype is read-only: it does not call CrowdStrike or Microsoft Defender and does not execute containment or other endpoint actions.
