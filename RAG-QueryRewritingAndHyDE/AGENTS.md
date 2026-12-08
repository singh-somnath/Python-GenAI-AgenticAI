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