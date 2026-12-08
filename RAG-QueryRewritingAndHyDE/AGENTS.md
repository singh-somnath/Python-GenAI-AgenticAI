# Project guidance

Keep changes small and follow the existing code style and pipeline. Do not add a new framework or redesign a stage for a focused change.
Keep module and function docstrings plus short comments for shared globals and non-obvious steps. Explain why a step exists without repeating each line of code.

## Document loading

- `src/loader.py` supports only `.txt` and `.pdf` files.
- `load_pdf_file` uses `PyPDFLoader` in page mode and returns its pages directly. Do not remove repeated headers, footers, or empty pages in this function.
- Keep the existing normalization, chunking, and metadata enrichment flow in `load_document_chunks`.

## Answer generation

- `src/llmResponse.py` keeps recent messages and an earlier conversation summary per session in memory.
- History is for resolving references and maintaining conversational continuity. Factual claims in answers must be supported by the current retrieved context.
- The current `main.py` passes the user's query to retrieval, then passes the retrieved text to `generate_answer`. Keep these stages consistent when changing either file.
- Show the answer and its claim-level source matches in `main.py`. Show unsupported claims instead of silently dropping them.
- `src/citationEngine.py` uses sentence-level NLI against the retrieved documents and reuses its models across calls.

## Retrieval

- `src/retriever_bm25.py` uses the same simple tokenizer for document chunks and queries. Strip punctuation around tokens while keeping technical terms such as `C++` and `C#` intact.
- Include only nonzero BM25 scores among the top ten BM25 results.
- `src/retriever_faiss.py` keeps its index under the project `store` directory. Rebuild it when the chunk fingerprint changes so FAISS and BM25 use the current documents.
- `src/hybrid_retriever.py` combines FAISS and BM25 results with reciprocal rank fusion, reranks them with the cross encoder, and selects relevant sentences from the top five chunks.
- Preserve each document's `metadata["source"]` as the original file source.
- Reuse the cross encoder and spaCy model across queries. Keep the top five reranked chunks without a zero-score cutoff.
- Pass `Document` objects to sentence selection; the reranker receives `(Document, score)` pairs.
