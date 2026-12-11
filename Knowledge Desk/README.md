# Knowledge Desk

This project answers questions from PDF and TXT files in the local `data/` folder.
It uses BM25 and FAISS search, reranks the results, checks answer claims, and
shows numbered source citations. The React chat and the terminal program use the
same Python RAG service.

## How answers are built

1. The loader reads local PDF and TXT files, splits them into chunks, and keeps
   each chunk's file name, page number when available, and chunk ID.
2. FAISS semantic search and BM25 keyword search find candidate chunks. The
   results are fused with reciprocal rank fusion, then reranked. The selected
   full chunks are sent to answer generation to preserve their context.
3. Follow-up questions use recent turns from the selected browser-saved
   conversation to form a standalone search question. The answer still responds
   to the user's original wording.
4. The model drafts an answer from the retrieved context. A local claim checker
   matches each sentence to a supporting chunk. The app adds a number such as
   `[1]` after each accepted sentence and shows the matching file and page below.
5. If no context is found or any sentence fails the support check, the app says
   the information was not found and shows no sources. Provider failures appear
   as errors rather than as a not-found answer.

The support check uses a model and a heuristic threshold. A citation helps you
trace an answer to a chunk, but you should verify important answers in the
original document.

## Setup

1. Use Python 3.11 or newer and install the Python dependencies with `uv sync`.
2. Copy `.env.example` to `.env` and add your OpenAI API key. Do not commit `.env`.
   Backend defaults and validation live in `backend/settings.py`; environment
   variables such as `RAG_CHAT_MODEL` override those defaults. Settings are
   cached for the process, so restart the API after changing configuration.
   Set `RAG_MAX_HISTORY_TURNS` to control how many completed turns the UI sends
   and the API accepts (default: `8`, allowed range: `1`–`50`). This is separate from
   `RAG_RECENT_MESSAGES`, which controls how much of that history the model uses.
3. Put your PDF and TXT documents in `data/`. New files in this folder are
   ignored by Git. Check any already tracked files before sharing this repo.
4. Install the React dependencies with `cd frontend` then `npm install`.

The reranking and claim-checking models download from Hugging Face on first use.
The optional `en_core_web_sm` spaCy model improves sentence splitting for claim
checking; a built-in sentencizer is used if it is not installed.

The documents and FAISS index remain on this computer. OpenAI receives document
text for embeddings, plus retrieved context and conversation text for answers,
follow-up query rewriting, and answers. Use only documents approved for this
processing. The browser stores conversation text and citations in local storage;
clearing the browser's site data removes those saved conversations.

## Run

Start the Python API from the project root:

```powershell
uv run uvicorn api.app:app --host 127.0.0.1 --port 8000
```

API failure diagnostics are written to `logs/api.log`. The log rotates at about
2 MB and keeps three previous files; generated log files are ignored by Git.

In a second terminal, start React:

```powershell
cd frontend
npm run dev
```

Open the local URL printed by Vite. Conversations are saved in this browser and
remain available after an API restart. Each chat request sends recent turns to
the API so follow-up questions keep their context. There is no authentication
or document-level access control, so keep the API bound to `127.0.0.1`. The
React UI provides saved conversations, numbered sources, and connection or
answer error feedback. Its main components are in `frontend/src/components/`.

The terminal version is available with `uv run python -m api.cli`.

Python code is organized into `backend/` for the RAG pipeline and service, and
`api/` for the HTTP API and terminal entry point.

## Checks

```powershell
uv run python -m unittest discover -s tests -v
uv run ruff check backend api tests
cd frontend
npm run build
```

These checks passed after the citation update. A live end-to-end answer still
needs verification: the last API startup attempt encountered an OpenAI
connection error while creating the initial FAISS embeddings. If startup fails
there, check provider connectivity and the local API key before testing chat.
