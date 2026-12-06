<div align="center">

# MAVERICK AI

### Ask. Discover. Understand.

**A local RAG-powered document intelligence platform with n8n workflows, a custom chat interface, and evidence-backed retrieval.**

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![n8n](https://img.shields.io/badge/n8n-Workflow%20Automation-EA4B71?logo=n8n&logoColor=white)
![Gemini](https://img.shields.io/badge/Google-Gemini-4285F4?logo=google&logoColor=white)
![Qdrant](https://img.shields.io/badge/Qdrant-Vector%20Search-DC3655)
![Docker](https://img.shields.io/badge/Docker-Local%20Services-2496ED?logo=docker&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-Chat%20History-003B57?logo=sqlite&logoColor=white)
![Status](https://img.shields.io/badge/Status-Local%20Prototype-0D9488)

[Overview](#overview) • [Architecture](#architecture) • [Quick start](#quick-start) • [Features](#features) • [Demo](#demo) • [Testing](#testing)

</div>

## Overview

MAVERICK AI turns text-based PDFs into a searchable knowledge base and provides a conversational interface for asking questions, exploring concepts and requesting document summaries. Rather than relying solely on an LLM's general knowledge, it retrieves relevant document chunks and supplies them as context for answer generation.

The project began as a no-code n8n RAG chatbot and evolved into a hybrid application with a Python backend, local accounts, document management and a custom web interface. The original n8n AI Agent remains available alongside direct retrieval modes.

## Features

| Area | Capabilities |
|---|---|
| Document ingestion | Direct PDF upload, drag-and-drop, extraction, chunking and embedding |
| Retrieval | Qdrant cosine similarity search, Gemini generation, conversational context |
| Evidence | Expandable retrieved excerpts, filenames and page numbers where available |
| Chat experience | Sanitized Markdown, thinking indicator, copy and regenerate latest answer |
| Conversation management | Search titles, rename, delete and export chats as Markdown |
| Knowledge management | Inspect stored chunks and remove document vectors |
| Local accounts | Password hashing, server-side sessions, owner-managed private accounts |
| Interface | Responsive design, dark/light themes |

Source cards show actual retrieved context in direct retrieval modes; they do not guarantee every generated claim is correct. The n8n mode does not expose independently verified source cards. This is a local prototype, not a production-secure multi-tenant system.

## Architecture

![MAVERICK AI architecture](docs/architecture.svg)

### Original n8n pipelines

```mermaid
flowchart LR
    F[PDF Form Trigger] --> Q[Qdrant: Insert Documents]
    L[Default Data Loader] -. Document .-> Q
    T[Recursive Character Text Splitter] -. Splitter .-> L
    E[Gemini Embeddings] -. Embedding .-> Q
```

```mermaid
flowchart LR
    C[Chat Trigger] --> A[AI Agent]
    M[Gemini Chat Model] -. Model .-> A
    S[Simple Memory] -. Memory .-> A
    S -. Previous session .-> C
    Q[Qdrant Retrieval Tool] -. Tool .-> A
    E[Gemini Embeddings] -. Embedding .-> Q
```

### Operating modes

| Mode | Answer generation | Knowledge base | Access |
|---|---|---|---|
| Existing n8n | Published n8n AI Agent | `rag_documents` | Owner |
| Shared retrieval | Python + Gemini | `rag_documents` | Owner |
| Private workspace | Python + Gemini | Separate collection per account | Owner and private users |

Direct ingestion writes extracted text and vectors to Qdrant; raw PDF files are not retained by V2. In direct retrieval modes, up to five retrieved chunks are supplied to Gemini. A broad summary may therefore not cover every document or page.

### Retrieval configuration

- Embedding model: `gemini-embedding-001`, default 3072 dimensions
- Vector similarity: cosine distance
- V2 text chunking: 1000 characters, 200-character overlap, page-level metadata
- Chat model: configurable Gemini model (default in V2: `gemini-3.5-flash-lite`, subject to API availability)

## Technology stack

| Layer | Technology |
|---|---|
| Frontend | HTML, CSS, vanilla JavaScript |
| Backend | Python HTTP server |
| Workflow automation | n8n |
| AI | Google Gemini chat and embeddings APIs |
| Vector database | Qdrant |
| Local state | SQLite |
| PDF parsing | pypdf |
| Markdown | markdown-it-py and Bleach |
| Local infrastructure | Docker Compose |

## Quick start

**Prerequisites:** Python 3.11 or 3.12 recommended, Docker Desktop, Git, and a Google AI Studio API key for direct modes. Internet access is required for dependency installation and Gemini requests.

### 1. Clone the repository

```powershell
git clone https://github.com/gauravmes9a11-alt/Maverick-AI.git
cd Maverick-AI
```

For a private repository, authenticate with an authorized GitHub account.

### 2. Start local infrastructure

For a fresh installation only:

```powershell
docker compose up -d
docker compose ps
```

- n8n: http://localhost:5678
- Qdrant: http://localhost:6333/dashboard

**Already using n8n/Qdrant?** Keep your original Compose project and its volumes. Do not start a second copy using the same ports/container names, or run `docker compose down -v`. The included Compose file uses floating image tags as in the original setup; exact installed versions can vary.

### 3. Run MAVERICK

On Windows, run `START-MAVERICK.bat` or use PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Open http://127.0.0.1:8080 and create a local owner account.

### 4. Configure the backend

For the quickest fresh setup, select **Private collection · verified retrieval** in Connection settings, configure your own Gemini key and upload a text-based PDF. This mode does not require importing n8n workflows.

To use the original n8n implementation, create/import the ingestion and chat workflows, configure credentials and publish both. See [workflow setup](workflows/README.md). Paste the production chat URL (and optionally the form URL) in the app's Connection settings. Select the existing n8n mode.

To reuse a compatible existing `rag_documents` collection and inspect actual source excerpts, use **Shared collection · verified retrieval** with the same embedding model.

For full setup, troubleshooting, feature limits and security notes, see [Setup guide](docs/SETUP.md).

## Demo

### Owner account setup

<img src="screenshots/owner-setup.webp" alt="MAVERICK AI V2 first-run owner account screen" width="420">

Additional chat, upload, source and workflow screenshots and the recorded demo can be added following the [demo checklist](docs/DEMO.md). The supplied screenshot is from the running V2 first-run interface; no fabricated chatbot results are included.

## Project structure

```text
Maverick-AI/
├── app.py                 # Local API, authentication, retrieval and ingestion
├── app.js                 # Frontend logic
├── index.html             # Web interface
├── style.css              # Layout and themes
├── requirements.txt       # Python dependencies
├── START-MAVERICK.bat      # Windows launcher
├── docker-compose.yml     # Fresh n8n/Qdrant environment
├── tests/                 # Offline integration tests
├── docs/                  # Architecture, setup and demo guide
├── workflows/             # Workflow setup and sanitized exports (when added)
└── screenshots/           # Safe application screenshots
```

## Testing

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The included integration suite tests local HTTP, SQLite, PDF extraction and Markdown rendering using simulated Gemini, Qdrant and n8n services. Live API availability, browser behavior and Windows setup should be verified separately. See the [demo checklist](docs/DEMO.md) for an end-to-end smoke test.

## Privacy and limitations

- Local-only prototype: n8n, Qdrant and the app bind to loopback. Do not expose the ports or use public tunnels without hardening and a security review.
- PDF text and retrieved context may be sent to Gemini. Use non-sensitive documents and respect API quotas and costs.
- Never commit API keys, credentials, private PDFs, local SQLite files, chat logs or Docker volumes.
- Private collections provide app-level separation, not protection against someone with direct access to the local services or host.
- Text-based PDFs only; scanned/encrypted PDFs need separate handling. V2 limits uploads to 15 MB, 100 pages and 240 chunks.
- Retrieval may be incomplete; check answers against original source documents.

## Future scope

- Streaming responses and richer document filters
- OCR for scanned documents
- Retrieval evaluation and reranking
- Production-grade deployment, authentication and security review
- Broader file format support

---

Built as a practical AI/ML project exploring retrieval-augmented generation, no-code orchestration and full-stack document intelligence.
