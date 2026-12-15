# Knowledge Desk

Knowledge Desk answers questions using PDF and TXT files stored in the local `data/` folder. It combines keyword search (BM25) with meaning-based search (FAISS), reranks the results, and shows citations to the retrieved files. You can use it in the React web interface or from a terminal; both use the same Python RAG service.

This is a local, single-user application. The API should stay bound to `127.0.0.1`. It has no sign-in or document-level access controls.

## How answers are made

1. The app reads PDF and TXT files from `data/`, splits their text into overlapping chunks, and keeps the file name, page number when available, and chunk ID with each chunk.
2. BM25 finds chunks by words, while FAISS finds chunks by meaning. The app combines both result lists and reranks the candidates before choosing context for the answer.
3. For a follow-up question, recent conversation turns help rewrite the search query so references such as “it” or “that policy” are clearer. The answer is still written for the question you asked.
4. The model is asked to answer from the retrieved text and mark sources with IDs such as `[S1]`. The app converts valid IDs into numbered citations and shows file, page, and chunk details.
5. If search finds no context, the app says the information was not found. If the API or a model call fails, the app reports an error.

Citations point to retrieved chunks, but the app does not independently check whether each cited chunk proves the nearby claim. Check important answers against the original document.

## Requirements

- Python 3.11 or newer
- [`uv`](https://docs.astral.sh/uv/getting-started/installation/) for Python dependencies
- Node.js and npm for the React interface
- An OpenAI API key

The reranking model is downloaded from Hugging Face the first time it is needed, so initial use needs network access.

## Setup

Run these commands from the project root in PowerShell:

```powershell
uv sync
Copy-Item .env.example .env
```

Open `.env` and replace the example value with your OpenAI API key. Do not commit `.env`.

Create the `data/` folder if it does not exist, then place your PDF and TXT files there. The app needs at least one readable supported document to answer questions. Unsupported or unreadable files are skipped. New files in `data/` are ignored by Git, but review any files already tracked by Git before sharing the repository.

Install the web interface dependencies:

```powershell
Set-Location frontend
npm install
Set-Location ..
```

Backend defaults and environment variable settings are listed in `backend/settings.py`. For example, `RAG_MAX_HISTORY_TURNS` sets how many completed turns the UI sends and the API accepts. It defaults to `8` and can be set from `1` to `50`. `RAG_RECENT_MESSAGES` separately controls how much of the supplied conversation the model uses. Settings are read when the Python process starts, so restart the API after changing them.

## Run the app

Open two PowerShell terminals in the project root.

In the first terminal, start the API:

```powershell
uv run uvicorn api.app:app --host 127.0.0.1 --port 8000
```

In the second terminal, start the React interface:

```powershell
Set-Location frontend
npm run dev
```

Open the local URL printed by Vite. Keep the API terminal running while using the web interface.

The API writes operational error details to `logs/api.log`. The file rotates at about 2 MB and keeps three older files. The log does not include question text or provider error messages; log files are ignored by Git.

The browser saves conversations and citations in its local storage. They remain available after an API restart, and clearing the browser's site data deletes them. Each request sends recent turns to the API for follow-up questions; the API does not save browser conversation history. Terminal chat history lasts only while the Python process is running.

To use the terminal interface instead, run this from the project root:

```powershell
uv run python -m api.cli
```

## Troubleshooting

- **The app cannot connect:** Check that the API is running in the first terminal at `127.0.0.1:8000`.
- **The API reports an answer error:** Check that `.env` contains a valid `OPENAI_API_KEY`, then review `logs/api.log` for safe diagnostic details.
- **No useful sources appear:** Confirm that `data/` contains readable PDF or TXT files with relevant text. Scanned PDFs without extractable text may not produce searchable content.
- **First startup is slow or fails during model setup:** Confirm network access so the reranking model can download from Hugging Face.

## Checks

Run Python checks from the project root:

```powershell
uv run python -m unittest discover -s tests -v
uv run ruff check backend api tests
```

Run the React type check and production build from `frontend/`:

```powershell
Set-Location frontend
npm run typecheck
npm run build
```

These checks do not verify answer quality with a live model. For that, run the app with approved local documents and working provider access, then try supported, unsupported, and follow-up questions.
