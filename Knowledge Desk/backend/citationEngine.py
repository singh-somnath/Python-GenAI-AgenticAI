"""Check answer sentences against retrieved chunks for citation support.

check_answer_claims treats each sentence of the draft answer as one claim.
The NLI cross encoder compares every claim with each retrieved Document and
selects the chunk with the highest entailment score. A score threshold marks
the claim as supported or unsupported.

The function returns separate supported and unsupported claim lists. main.py
prints those results alongside the generated answer.
"""

from sentence_transformers import cross_encoder
from langchain_core.documents import Document
import spacy
import numpy as np
from scipy.special import softmax
import re
from backend.settings import get_settings

settings = get_settings()
# Reuse the NLI and sentence-splitting models across answers.
modelNLI = cross_encoder.CrossEncoder(
            model_name_or_path=settings.nli_model,
            device=settings.model_device
        )
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    nlp = spacy.blank("en")
    nlp.add_pipe("sentencizer")

def check_answer_claims(draftAnswer:str,originalDocs : list[Document]):
    """Return supported and unsupported answer sentences with model scores."""
    if not originalDocs:
        return [], []

    try:
        doc = nlp(str(draftAnswer))

        # Treat each sentence as one claim for this simple citation check.
        claims = [s.text for s in list(doc.sents) if s.text.strip()]   
        citations=[]
        unsupported = []


        for claimID,claim in enumerate(claims,start=1):
            
            # NLI compares a document chunk (premise) with a claim (hypothesis).
            pairs =[(re.sub(r"\s+"," ",doc.page_content),claim) for doc in originalDocs]
           
            scores = modelNLI.predict(pairs,batch_size=settings.inference_batch_size, convert_to_numpy=True)
            
            probabilities = softmax(scores, axis=1)

            # This model's class order uses column 1 for entailment.
            entailment_scores = probabilities[:, 1]

            # Assign the claim to the chunk with the strongest entailment score.
            bestEntailmentIndex = np.argmax(entailment_scores)

            bestEntailmentScore = probabilities[bestEntailmentIndex][1]
            bestContradictionScore = probabilities[bestEntailmentIndex][0]

            # The threshold is a heuristic for deciding whether to cite a chunk.
            if bestEntailmentScore >= settings.citation_entailment_threshold and bestEntailmentScore > bestContradictionScore:
                bestDoc = originalDocs[bestEntailmentIndex]

                citations.append({
                    "claimID": claimID,
                    "claim": claim,
                    "status":"supported",
                    "chunkID": bestDoc.metadata["chunkID"],
                    "entailmentScore": float(bestEntailmentScore),
                    "contradictionScore" : float(bestContradictionScore),
                    "document": bestDoc
                })
            else:
                unsupported.append({
                    "claimID": claimID,
                    "claim": claim,
                    "status":"unsupported",
                    "entailmentScore": float(bestEntailmentScore),
                    "contradictionScore" : float(bestContradictionScore)
                })

        return citations,unsupported
    except Exception as e:
        raise e
