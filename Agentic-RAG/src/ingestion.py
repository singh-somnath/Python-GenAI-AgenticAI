import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings
from langchain_core.documents import Document
from typing import List



PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PDF_DIR = PROJECT_ROOT / "sample" / "data"
DEFAULT_FAISS_INDEX_DIR = PROJECT_ROOT / "faiss_index"


def pdfLoader(data_dir=os.fspath(DEFAULT_PDF_DIR), chunk_size=1000, chunk_overlap=300):
    """Load all pdfs and get chunks using recursivecharachter for all pdf document present in sample/data"""
    pdf_dir = Path(data_dir)
    if not pdf_dir.exists():
        raise FileNotFoundError(f"PDF directory does not exist: {pdf_dir}")

    pdf_paths = sorted(pdf_dir.glob("*.pdf"))
    if not pdf_paths:
        raise FileNotFoundError(f"No PDF files found in: {pdf_dir}")

    documents = []
    for pdf_path in pdf_paths:
        loader = PyPDFLoader(os.fspath(pdf_path))
        documents.extend(loader.load())

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    return text_splitter.split_documents(documents)


def createFAISSVectorDB(   
    chunks:List[Document],
    index_dir=os.fspath(DEFAULT_FAISS_INDEX_DIR)
):
    """get chunks return from pdfloader() and use it to create and upaate FAISS DB """
    load_dotenv()
    api_key = os.getenv("OPENAI_API_KEY")

    documents = chunks 
    if not documents:
        raise ValueError("No document chunks available to create the FAISS vector DB.")

    embedding_model = OpenAIEmbeddings(api_key=api_key)
    index_path = Path(index_dir)
    new_db = FAISS.from_documents(documents, embedding_model)

    if (index_path / "index.faiss").exists() and (index_path / "index.pkl").exists():
        vector_db = FAISS.load_local(
            os.fspath(index_path),            
            embedding_model,
            allow_dangerous_deserialization=True,
        )
        vector_db.merge_from(new_db)
    else:
        vector_db = new_db

    vector_db.save_local(os.fspath(index_path))
    return vector_db


if __name__ == "__main__":
    print("Loading -> Chunking -> Embedding -> Vector DB")
    chunks = pdfLoader()
    retriever = createFAISSVectorDB(chunks=chunks).as_retriever(search_kwargs={"k": 5})
    documents = retriever.invoke("No of leaves in Maternity leave")
    for doc in documents:
        print(doc.metadata)
        print(doc.page_content)
        print("____________________________________________________")
   

