# MAVERICK AI — Cloud recruiter demo

This add-on is for the existing MAVERICK AI V2 repository. Copy all files in this add-on into its root, preserving the `tests/` folder. It does not replace the local `app.py`, `app.js`, `index.html`, `style.css`, or local data. It runs `cloud_server.py` independently instead of the Windows launcher. The original n8n workflow remains documented and can still run locally. The hosted edition uses direct Gemini/Qdrant RAG, the existing V2 UI, source cards, chat history within each guest session, Markdown, export and themes. It is an invitation-only, read-only recruiter demo, not a hardened general-purpose public PDF upload platform.

## 1. Create an isolated Qdrant Cloud cluster

Open https://cloud.qdrant.io/ and create a new cluster (choose a free option if offered). Do not reuse any collection holding personal documents. Copy the HTTPS cluster endpoint and a database API key with permissions to create collections, write points and search. The service will lazily create `maverick_recruiter_demo_v1` and index three fictional ORBIT research passages when first used. The demo filters retrieval to its known sample document ID. There are no real PDFs or credentials in the add-on.

## 2. Push the cloud add-on into your private GitHub repo

From the original repository root in PowerShell:

```powershell
git status
git add cloud_server.py cloud-index.html cloud-app.js README-CLOUD.md tests/test_cloud_demo.py
git diff --cached --stat
git commit -m "Add invite-only cloud recruiter demo"
git push origin main
```

Never commit credentials, database files, private documents, or screenshots containing secrets. The original `.gitignore` should exclude such files. No actual local database is needed by the hosted demo.

## 3. Create a Render Web Service

Go to https://dashboard.render.com/ and choose New > Web Service, authorize access to your private GitHub repository, choose the `main` branch, select Python runtime and configure the service as follows (UI labels may change):

- Name: `maverick-ai-demo` (or an available name)
- Root directory: blank if `app.py` is in the repository root
- Build command: `pip install -r requirements.txt`
- Start command: `python cloud_server.py`
- Health check path: `/healthz`
- Instance type: free if available; otherwise choose a paid plan only after reviewing price

Environment variables (in Render dashboard, never Git):

| Variable | Value |
|---|---|
| `GEMINI_API_KEY` | A separate Gemini API key for the demo |
| `QDRANT_URL` | The HTTPS cluster endpoint, including port if supplied |
| `QDRANT_API_KEY` | The database API key |
| `MAV_DEMO_PASSCODE` | A strong random invitation passcode (16–256 characters) |
| `MAV_CHAT_MODEL` | `gemini-3.5-flash-lite` or a supported model from your Gemini account |

Render assigns `PORT` and usually `RENDER_EXTERNAL_HOSTNAME`. Do not set `PORT` manually. If the external hostname is absent or you use a custom domain, set `MAV_PUBLIC_HOST` to the exact public hostname without `https://` or path; redeploy. The cloud server binds to `0.0.0.0` and trusts only that configured host and its HTTPS origin. It uses Secure, HttpOnly, SameSite cookies. Keep the browser URL on HTTPS.

## 4. Test before sharing

Open the actual HTTPS URL provided by Render. Username is `demo`; enter the invitation passcode. Every successful login creates a separate guest identity and chat history. Test `What is the ORBIT project verification code?` (ORBIT2026) and `What is its battery life target?` (72 hours). Inspect the source cards. Ask about the project budget; the source says none is specified. Test a second incognito browser: no previous chat should appear. Wrong credentials should be denied. Uploads, account creation, settings, and deletion of source data are disabled on the server, not merely hidden in the interface. Test the service from mobile data with your laptop switched off. Share the HTTPS URL publicly only if you wish, and deliver the passcode privately. Do not enter confidential data in the demo.

## Limits and storage

- Session expires after 2 hours; signing in again starts a separate session. Local guest data is cleaned up on future logins after expiry. Export chats before leaving.
- Up to 12 chat submissions per guest session and 60 globally per UTC day per database, and 60 login attempts per 15-minute bucket. Quotas are intended to bound accidental usage, not provide production abuse resistance. Free ephemeral filesystems can reset counters and chat history upon restart/redeploy; apply Gemini provider-side project quota and billing controls. Use a separate API key/project for the demo.
- Render free instances may sleep or cold start; free plan availability and service policies must be checked on the providers' dashboards. Qdrant Cloud stores demo vectors independently of the app filesystem. No 24/7 uptime or free service is guaranteed. For persistent chats and more reliable service, use persistent storage and a paid instance as needed. No original local documents or users are migrated.
- The server uses bounded concurrency and the original Python HTTP server, suitable for a small demo; not a substitute for a production ASGI/WSGI server, external rate limiter, audit, monitoring or security review. Public uploads remain disabled by design. If you require remote uploads, persistent users, and full n8n mode, plan a separate production deployment.

## Test locally without cloud services

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_cloud_demo.py
```

The test uses fake Gemini and Qdrant responses and real HTTP/SQLite. A live Render deploy must be verified separately.
