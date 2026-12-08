"""Run the interactive retrieval-augmented question-answering program.

Startup loads document chunks and builds the BM25 and FAISS retrievers. For
each question, hybrid retrieval selects context and the LLM writes an answer.
When context is available, the citation checker labels answer sentences with
supporting chunks or as unsupported. The loop ends when the user types ``exit``.

inspect_nli_model is a manual diagnostic helper; main does not call it.
"""

from dotenv import load_dotenv
# Load the API key before importing modules that create OpenAI clients.
load_dotenv()
from src.retriever_bm25 import build_bm25_index
from src.retriever_faiss import get_faiss_retriever
from src.loader import load_document_chunks
from src.hybrid_retriever import retrieve_context
from src.llmResponse import generate_answer
from src.citationEngine import check_answer_claims
from langchain_core.documents import Document
from sentence_transformers import CrossEncoder
import numpy as np
import re

def inspect_nli_model():
    """Manually inspect the NLI model's scores and label order on one example."""
    modelNLI = CrossEncoder(
        "cross-encoder/nli-MiniLM2-L6-H768",
        device="cpu"
    )
    text = """
    Page 7\napp.include_router(...) merges those routes into the live application — three separate, isolated\npieces assembled into one working API.\n\n3.3 Middleware & CORS\n• Middleware is code that runs on every request/response passing through the app — used for\nlogging, timing, adding custom headers, etc., via @app.middleware("http").\n• CORS (Cross-Origin Resource Sharing) is a browser security rule that blocks a webpage on one\ndomain from calling an API on a different domain, unless the API explicitly allows it.\n• FastAPI enables CORS using CORSMiddleware, configured with allow_origins, allow_methods,\nallow_headers, and allow_credentials.\n• CORS is a browser-enforced guardrail only — it doesn\'t stop direct server-to-server calls (e.g., via\ncurl/Postman), so it must always be paired with real authentication.\n\nfrom fastapi import FastAPI\nfrom fastapi.middleware.cors import CORSMiddleware\nimport time\n\napp = FastAPI()\n\napp.add_middleware(\nCORSMiddleware,\nallow_origins=["https://myapp.example.com"], # never "*" with credentials\nallow_credentials=True,\nallow_methods=["GET", "POST", "PUT", "DELETE"],\nallow_headers=["Authorization", "Content-Type"],\n)\n\n@app.middleware("http")\nasync def add_process_time_header(request, call_next):\nstart = time.perf_counter()\nresponse = await call_next(request)\nresponse.headers["X-Process-Time"] = str(time.perf_counter() - start)\nreturn response\nImportant: CORS is a browser-enforced guardrail, not server-side security. It stops malicious\nwebpages from reading your API\'s response in a victim\'s browser — it does NOT stop direct\ncalls via curl/Postman/server-to-server. Always pair it with real authentication (Part 4).\n\n• Middleware handles every HTTP request and response.\n• Register using @app.middleware("http").\n• request contains incoming request data.\n• call_next continues request processing.\n• Code before call_next handles the request.\n• Code after call_next handles the response.\n• return response sends the final response.
    """
    print(len(text))
    premise = text[:700]

    hypothesis = """
    CORS (Cross-Origin Resource Sharing) in FastAPI is managed using the CORSMiddleware.
    """

    scores = modelNLI.predict(
        [(premise, hypothesis)],
        convert_to_numpy=True
    )

    print("Scores:", scores)
    print("Labels:", modelNLI.model.config.id2label)
    print("Prediction:", modelNLI.model.config.id2label[np.argmax(scores[0])])

def main():
    """Build the retrievers once, then answer questions until the user exits."""
    try:
        #chunks = load_document_chunks()
        #vectorStore = getReteriever(chunks)
        #docs = vectorStore.invoke(query)
        #for doc in docs:
        #    print(doc)
        #inspect_nli_model()
        #return
        print("start")
        # BM25 and FAISS both use the same loaded document chunks.
        documents = load_document_chunks()
        print("1")
        bm25Reteriever = build_bm25_index(documents)
        print("2")
        vectorReteriver = get_faiss_retriever(documents)
        print("3")
        while True:
            print("--------------------------")
            print("--------------------------")
            inputQ =input("Enter your query [For stop enter exit] : ")

            if inputQ.lower() == "exit":
                break

           
            # Combine keyword and vector matches, then keep relevant sentences.
            distilDocs = retrieve_context(inputQ,bm25Reteriever,vectorReteriver,documents)
            
            # Use selected document text as the context for the answer model.
            contextDocs:list[str] =[]
            for doc in distilDocs:                
                contextDocs.append(doc.page_content)
                

            draftAnser = generate_answer(inputQ,contextDocs,"user-123")
            print(draftAnser)

            # Check each answer sentence against the retrieved documents.
            if contextDocs:
                citationResult, unsupportedResult = check_answer_claims(str(draftAnser), distilDocs)
                for claim in citationResult:
                    print(f'Claim {claim["claimID"]}: {claim["claim"]} [Source: {claim["chunkID"]}]')
                for claim in unsupportedResult:
                    print(f'Unsupported claim {claim["claimID"]}: {claim["claim"]}')
        
        print("------------End--------------")

    except Exception as e:
        print(e)
    


if __name__ == "__main__":
    main()
