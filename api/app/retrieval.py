"""Retrieval over the local knowledge base (BM25 with citation tracking).

This is a lexical ranker, not a neural embedding store. BM25 is implemented
directly so the ranking is inspectable and reproducible, and every hit carries
the document, page and chunk it came from. The production design swaps this for
Azure AI Search with hybrid semantic + vector ranking behind the same
`search()` contract (see docs/ARCHITECTURE.md), which is why the interface is
kept narrow.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence

_TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9\-\./]*", re.IGNORECASE)

STOPWORDS = set(
    """a an and are as at be by for from has have how i in into is it its of on or that the
    their there these this to was were what when where which who why will with within would you
    your can could should do does did not no if then than so such about above after again all
    also any because been before being below between both but each few more most other over same
    some only own too very s t just don now""".split()
)

# Domain synonyms used to widen recall for engineering vocabulary. Expansion is
# one-way (query term -> extra index terms) and every expansion is recorded in
# the response so a hit can be explained.
SYNONYMS: Dict[str, Sequence[str]] = {
    "deflection": ("displacement", "sag", "deformation"),
    "displacement": ("deflection", "deformation"),
    "stress": ("sigma", "pressure"),
    "sigma": ("stress",),
    "torque": ("moment", "torsion"),
    "torsion": ("torque", "twist"),
    "pressure": ("stress", "head"),
    "headloss": ("friction", "darcy"),
    "friction": ("headloss", "roughness"),
    "pump": ("head", "flow", "efficiency"),
    "concrete": ("aci", "cement", "reinforcement"),
    "steel": ("rebar", "astm", "section"),
    "rebar": ("steel", "reinforcement"),
    "thermal": ("heat", "temperature"),
    "heat": ("thermal", "conduction", "convection"),
    "electrical": ("voltage", "current", "power"),
    "voltage": ("electrical", "potential"),
    "flow": ("discharge", "rate"),
    "discharge": ("flow",),
    "reynolds": ("laminar", "turbulent", "viscosity"),
    "buckling": ("column", "stability", "euler"),
    "vibration": ("frequency", "modal", "dynamic"),
    "load": ("force", "pressure"),
    "force": ("load", "newton"),
    "beam": ("span", "flexure", "bending"),
}


def stem(token: str) -> str:
    """Very light suffix folding so 'deflections' matches 'deflection'."""
    for suffix in ("ing", "ies", "es", "s", "ed"):
        if len(token) > 4 and token.endswith(suffix):
            base = token[: -len(suffix)]
            if suffix == "ies":
                return base + "y"
            return base
    return token


def tokenize(text: str, expand: bool = False) -> List[str]:
    raw = [t.lower().strip(".-/") for t in _TOKEN_RE.findall(text or "")]
    tokens = []
    for t in raw:
        if not t or t in STOPWORDS:
            continue
        tokens.append(stem(t))
    if expand:
        extra = []
        for t in list(tokens):
            for syn in SYNONYMS.get(t, ()):  # expansion terms are also stemmed
                s = stem(syn)
                if s not in tokens:
                    extra.append(s)
        tokens.extend(extra)
    return tokens


@dataclass
class Hit:
    chunk_id: str
    document_id: str
    document_title: str
    page: int
    ordinal: int
    text: str
    score: float
    matched_terms: List[str]


class BM25Index:
    """Okapi BM25 over a fixed corpus of chunks."""

    def __init__(self, chunks: Sequence[dict], k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.chunks = list(chunks)
        self._tokens: List[List[str]] = [tokenize(c["text"]) for c in self.chunks]
        self._len = [len(t) for t in self._tokens]
        self._avg_len = (sum(self._len) / len(self._len)) if self._len else 0.0
        self._df: Counter = Counter()
        for toks in self._tokens:
            for term in set(toks):
                self._df[term] += 1
        self._n = len(self.chunks)

    def _idf(self, term: str) -> float:
        df = self._df.get(term, 0)
        return math.log(1 + (self._n - df + 0.5) / (df + 0.5))

    def search(self, query: str, top_k: int = 5) -> List[Hit]:
        q_terms = tokenize(query, expand=True)
        if not q_terms or not self.chunks:
            return []
        q_unique = list(dict.fromkeys(q_terms))
        scored = []
        for idx, toks in enumerate(self._tokens):
            if not toks:
                continue
            tf = Counter(toks)
            score = 0.0
            matched = []
            norm = self.k1 * (1 - self.b + self.b * (self._len[idx] / self._avg_len if self._avg_len else 1))
            for term in q_unique:
                f = tf.get(term, 0)
                if not f:
                    continue
                matched.append(term)
                score += self._idf(term) * (f * (self.k1 + 1)) / (f + norm)
            if score <= 0:
                continue
            coverage = len(set(matched)) / len(q_unique)
            # Hybrid blend: BM25 reward plus a query-coverage reward, so a chunk
            # that contains every query concept outranks one that repeats a
            # single rare term.
            blended = score * (0.6 + 0.4 * coverage)
            scored.append((blended, coverage, idx, matched))
        scored.sort(key=lambda x: x[0], reverse=True)
        hits: List[Hit] = []
        for blended, _coverage, idx, matched in scored[:top_k]:
            c = self.chunks[idx]
            hits.append(
                Hit(
                    chunk_id=c["id"],
                    document_id=c["document_id"],
                    document_title=c.get("document_title", "Untitled"),
                    page=int(c.get("page", 1)),
                    ordinal=int(c.get("ordinal", 0)),
                    text=c["text"],
                    score=round(blended, 4),
                    matched_terms=sorted(set(matched))[:12],
                )
            )
        return hits


def confidence(query: str, hits: Sequence[Hit]) -> float:
    """Heuristic 0-1 retrieval confidence.

    Combines query-term coverage in the top hit with the gap between the first
    and second hit. It is a ranking signal, not a calibrated probability, and is
    labelled as such in the API response.
    """
    if not hits:
        return 0.0
    q = set(tokenize(query, expand=True))
    if not q:
        return 0.0
    top_terms = set(tokenize(hits[0].text))
    coverage = len(q & top_terms) / len(q)
    gap = 1.0
    if len(hits) > 1 and hits[0].score > 0:
        gap = max(0.0, min(1.0, (hits[0].score - hits[1].score) / hits[0].score + 0.5))
    score_component = min(1.0, hits[0].score / 12.0)
    value = 0.55 * coverage + 0.3 * score_component + 0.15 * gap
    return round(min(0.96, value), 3)


def snippet(text: str, query: str, width: int = 320) -> str:
    """Return a window of `text` around the first query term match."""
    terms = tokenize(query)
    low = text.lower()
    pos = -1
    for t in terms:
        pos = low.find(t)
        if pos >= 0:
            break
    if pos < 0:
        return text[:width].strip()
    start = max(0, pos - width // 3)
    return ("..." if start > 0 else "") + text[start : start + width].strip() + ("..." if start + width < len(text) else "")


def build_corpus(rows: Iterable[dict]) -> List[dict]:
    return [
        {
            "id": r["id"],
            "document_id": r["document_id"],
            "document_title": r.get("document_title", "Untitled"),
            "page": r.get("page", 1),
            "ordinal": r.get("ordinal", 0),
            "text": r.get("text", ""),
        }
        for r in rows
    ]
