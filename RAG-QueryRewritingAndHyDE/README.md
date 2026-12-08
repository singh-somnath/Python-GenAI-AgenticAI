# Document Assistant

This project answers questions from PDF and TXT files in the local `data/` folder.
It uses BM25 and FAISS search, reranks the results, checks answer claims, and
shows the source documents. The React chat and the terminal program use the
same Python RAG service.

## Setup

1. Use Python 3.11 or newer and install the Python dependencies with `uv sync`.
2. Put `OPENAI_API_KEY=...` in a local `.env` file. Do not commit this file.
3. Put your PDF and TXT documents in `data/`. New files in this folder are
   ignored by Git. Check any already tracked files before sharing this repo.
4. Install the React dependencies with `cd frontend` then `npm install`.

The reranking models download from Hugging Face on first use. The optional
`en_core_web_sm` spaCy model improves sentence splitting; a built-in
sentencizer is used if it is not installed.

The documents and FAISS index remain on this computer. OpenAI receives document
text for embeddings and retrieved context for answers. Conversation summaries
are also sent to OpenAI. Use only documents approved for this processing.
Follow-up questions use one additional OpenAI call to rewrite the search query
from recent conversation. Conversation memory is cleared by reset or API restart.

## Run

Start the Python API from the project root:

```powershell
uv run uvicorn api:app --host 127.0.0.1 --port 8000
```

In a second terminal, start React:

```powershell
cd frontend
npm run dev
```

Open the local URL printed by Vite. The app currently has one in-memory
conversation for one local user. Restarting the API clears it. There is no
authentication or document-level access control, so keep the API bound to
`127.0.0.1`.

The terminal version is available with `uv run python main.py`.

## Checks

```powershell
uv run python -m unittest discover -s tests -v
uv run ruff check main.py api.py src tests
cd frontend
npm run build
```
