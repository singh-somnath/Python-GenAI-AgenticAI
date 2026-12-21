# Knowledge Desk

## Project overview

Knowledge Desk answers questions using PDF and TXT files stored in the local `data/` folder. It combines keyword search (BM25) with meaning-based search (FAISS), reranks the results, and shows citations to the retrieved files. You can use it in the React web interface or from a terminal; both use the same Python RAG service.

This is a local, single-user application. The API should stay bound to `127.0.0.1`. It has no sign-in or document-level access controls.

## Architecture overview

The React interface sends questions to a local FastAPI server. The terminal interface calls the same Python service directly. The service reads local documents, searches them, and uses OpenAI models to create embeddings and generate answers. A local reranking model helps select the most relevant passages.

```text
Browser (React) --> FastAPI --> RAG service <-- Terminal interface
                                  |
                    Local PDF and TXT documents
                                  |
                 BM25 + FAISS search --> reranking
                                  |
                    OpenAI answer --> citations
```

Document text is sent to OpenAI to create embeddings, and questions, relevant passages, and recent conversation context are sent to OpenAI for processing. Use documents that your organization permits you to share with the provider. OpenAI usage may incur charges.

### How answers are made

1. The app reads PDF and TXT files from `data/`, splits their text into overlapping chunks, and keeps the file name, page number when available, and chunk ID with each chunk.
2. BM25 finds chunks by words, while FAISS finds chunks by meaning. The app combines both result lists and reranks the candidates before choosing context for the answer.
3. For a follow-up question, recent conversation turns help rewrite the search query so references such as “it” or “that policy” are clearer. The answer is still written for the question you asked.
4. The model is asked to answer from the retrieved text and mark sources with IDs such as `[S1]`. The app converts valid IDs into numbered citations and shows file, page, and chunk details.
5. If search finds no context, the app says the information was not found. If the API or a model call fails, the app reports an error.

Citations point to retrieved chunks, but the app does not independently check whether each cited chunk proves the nearby claim. Check important answers against the original document.

## Project structure

```text
Knowledge Desk/
├── api/                 # FastAPI endpoints and terminal interface
├── backend/             # Document loading, search, answer generation, and settings
├── data/                # Place PDF and TXT documents here
├── frontend/            # React interface and Vite configuration
│   └── src/             # Interface components, styles, and conversation storage
├── ppt/                 # Project presentation
├── store/               # Generated local FAISS index, created when needed
├── logs/                # Generated API logs, created when needed
├── .env.example         # Example environment settings
├── pyproject.toml       # Python project and dependencies
├── uv.lock              # Locked Python dependencies
└── requirements.txt     # Python dependency list
```

## Requirements

- Python 3.11 or newer (the current development environment uses 3.11.9)
- [`uv`](https://docs.astral.sh/uv/getting-started/installation/) for Python dependencies
- Node.js 22 LTS and npm for the React interface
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

Documents are loaded when the API or terminal interface starts. Restart it after adding, changing, or removing documents. The saved FAISS index is reused when the documents and embedding model have not changed; otherwise, it is rebuilt.

Install the web interface dependencies as described in [React frontend setup and architecture](#react-frontend-setup-and-architecture).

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

Type a question at the prompt. Enter `reset` to clear the terminal conversation or `exit` to quit.

## React frontend setup and architecture

The web interface uses React, TypeScript, and Vite. Install Node.js and npm, then install the frontend dependencies from the project root:

Node.js 22 LTS is recommended to match the current development environment (version 22.24.0). Install a current patch release from the [Node.js website](https://nodejs.org/). npm comes with Node.js. The project does not currently enforce a Node.js version. Check your installation with `node --version` and `npm --version`. See the [Node.js release schedule](https://nodejs.org/en/about/previous-releases) for supported versions.

```powershell
Set-Location frontend
npm install
```

To start the development server, run `npm run dev` in the same `frontend/` directory and open the URL printed in the terminal. Start the Python API in a separate terminal as shown in [Run the app](#run-the-app); the interface needs it to answer questions.

The main frontend files have these roles:

- `frontend/src/main.tsx` starts the React app and loads the shared styles.
- `frontend/src/App.tsx` manages the current chat, connection status, and requests to the API.
- `frontend/src/components/` contains the visible parts of the interface, including the conversation, message composer, sidebar, and error messages.
- `frontend/src/services/conversationStore.ts` saves and retrieves conversations in browser local storage.
- `frontend/src/types.ts` defines the TypeScript data types used by the interface.
- `frontend/vite.config.ts` forwards requests beginning with `/api` to the local API at `127.0.0.1:8000` during development.

On startup, the interface calls `/api/health` to check the connection and obtain the conversation history limit. When an employee asks a question, it sends the question and recent conversation turns to `/api/chat`, then displays the answer and sources returned by the API.

## Troubleshooting

- **The app cannot connect:** Check that the API is running in the first terminal at `127.0.0.1:8000`.
- **The API reports an answer error:** Check that `.env` contains a valid `OPENAI_API_KEY`, then review `logs/api.log` for safe diagnostic details.
- **No useful sources appear:** Confirm that `data/` contains readable PDF or TXT files with relevant text. Scanned PDFs without extractable text may not produce searchable content.
- **First startup is slow or fails during model setup:** Confirm network access so the reranking model can download from Hugging Face.

## Checks

Run the Python lint check from the project root:

```powershell
uv run ruff check backend api
```

Run the React type check and production build from `frontend/`:

```powershell
Set-Location frontend
npm run typecheck
npm run build
```

These checks do not verify answer quality with a live model. For that, run the app with approved local documents and working provider access, then try supported, unsupported, and follow-up questions.

## Contact

For help with setup, access, or application issues, contact your project's maintainer or your internal IT support team. Add the appropriate team name and contact details here when they are available.
