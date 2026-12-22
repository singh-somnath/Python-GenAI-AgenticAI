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

Internet access is needed to install packages, download the ranking model from Hugging Face, and use OpenAI. The OpenAI key needs access to the configured chat and embedding models and available usage credit. OpenAI usage may incur charges.

## Setup

The following steps use PowerShell. Open a terminal in the `Knowledge Desk` project root before you begin.

### 1. Install the Python dependencies

Install Python and [`uv`](https://docs.astral.sh/uv/getting-started/installation/), then check that both commands are available:

```powershell
python --version
uv --version
```

Choose one of the following setup options from the project root.

#### Option A — Use `uv sync` (recommended)

```powershell
uv sync
```

`uv sync` creates the local `.venv` environment and installs the Python packages defined in `pyproject.toml` using `uv.lock`. Use the `uv run` commands below without activating the environment.

#### Option B — Create the environment manually with `uv venv`

If you already have a Python 3.11 `.venv` for this project, skip the first command.

```powershell
uv venv --python 3.11
.\.venv\Scripts\Activate.ps1
uv pip install -r requirements.txt
```

In each new PowerShell terminal, run `.\.venv\Scripts\Activate.ps1` from the project root before running Python commands. Use the Option B commands below to avoid having `uv run` automatically sync the environment with `uv.lock`.

### 2. Set the OpenAI API key

From the project root, create your local settings file:

```powershell
Copy-Item .env.example .env
```

Open `.env` and replace the example value with your OpenAI API key. Do not commit `.env`.

### 3. Prepare the documents

Create the `data/` folder if it does not exist, then place your PDF and TXT files there. The app needs at least one readable supported document to answer questions. Unsupported or unreadable files are skipped. New files in `data/` are ignored by Git, but review any files already tracked by Git before sharing the repository.

The repository includes `data/Leave_Policy.pdf`, a fictional policy for testing. It is not real HR guidance. You can use it for the examples below.

Documents are loaded when the API or terminal interface starts. Restart it after adding, changing, or removing documents. The saved FAISS index is reused when the documents and embedding model have not changed; otherwise, it is rebuilt.

### 4. Install the React frontend dependencies

Install Node.js and npm, then run these commands from the project root:

```powershell
Set-Location frontend
npm install
Set-Location ..
```

This installs the packages listed in `frontend/package.json`. The final command returns you to the project root. You can check your installation with `node --version` and `npm --version`.

### Optional settings

Backend defaults and environment variable settings are listed in `backend/settings.py`. For example, `RAG_MAX_HISTORY_TURNS` sets how many completed turns the UI sends and the API accepts. It defaults to `8` and can be set from `1` to `50`. `RAG_RECENT_MESSAGES` separately controls how much of the supplied conversation the model uses. Settings are read when the Python process starts, so restart the API after changing them.

## Run the app

Open two PowerShell terminals in the project root.

In the first terminal, start the API:

```powershell
uv run uvicorn api.app:app --host 127.0.0.1 --port 8000
```

For Option B, start the API from the activated environment instead.

```powershell
python -m uvicorn api.app:app --host 127.0.0.1 --port 8000
```

In the second terminal, start the React interface:

```powershell
Set-Location frontend
npm run dev
```

Wait for the API terminal to show that startup is complete, then open the local URL printed by Vite. The first startup may take longer while the app downloads a model and prepares the document search index. Keep both terminals running while using the web interface.

To check the backend on its own, open `http://127.0.0.1:8000/api/health` in a browser after startup. A ready response shows `"status": "ready"`. To stop the app, press `Ctrl+C` in each terminal.

The API writes operational error details to `logs/api.log`. The file rotates at about 2 MB and keeps three older files. The log does not include question text or provider error messages; log files are ignored by Git.

The browser saves conversations and citations in its local storage. They remain available after an API restart, and clearing the browser's site data deletes them. Each request sends recent turns to the API for follow-up questions; the API does not save browser conversation history. Terminal chat history lasts only while the Python process is running.

To use the terminal interface instead, run this from the project root:

```powershell
uv run python -m api.cli
```

For Option B, use the activated environment instead.

```powershell
python -m api.cli
```

Type a question at the prompt. Enter `reset` to clear the terminal conversation or `exit` to quit.

## Test the full app

Complete setup and start both the API and the web interface. The examples below use the included fictional `Leave_Policy.pdf`. Answers can vary, so check each answer against the document rather than expecting the same wording.

1. **Ask a question:** Enter “How many annual leave days are available each year?” The policy says 24 working days. Check that the answer refers to the policy and gives a source.
2. **Ask a follow-up:** In the same conversation, ask “How many can be carried over?” The policy allows up to 10 unused annual leave days to carry over, to be used by 31 March. Check that the answer understands the earlier question.
3. **Review the source:** Match the numbered reference in the answer with the source details in the interface. Open the original PDF and check the relevant page and passage.
4. **Ask about missing information:** Ask “What is the company's travel reimbursement limit?” The sample leave policy does not specify one. Check that the app does not invent an amount. A lack of useful search results or an unclear answer can also reveal a limitation to investigate.
5. **Try saved conversations:** Start a new conversation, then return to the earlier one from the sidebar. Refresh the page and check that the saved conversation is still there. Clear the selected conversation and confirm it is removed.
6. **Try another document:** Add a readable PDF or TXT file to `data/`, restart the API, and ask a question answered by that file. Check the answer and source against the document. Use a document approved for sharing with OpenAI.
7. **Check connection feedback:** Stop the API, then send a question or use the connection retry option. Check that the interface reports a connection problem. Restart the API before continuing.

The terminal interface can also be tested with the first two questions. Enter `reset` to clear its conversation and `exit` to close it. Terminal history is not saved after the process ends.

The app uses model-generated answers, so a citation alone does not prove an answer is correct. Review answers against the source, especially when testing missing information or follow-up questions.

## React frontend architecture

The web interface uses React, TypeScript, and Vite.

Node.js 22 LTS is recommended to match the current development environment (version 22.24.0). Install a current patch release from the [Node.js website](https://nodejs.org/). npm comes with Node.js. The project does not currently enforce a Node.js version. Check your installation with `node --version` and `npm --version`. See the [Node.js release schedule](https://nodejs.org/en/about/previous-releases) for supported versions.

See [Run the app](#run-the-app) to start the frontend and Python API.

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

For Option B, run Ruff in the activated environment instead.

```powershell
ruff check backend api
```

Run the React type check and production build from `frontend/`:

```powershell
Set-Location frontend
npm run typecheck
npm run build
```

These checks do not verify answer quality with a live model. For that, run the app with approved local documents and working provider access, then try supported, unsupported, and follow-up questions.

## Contact

For help with setup, access, or application issues, contact Somnath Singh:

- Email: [me.somnath.singh@gmail.com](mailto:me.somnath.singh@gmail.com)
- Phone: 7980229392
