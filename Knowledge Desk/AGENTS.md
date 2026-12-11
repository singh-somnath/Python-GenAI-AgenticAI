# Project guidance

## Purpose
Enhance the existing enterprise RAG application to meet the requirements in
`docs/requirements/IITPatna-USDC-GenAI-Development-Program-Final-Evaluation.docx`
(or the equivalent location if the file is stored elsewhere).

## Working approach
- Inspect the current code and configuration before proposing changes.
- Preserve existing behavior unless a requirement calls for changing it.
- Map each requirement to the current implementation, a gap, and an acceptance check.
- Identify unclear or conflicting requirements before implementation.
- Make changes in small, reviewable steps and explain affected files.
- Do not assume a framework or provider that is not already established or approved.

## RAG requirements to preserve
- Keep private source documents local, as required by the specification.
- Support document ingestion from a local folder and at least two document formats.
- Maintain chunking, embeddings, and a local vector store.
- Provide semantic search and keyword search such as BM25, then combine their results.
- Rerank retrieved candidates before building the LLM context.
- Preserve relevant conversation context across follow-up questions.
- Ground answers in retrieved documents and show source citations.
- If retrieved documents do not support an answer, say the information was not found.
- Provide chat, conversation history, reset, sources, and basic error feedback in the UI.

## Security and privacy
- Never commit secrets, API keys, or private source documents.
- Do not log credentials, private document contents, or sensitive prompts.
- Preserve existing authentication, authorization, and tenant/document access checks.

## Verification
- First discover the repository's existing build, lint, and test commands.
- For behavior changes, run the relevant checks and report what passed or failed.

## Agreed product decisions
- Use the existing React UI. The evaluation document's Streamlit architecture
  diagram is illustrative; React is the selected UI framework.
- Support one local user. The browser can save multiple conversations in
  `localStorage`; there is no authentication, multi-user isolation, or
  document-scoped access control. Do not describe the app as a multi-user
  service or expose its API beyond localhost without revisiting those decisions.
- The browser sends recent turns with each chat request. The API does not
  persist browser conversations; terminal chat history exists only in the
  Python process and is lost when that process exits.
- Keep the existing Python RAG modules and make small, beginner-friendly changes.
  Keep `frontend/src/App.tsx` focused on state and API calls, with the main UI
  components in `frontend/src/components/`.
- The frontend uses React, TypeScript, and Vite. Keep shared browser/API data
  shapes in `frontend/src/types.ts` and browser storage operations in
  `frontend/src/services/conversationStore.ts`.
- Keep the existing OpenAI embedding and chat models, local FAISS index, BM25,
  and local cross-encoder models unless a later requirement changes them.

## Current implementation and acceptance checks

| Requirement | Current implementation | Acceptance check |
| --- | --- | --- |
| Local ingestion and two formats | `backend/loader.py` reads PDF and TXT from `data/`, normalizes text, splits overlapping chunks, and records file, page, and chunk metadata. | Add a PDF and TXT locally; both produce chunks with usable source metadata. |
| Embeddings and local vector store | `backend/retriever_faiss.py` uses OpenAI embeddings and saves a FAISS index under `store/`; its chunk fingerprint triggers rebuilds after document changes. | An unchanged corpus reuses the index; changed content rebuilds it. |
| Hybrid retrieval | `backend/retriever_bm25.py` builds keyword search; `backend/hybrid_retriever.py` searches BM25 and FAISS, limits reciprocal-rank-fused candidates, and reranks them with a local cross encoder. It sends the full top chunks to answer generation and stores reranker scores on copied metadata. | A query can find relevant text through either retrieval path and sends reranked full chunks to answer generation. |
| Follow-up questions and memory | `frontend/src/services/conversationStore.ts` saves full conversations in browser `localStorage`. `RAG_MAX_HISTORY_TURNS` (default `8`) is returned by the health endpoint, used by the UI when sending history, and enforced by the API. `backend/llmResponse.py` uses `RAG_RECENT_MESSAGES` (default `4`) to select recent human/assistant messages for query rewriting and answer generation; because it keeps whole turns, the default supplies two completed turns. The original question is used for answer generation. | A follow-up resolves references, a new topic stays independent, and reset clears the selected browser-saved conversation and its follow-up context. Changing `RAG_MAX_HISTORY_TURNS` changes both the UI request size and API validation after restart. |
| Grounded answers and not found | `backend/llmResponse.py` returns structured, self-contained answer claims grounded in retrieved context. `backend/citationEngine.py` checks each claim against retrieved chunks with an NLI model. `backend/rag_service.py` shows an answer only if every claim is supported; otherwise it returns `NOT_FOUND` with no sources. Provider failures remain errors. | Supported claims are shown with citations; empty retrieval or any unsupported claim produces not found and no sources; provider failure is reported as an error. |
| Claim-level citations | `backend/rag_service.py` numbers the supporting chunks returned by the checker, appends `[n]` after each supported claim, and returns numbered file, page, and chunk metadata. The same chunk reuses its number. | Every displayed citation number matches a returned source; repeated use of a chunk reuses its number. |
| Application boundary and terminal use | `backend/rag_service.py` wraps the shared pipeline. `api/app.py` exposes health and chat endpoints. `api/cli.py` uses the same service for terminal chat. Browser history is stored client-side and sent with chat requests; the API does not expose server-side conversation history or reset endpoints. | API and terminal answers use the same retrieval and answer path. Browser conversations remain available after an API restart. |
| React UI | `frontend/src/App.tsx` handles API calls and state. Typed components in `frontend/src/components/` provide chat, browser-saved conversation history, reset, numbered sources, loading and error feedback, and responsive layout. | A user can ask, view an answer and matching sources, revisit saved history, reset, and see errors. `npm run typecheck` and `npm run build` pass. |

## Privacy and current limits
- Source files and the FAISS index remain on the local machine, but source text
  is sent to OpenAI for embeddings. Retrieved context, questions, and relevant
  conversation text are sent to OpenAI for answer generation and query
  rewriting. Only use documents approved for that processing.
- Keep `.env`, new private files in `data/`, and generated indexes out of Git.
  Check previously tracked files separately before sharing the repository; the
  current repository has tracked files under `data/` that must be reviewed.
- Keep the API bound to `127.0.0.1` while authentication and document access
  controls are absent. Browser conversations persist in that browser's
  `localStorage`; terminal history exists only for the running Python process.
- `RAG_RECENT_MESSAGES` is named as a message count, but the formatter keeps
  whole question/answer turns and rounds odd values up to the next full turn.
  Its default of `4` supplies two completed turns. The browser/API request
  cap is configured separately with `RAG_MAX_HISTORY_TURNS` (default `8`).
- Browser storage data is parsed from JSON and only checked to be an array. Do
  not assume its runtime shape is valid just because the frontend is TypeScript;
  validate persisted data before using it.
- The NLI support decision and its 0.75 entailment threshold are heuristics.
  Numbered citations improve traceability but do not prove factual correctness.
  Check representative supported, unsupported, and follow-up questions against
  real local documents before claiming live answer quality.
- A live end-to-end answer still needs verification when provider connectivity
  is available. Unit tests, Ruff, TypeScript typechecking, and the Vite build
  have passed; these checks do not prove live model or retrieval quality.
