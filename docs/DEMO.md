# Portfolio demo checklist

## Use a non-sensitive test document

Copy the following invented content into Word or any text editor that can export a text-based PDF. Save as `Maverick-Demo.pdf` outside the repository.

> ORBIT Research Lab is a fictional student research group. Its project is a solar-powered environmental monitoring device. The device measures temperature and humidity every 15 minutes. The prototype has a target battery life of 72 hours. The verification code is ORBIT2026. No budget has been specified.

Use **Private collection · verified retrieval** to keep this demo separate from your existing shared documents. Do not show your admit card, personal PDF text, username, credentials, API key, or private document names. Use a clean demo account if needed.

## Screenshot plan

Capture using `Win + Shift + S`. Save the images in `screenshots/` with the following suggested names:

| Filename | What to show |
|---|---|
| `chat-dashboard.png` | Clean V2 dashboard, no private content |
| `pdf-upload.png` | Uploading the fictional demo document |
| `rag-answer.png` | Formatted answer and expanded retrieved source |
| `document-manager.png` | Demo PDF and chunk counts |
| `n8n-ingestion.png` | Full successful ingestion workflow; hide credentials/URLs |
| `n8n-chatbot.png` | Full successful chat workflow; hide sensitive data |
| `qdrant-collection.png` | Demo collection count; avoid private payloads |

The existing `owner-setup.webp` is a real V2 first-run screenshot. Do not add links to other screenshots until they exist. In README, add each as `![Description](screenshots/filename.png)` once saved.

## Smoke test / demo questions

- `What is the verification code in the demo document?` → ORBIT2026, with matching source excerpt.
- `How often does it measure temperature and humidity?` → Every 15 minutes.
- `What is the target battery life?` → 72 hours.
- `What is the project budget?` → Not specified; should not invent a number.
- Ask a follow-up, rename and export the chat, switch theme and inspect document metadata.
- Delete only a disposable test upload. Start a fresh chat and verify the deleted text is no longer retrieved. Old chat answers can retain deleted facts.

## Suggested 90-second screen recording

| Time | On screen | Narration |
|---|---|---|
| 0–10 sec | Logo and clean dashboard | “MAVERICK AI is a document intelligence platform that answers questions using uploaded PDFs.” |
| 10–25 sec | n8n workflow overview | “The original no-code workflow extracts text, splits it, embeds it with Gemini and stores it in Qdrant.” |
| 25–45 sec | V2 direct PDF upload | “The upgraded application adds direct uploads, local accounts and document management.” |
| 45–65 sec | Ask verification code, open source | “The retrieval mode searches the document knowledge base and shows the actual retrieved source excerpt.” |
| 65–80 sec | Follow-up, history and theme | “Users can continue conversations, search chat titles, export answers and switch themes.” |
| 80–90 sec | Architecture diagram | “The project combines n8n automation, Python, Gemini and Qdrant in a local RAG prototype.” |

Record with Windows Snipping Tool video recording, Xbox Game Bar or OBS. Review the recording before publishing. Upload a sanitized video to a platform of your choice and then add its real link to README (or link a GitHub release asset). Do not upload large raw recordings into the Git repository.
