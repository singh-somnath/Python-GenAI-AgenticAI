"""Retrieve short answer context from keyword and vector search results.

The four stages run in this order:
1. retrieve_context gets FAISS and BM25 candidate chunks.
2. fuse_and_rerank combines candidates that have the same chunk ID.
3. rerank_with_cross_encoder scores every candidate against the query.
4. select_relevant_sentences keeps up to three sentences from each of
   the top five chunks while copying their source metadata.

Fusion orders the candidates before reranking. The cross encoder scores all
of them, so its scores normally decide which chunks reach the final top five.
"""

from sentence_transformers import cross_encoder
import spacy
from src.retriever_bm25 import tokenize_query
import numpy as np
from collections import defaultdict
from rank_bm25 import BM25Okapi
from langchain_core.vectorstores import VectorStoreRetriever
from langchain_core.documents import Document

# Reuse these models across queries instead of loading them each time.
model = cross_encoder.CrossEncoder(
    model_name_or_path="cross-encoder/ms-marco-MiniLM-L-6-v2",
    device="cpu"
)
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    # Sentence splitting still works when the optional spaCy model is absent.
    nlp = spacy.blank("en")
    nlp.add_pipe("sentencizer")

def select_relevant_sentences(query:str, docs:list[Document]):
    """Shorten selected Documents to their three most relevant sentences.

    The returned Documents keep the input metadata. Selected sentences are
    restored to their original order so the shortened text remains readable.
    """
    try:
        distilarDocs : list[Document] =[]
        
        for doc in docs:
            
            content = doc.page_content
                 
            corpus = nlp(content)
            sentences = [sentence.text for sentence in list(corpus.sents) if sentence.text.strip()]

            pairs = [(query,sentence) for sentence in sentences]

            scores = model.predict(pairs,batch_size=32)

            ranked = sorted(
                [(index,sentence,score) for index,(sentence,score) in enumerate(zip(sentences,scores))],
                key = lambda x : x[2],
                reverse= True 
            )[:3]

            # Restore document order after choosing the strongest sentences.
            sortedRanked = sorted(
                ranked,
                key = lambda x: x[0],
                reverse= False
            )

            compressedContent = "\n".join([sentence for _,sentence,_ in sortedRanked])

            distilatedDoc = Document(
                page_content=compressedContent,
                metadata = doc.metadata.copy()
            )
            distilarDocs.append(distilatedDoc)

        
        return distilarDocs
    except Exception as e:
        raise e

def rerank_with_cross_encoder(query:str, docs:list[tuple[Document, float]]):
    """Score fused (Document, RRF score) pairs against the query.

    The cross encoder sets the final order; the RRF score is not added to its
    score. Pass the top five Documents to sentence selection and return them.
    """
    if not docs:
        return []
    pairs =[(query,doc.page_content) for doc,_ in docs]

    scores = model.predict(pairs, batch_size=32)

    # Each item stays paired with its fusion score while model scores sort it.
    ranked = sorted(
        zip(docs,scores),
        key = lambda x : x[1],
        reverse= True 
    )   

    top_docs = []
    for (doc, _), score in ranked[:5]:
        # Keep the score for later relevance checks without changing the order.
        doc.metadata["rerank_score"] = float(score)
        top_docs.append(doc)
    return select_relevant_sentences(query, top_docs)
    
def fuse_and_rerank(query,result_list,k=60):
    """Merge ranked FAISS and BM25 lists by chunk ID, then rerank them.

    Each list is already ordered by its retriever. A chunk gets 1/(k + rank)
    from each list where it appears. All unique chunks go to the cross encoder.
    """
    scores=defaultdict(float)
    docs = {}

    for result in result_list:
        for rank,doc in enumerate(result,start=1):
            currentDocID = doc.metadata["chunkID"]

            # A chunk ranked highly by either retriever receives more weight.
            scores[currentDocID] += 1/(k+rank)
            docs[currentDocID] = doc
  

    ranked =  sorted(
        scores.items(),
        key = lambda x : x[1],
        reverse=True
    )

    rankedDocs = [(docs[docid],score) for docid,score in ranked]    

    return rerank_with_cross_encoder(query,rankedDocs)
    
def retrieve_context(query:str,bm25Reteriever:BM25Okapi,vectorReteriver:VectorStoreRetriever,documents:list[Document]):
    """Return up to five shortened Documents for a user's query.

    Search FAISS and take up to ten nonzero BM25 matches from documents. The
    documents list must match the order used when building the BM25 index.
    Send both ranked lists through fusion, reranking, and sentence selection.
    """
  

    vDocs = vectorReteriver.invoke(query)
   
    queryBM25 = tokenize_query(query)
    bm25Scores = bm25Reteriever.get_scores(queryBM25)


    # BM25 scores follow the same document order used to build its index.
    bestDOCIDX = [
        index for index in np.argsort(bm25Scores)[::-1]
        if bm25Scores[index] != 0
    ][:10]

    resultBM25=[]

   
    for id in bestDOCIDX:
        doc = documents[id]
        doc.metadata["scoreBM25"] = bm25Scores[id]
      
        resultBM25.append(doc)
 

    multiReterieverResults =[vDocs,resultBM25]

    return fuse_and_rerank(query,multiReterieverResults)
