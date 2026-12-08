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
- Support one local user and one in-memory conversation for now. There is no
  authentication, multi-user isolation, or document-scoped access control yet.
  Do not describe the current app as a multi-user service or expose its API
  beyond localhost without revisiting those decisions.
- Keep the existing Python RAG modules and make small, beginner-friendly changes.
  Keep `frontend/src/App.jsx` focused on state and API calls, with the main UI
  components in `frontend/src/components/`.
- Keep the existing OpenAI embedding and chat models, local FAISS index, BM25,
  and local cross-encoder models unless a later requirement changes them.

## Current implementation and acceptance checks

| Requirement | Current implementation | Acceptance check |
| --- | --- | --- |
| Local ingestion and two formats | `src/loader.py` reads PDF and TXT from `data/`, normalizes text, splits overlapping chunks, and records file, page, and chunk metadata. | Add a PDF and TXT locally; both produce chunks with usable source metadata. |
| Embeddings and local vector store | `src/retriever_faiss.py` uses OpenAI embeddings and saves a FAISS index under `store/`; its chunk fingerprint triggers rebuilds after document changes. | An unchanged corpus reuses the index; changed content rebuilds it. |
| Hybrid retrieval | `src/retriever_bm25.py` builds keyword search; `src/hybrid_retriever.py` searches BM25 and FAISS, combines candidates with reciprocal rank fusion, reranks them with a local cross encoder, and shortens the top chunks. Reranker scores remain in document metadata. | A query can find relevant text through either retrieval path and sends reranked chunks to answer generation. |
| Follow-up questions and memory | `src/llmResponse.py` rewrites follow-ups into standalone search questions using recent history and an earlier summary. The original question is still used for the answer. `src/rag_service.py` keeps the visible history; reset clears both history and memory. | A follow-up resolves references, a new topic stays independent, and reset removes prior context. |
| Grounded answers and not found | The answer prompt limits factual claims to retrieved context. `src/citationEngine.py` checks draft sentences against retrieved chunks with an NLI model. `src/rag_service.py` shows an answer only if every checked sentence is supported; otherwise it returns `NOT_FOUND` with no sources. Provider failures remain errors. | Supported answers are shown; empty retrieval or any unsupported claim produces not found and no sources; provider failure is reported as an error. |
| Sentence-level citations | `src/rag_service.py` numbers the supporting chunks returned by the checker, appends `[n]` after each supported sentence, and returns numbered file, page, and chunk metadata. The same chunk reuses its number. | Every displayed citation number matches a returned source; repeated use of a chunk reuses its number. |
| Application boundary and terminal use | `src/rag_service.py` wraps the existing pipeline. `api.py` exposes chat, history, and reset endpoints. `main.py` uses the same service for terminal chat. | API and terminal answers use the same retrieval and answer path. |
| React UI | `frontend/src/App.jsx` handles API calls and state. Components in `frontend/src/components/` provide chat, history, reset confirmation, numbered sources, loading and error feedback, and responsive layout. | A user can ask, view an answer and matching sources, revisit visible history, reset, and see errors. `npm run build` passes. |

## Privacy and current limits
- Source files and the FAISS index remain on the local machine, but source text
  is sent to OpenAI for embeddings. Retrieved context, questions, and relevant
  conversation text are sent to OpenAI for answer generation, query rewriting,
  and summaries. Only use documents approved for that processing.
- Keep `.env`, new private files in `data/`, and generated indexes out of Git.
  Check previously tracked files separately before sharing the repository.
- Keep the API bound to `127.0.0.1` while authentication and document access
  controls are absent. The single-user history exists only in the Python process
  and is lost on API restart.
- The NLI support decision and its 0.75 entailment threshold are heuristics.
  Numbered citations improve traceability but do not prove factual correctness.
  Check representative supported, unsupported, and follow-up questions against
  real local documents before claiming live answer quality.
- The last live startup check encountered an OpenAI connection error while
  building the initial FAISS embeddings. Unit tests, lint, and the React build
  passed after the citation change, but a live end-to-end answer remains to be
  verified once provider connectivity works.
