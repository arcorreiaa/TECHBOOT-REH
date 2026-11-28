import re
from dataclasses import dataclass
from typing import Dict, List, Optional

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from rag.knowledge import build_rag_documents, load_corredores


@dataclass
class RetrievalHit:
    doc_id: str
    text: str
    score: float
    tma: str


class RehRetriever:
    def __init__(self) -> None:
        self._docs = build_rag_documents()
        self._corredores = {c["id"]: c for c in load_corredores()}
        texts = [d["text"] for d in self._docs]
        self._vectorizer = TfidfVectorizer(
            lowercase=True,
            strip_accents="unicode",
            ngram_range=(1, 2),
            min_df=1,
        )
        self._matrix = self._vectorizer.fit_transform(texts)

    def semantic_search(self, query: str, top_k: int = 3) -> List[RetrievalHit]:
        q = self._vectorizer.transform([query])
        scores = cosine_similarity(q, self._matrix).flatten()
        order = np.argsort(scores)[::-1][:top_k]
        hits: List[RetrievalHit] = []
        for idx in order:
            d = self._docs[int(idx)]
            hits.append(
                RetrievalHit(
                    doc_id=d["id"],
                    text=d["text"],
                    score=float(scores[int(idx)]),
                    tma=d["tma"],
                )
            )
        return hits

    def match_corridor_by_alias(self, text: str) -> Optional[Dict]:
        t = text.lower()
        for c in load_corredores():
            if c["id"].lower() in t:
                return c
            if c["nome_curto"].lower() in t:
                return c
            for alias in c.get("aliases", []):
                if alias in t:
                    return c
        return None

    def detect_tma(self, text: str) -> Optional[str]:
        t = text.lower()
        if any(k in t for k in ["sbsp", "congonhas", "são paulo", "sao paulo", "tma sp", "sp "]):
            return "SBSP"
        if any(k in t for k in ["sbrj", "santos dumont", "rio", "tma rj", "guanabara"]):
            return "SBRJ"
        if any(k in t for k in ["recife", "guararapes", "sbrf", "pernambuco"]):
            return "SBRF"
        m = re.search(r"\bsbsp\w*\b", t)
        if m and m.group(0).lower().startswith("sbsp"):
            return "SBSP"
        m = re.search(r"\b(sbrj|sbgr)\b", t)
        if m:
            return m.group(1).upper()
        return None

    def get_corridor_by_id(self, corridor_id: str) -> Optional[Dict]:
        return self._corredores.get(corridor_id)

    def context_block(self, hits: List[RetrievalHit]) -> str:
        if not hits:
            return "(Nenhum trecho recuperado da base REH.)"
        return "\n---\n".join(f"[{h.doc_id} score={h.score:.2f}]\n{h.text}" for h in hits)