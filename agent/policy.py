"""The policy lookup (the agent's RAG), as in the tutorial, with local embeddings.

Changes: the tutorial embeds with OpenAI; this uses a local model (fastembed, BAAI/bge-small-en-v1.5),
so no embedding key is needed. The FAQ is read from data/, and the index is built on the first
lookup (the model, about 70 MB, downloads into data/fastembed then).
"""

import re
from pathlib import Path

import numpy as np
from fastembed import TextEmbedding
from langchain_core.tools import tool

DATA = Path(__file__).resolve().parent.parent / "data"
docs = [
    {"page_content": txt}
    for txt in re.split(r"(?=\n##)", (DATA / "swiss_faq.md").read_text(encoding="utf-8"))
]


class VectorStoreRetriever:
    def __init__(self, docs: list, model: TextEmbedding):
        self._docs = docs
        self._model = model
        self._arr = np.array(list(model.embed([doc["page_content"] for doc in docs])))

    def query(self, query: str, k: int = 5) -> list[dict]:
        # Vectors are normalised, so "@" (a dot product) is the cosine similarity.
        scores = next(iter(self._model.query_embed(query))) @ self._arr.T
        top_k_idx = np.argpartition(scores, -k)[-k:]
        top_k_idx_sorted = top_k_idx[np.argsort(-scores[top_k_idx])]
        return [
            {**self._docs[idx], "similarity": scores[idx]} for idx in top_k_idx_sorted
        ]


_retriever: VectorStoreRetriever | None = None


@tool
def lookup_policy(query: str) -> str:
    """Consult the company policies to check whether certain options are permitted.
    Use this before making any flight changes performing other 'write' events."""
    global _retriever
    if _retriever is None:
        _retriever = VectorStoreRetriever(docs, TextEmbedding(cache_dir=str(DATA / "fastembed")))
    found = _retriever.query(query, k=2)
    return "\n\n".join([doc["page_content"] for doc in found])
