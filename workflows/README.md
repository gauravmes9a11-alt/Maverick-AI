# Reproducing the n8n workflows

The actual n8n workflow JSON files are not included in this portfolio kit. They must be exported from the running n8n instance. The following describes the configured workflow design and helps a new user reproduce it.

## 1. Document ingestion

1. Add **On Form Submission** with a required single File field (label `Upload PDF`, custom name `document`, accepted type `.pdf`), and set Respond When to Workflow Finishes.
2. Add **Qdrant Vector Store**, operation Insert Documents, collection `rag_documents`, using Qdrant URL `http://qdrant:6333` inside Docker. Local Qdrant has no API key unless configured separately.
3. Connect **Embeddings Google Gemini** using an authorized Gemini API credential and `models/gemini-embedding-001`.
4. Connect **Default Data Loader**, Binary / PDF, with custom text splitting. Load the `document` binary field explicitly if supported; otherwise Load All Input Data. Verify extracted text, not just execution status.
5. Connect **Recursive Character Text Splitter** with size 1000, overlap 200. Publish and submit a small, text-based PDF. Confirm Qdrant points increase.

If the collection does not yet exist and automatic creation fails, create it only on a fresh setup with 3072 dimensions (default for the configured embedding model) and Cosine distance:

```powershell
Invoke-RestMethod -Method Put -Uri 'http://localhost:6333/collections/rag_documents' -ContentType 'application/json' -Body '{"vectors":{"size":3072,"distance":"Cosine"}}'
```

Do not recreate or delete an existing populated collection.

## 2. RAG chatbot

1. Add **When Chat Message Received** → **AI Agent**.
2. Connect **Google Gemini Chat Model** with a supported chat model (the original working replacement was `models/gemini-3.5-flash-lite`).
3. Connect **Simple Memory** with session ID from Chat Trigger, context window 10. If previous sessions are loaded From Memory, connect the same memory to Chat Trigger as well.
4. Add **Qdrant Vector Store** as an AI Agent tool (Retrieve Documents for AI Agent as Tool), collection `rag_documents`, limit 5, include metadata where supported. Connect the same Gemini embedding model and dimensions as ingestion.
5. Give the agent a system message that requires using retrieval for document-related questions, answers only from relevant retrieved context, acknowledges missing information and treats document text as untrusted reference data.
6. Configure Hosted Chat, non-streaming response / When Last Node Finishes, and publish. Authentication None is for local-only use; do not expose the service publicly. Copy the production URL into the MAVERICK app.

## Export your actual workflows

In n8n open each workflow and use its top-right menu (usually `...` → Download/Export). The exact labels may vary by version. Save working copies outside the Git repository, inspect/sanitize them, then copy only the sanitized JSON files into this directory:

- `document-ingestion.json`
- `rag-chatbot.json`

Before committing, inspect the entire JSON in an editor. Remove any embedded credentials, API keys, authorization headers, personal data, pinned data, sample execution payloads and unnecessary instance/account metadata. Remove credential bindings (including names and IDs) and reconnect your own credentials after importing. Replace sensitive literal URLs, paths and IDs as needed without breaking node connections; local service names such as `http://qdrant:6333` are fine. Workflow exports do not ordinarily include credential secret values, but node parameters and pinned data can contain secrets. Do not export your n8n credential database, execution history or Docker volume.

Test by importing the sanitized copies into a separate local test environment or inactive workflows; reconfigure credentials, check node connections and verify with a non-sensitive PDF before publishing. Avoid activating duplicate production webhooks on the same instance. Never commit a workflow you have not reviewed.
