"""Find passages by meaning using a locally saved FAISS vector index.

Chunks are embedded with the configured OpenAI model and saved under this
project's store directory. A fingerprint of the model, chunk text, and source
details is saved beside the index. get_faiss_retriever rebuilds the index
when that fingerprint changes; otherwise it loads the local saved index.

The returned retriever searches the configured number of vector matches for each query.
"""

from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings
import hashlib

from backend.settings import get_settings

settings = get_settings()
# An embedding turns text into numbers that can be compared by meaning.
# Keep the model name with the index so changing models triggers a rebuild.
apiKey = settings.openai_api_key.get_secret_value() if settings.openai_api_key else None
EMBEDDING_MODEL = settings.embedding_model
embeddingModel = OpenAIEmbeddings(model=EMBEDDING_MODEL, api_key=apiKey)

# Keep the index and its fingerprint at a fixed location in this project.
FAISS_STORE = settings.faiss_store
HASH_FILE = FAISS_STORE / "chunks.sha256"

def hash_chunks(chunks):
    """Make a fingerprint so the app can tell whether the indexed content changed."""
    # Include the model and source labels as well as text: all affect stored search results.
    digest = hashlib.sha256(EMBEDDING_MODEL.encode("utf-8"))
    for chunk in chunks:
        for value in (
            chunk.page_content,
            chunk.metadata.get("source", ""),
            chunk.metadata.get("file_hash", ""),
            chunk.metadata.get("chunkID", ""),
            chunk.metadata.get("page_number", ""),
        ):
            digest.update(str(value).encode("utf-8"))
            digest.update(b"\0")
    return digest.hexdigest()

def get_faiss_retriever(chunks):
    """Reuse the saved index when it matches, or embed and save the changed corpus."""
    if not chunks:
        raise ValueError("chunks required for FAISS")

    chunksHash = hash_chunks(chunks)
    savedHash = HASH_FILE.read_text(encoding="utf-8").strip() if HASH_FILE.is_file() else ""

    # Re-embedding can take time and call the embedding provider, so do it only after a change.
    # Write the fingerprint last; a failed save must not make an incomplete index look current.
    if savedHash != chunksHash:
         vDB = FAISS.from_documents(chunks, embeddingModel)
         vDB.save_local(str(FAISS_STORE))
         HASH_FILE.write_text(chunksHash, encoding="utf-8")
    else:
         # This index is loaded only from the configured local project folder.
         # FAISS uses serialized files here; only load an index you trust and created locally.
         vDB = FAISS.load_local(
              str(FAISS_STORE),
              embeddings=embeddingModel,
              allow_dangerous_deserialization=True
              )
        
    return vDB.as_retriever(search_kwargs={"k": settings.vector_candidate_count})
