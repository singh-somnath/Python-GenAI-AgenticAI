"""Check generated answer statements against retrieved document chunks."""

import re

import numpy as np
from langchain_core.documents import Document
from scipy.special import softmax
from sentence_transformers import cross_encoder

from backend.settings import get_settings

settings = get_settings()
# Load the NLI model once and reuse it for all answer checks.
modelNLI = cross_encoder.CrossEncoder(
    model_name_or_path=settings.nli_model,
    device=settings.model_device,
)


def _nli_label_indices() -> tuple[int, int]:
    """Find entailment and contradiction columns from the model's own labels."""
    model_config = getattr(getattr(modelNLI, "model", None), "config", None)
    id_to_label = getattr(model_config, "id2label", None)
    if not isinstance(id_to_label, dict):
        raise RuntimeError("The configured NLI model does not expose its label names.")

    labels = {
        int(index): re.sub(r"[^a-z]", "", str(label).lower())
        for index, label in id_to_label.items()
    }
    entailment_indices = [index for index, label in labels.items() if "entail" in label]
    contradiction_indices = [
        index for index, label in labels.items() if "contradict" in label
    ]
    if len(entailment_indices) != 1 or len(contradiction_indices) != 1:
        raise RuntimeError(
            f"Could not identify entailment and contradiction labels in NLI model: {labels}"
        )
    return entailment_indices[0], contradiction_indices[0]


ENTAILMENT_INDEX, CONTRADICTION_INDEX = _nli_label_indices()


def check_answer_claims(
    draft_claims: list[str], original_docs: list[Document]
) -> tuple[list[dict], list[dict]]:
    """Return supported statements with evidence and statements that lack support."""
    if not isinstance(draft_claims, list):
        raise TypeError("Answer draft must be a list of factual statements.")

    claims = []
    for claim in draft_claims:
        if not isinstance(claim, str) or not claim.strip():
            raise ValueError("Every answer statement must be a non-empty string.")
        claims.append(claim.strip())

    usable_docs = [doc for doc in original_docs if doc.page_content.strip()]
    if not claims or not usable_docs:
        return [], []

    supported = []
    unsupported = []

    for claim_id, claim in enumerate(claims, start=1):
        pairs = [
            (re.sub(r"\s+", " ", doc.page_content).strip(), claim)
            for doc in usable_docs
        ]
        scores = np.asarray(
            modelNLI.predict(
                pairs,
                batch_size=settings.inference_batch_size,
                convert_to_numpy=True,
            )
        )
        if scores.ndim != 2 or scores.shape[0] != len(usable_docs):
            raise ValueError("The NLI model returned an unexpected score shape.")

        probabilities = softmax(scores, axis=1)
        entailment_scores = probabilities[:, ENTAILMENT_INDEX]
        best_index = int(np.argmax(entailment_scores))
        best_entailment_score = float(entailment_scores[best_index])
        best_contradiction_score = float(
            probabilities[best_index, CONTRADICTION_INDEX]
        )

        if (
            best_entailment_score >= settings.citation_entailment_threshold
            and best_entailment_score > best_contradiction_score
        ):
            best_doc = usable_docs[best_index]
            supported.append(
                {
                    "claimID": claim_id,
                    "claim": claim,
                    "status": "supported",
                    "chunkID": best_doc.metadata.get("chunkID"),
                    "entailmentScore": best_entailment_score,
                    "contradictionScore": best_contradiction_score,
                    "document": best_doc,
                }
            )
        else:
            unsupported.append(
                {
                    "claimID": claim_id,
                    "claim": claim,
                    "status": "unsupported",
                    "entailmentScore": best_entailment_score,
                    "contradictionScore": best_contradiction_score,
                }
            )

    return supported, unsupported
