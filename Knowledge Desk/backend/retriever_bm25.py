"""Build the BM25 keyword index used by hybrid retrieval.

The same simple tokenizer lowercases document text and user queries, then
trims punctuation around each word. build_bm25_index stores tokens in the
input document order. hybrid_retriever uses that same order to map BM25
scores back to the original chunks.
"""

from rank_bm25 import BM25Okapi

from langchain_core.documents import Document

def tokenize(text: str) -> list[str]:
    """Lowercase words and trim edge punctuation without breaking C++ or C#."""
    tokens = []
    for word in text.lower().split():
        token = word.strip(".,!?;:()[]{}\"'")
        if token:
            tokens.append(token)
    return tokens


def tokenize_documents(documents:list[Document]):
    """Turn each document chunk into a list of BM25 tokens."""
    return [tokenize(doc.page_content) for doc in documents]
    

def build_bm25_index(documents:list[Document]):
    """Build a BM25 index in the same order as the input documents."""
    corpus = tokenize_documents(documents)
    return BM25Okapi(corpus)

def tokenize_query(query:str):
    """Tokenize a query exactly as document chunks were tokenized."""
    return tokenize(query)


