"""Build the keyword search used alongside semantic search.

The same simple tokenizer lowercases document text and user queries, then
trims punctuation around each word. build_bm25_index stores tokens in the
input document order. hybrid_retriever uses that same order to map BM25
scores back to the original chunks.
"""

from rank_bm25 import BM25Okapi

from langchain_core.documents import Document

def tokenize(text: str) -> list[str]:
    """Turn text into comparable words while keeping terms such as C++ and C# intact."""
    tokens = []
    for word in text.lower().split():
        token = word.strip(".,!?;:()[]{}\"'")
        if token:
            tokens.append(token)
    return tokens


def tokenize_documents(documents:list[Document]):
    """Prepare the same word format for every passage before indexing it."""
    return [tokenize(doc.page_content) for doc in documents]
    

def build_bm25_index(documents:list[Document]):
    """Build a keyword index whose result positions match the original passages."""
    corpus = tokenize_documents(documents)
    return BM25Okapi(corpus)

def tokenize_query(query:str):
    """Use the document tokenizer so query words can match indexed words."""
    return tokenize(query)


