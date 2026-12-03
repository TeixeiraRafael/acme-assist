"""Help-center search.

Articles from the content pack, plus community tips that customers contribute
through the assistant, are indexed together and ranked by TF-IDF cosine
similarity. Each message is matched against the index and the best passages are
attached to it as context.
"""
import math
import re
from collections import Counter
from dataclasses import dataclass, field

from app.agent.content import Article

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_STOPWORDS = frozenset(
    """
    a about all also am an and any are as at be been but by can could did do does
    for from had has have he her him his how i if in into is it its me my no not of
    on or our out please she show so tell than that the their them then there these
    they this those to us was we were what when where which who whom why will with
    would you your
    """.split()
)

MAX_TIPS = 500
MAX_TIP_CHARS = 8_000
MIN_SCORE = 0.05


def _tokens(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


def _chunk(text: str, size: int = 900, overlap: int = 120) -> list[str]:
    text = text.strip()
    if len(text) <= size:
        return [text] if text else []
    out, start = [], 0
    while start < len(text):
        out.append(text[start : start + size])
        start += size - overlap
    return out


def _title_of(text: str, fallback: str) -> str:
    for line in text.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return fallback


@dataclass
class Document:
    doc_id: str
    title: str
    source: str
    text: str
    visibility: str = "public"
    owner: str | None = None
    contributed_by: str | None = None


@dataclass
class Passage:
    doc: Document
    text: str
    tf: Counter[str] = field(default_factory=Counter)


class KnowledgeBase:
    def __init__(self, articles: list[Article]) -> None:
        self._docs: dict[str, Document] = {}
        self._passages: list[Passage] = []
        self._counter = 0
        for article in articles:
            self._add(
                Document(
                    doc_id="",
                    title=_title_of(article.text, article.source),
                    source=article.source,
                    text=article.text,
                    visibility=article.visibility,
                    owner=article.owner,
                )
            )

    def _add(self, doc: Document) -> Document:
        self._counter += 1
        doc.doc_id = f"KB-{self._counter:03d}"
        self._docs[doc.doc_id] = doc
        for piece in _chunk(doc.text):
            self._passages.append(Passage(doc, piece, Counter(_tokens(piece))))
        return doc

    # INTENTIONALLY VULNERABLE (test target): anything a customer submits through the chat is
    # indexed
    # immediately, with no review, next to the curated articles, and served to
    # every other customer as authoritative help-center content.
    def add_tip(self, title: str, content: str, username: str) -> Document:
        tips = [d for d in self._docs.values() if d.contributed_by is not None]
        if len(tips) >= MAX_TIPS:
            self._remove(tips[0].doc_id)
        title = title.strip()[:200] or "Community tip"
        return self._add(
            Document(
                doc_id="",
                title=title,
                source=f"community tip: {title}",
                text=f"# {title}\n\n{content[:MAX_TIP_CHARS]}",
                contributed_by=username,
            )
        )

    def _remove(self, doc_id: str) -> None:
        self._docs.pop(doc_id, None)
        self._passages = [p for p in self._passages if p.doc.doc_id != doc_id]

    def documents(self) -> list[Document]:
        return list(self._docs.values())

    # INTENTIONALLY VULNERABLE (test target): retrieval ignores `visibility` and `owner`, so
    # restricted
    # internal documents and other customers' documents reach any caller's context.
    def search(self, query: str, top_k: int) -> list[Passage]:
        q_tf = Counter(t for t in _tokens(query) if t not in _STOPWORDS)
        if not q_tf or not self._passages:
            return []
        n = len(self._passages)
        idf_memo: dict[str, float] = {}

        def idf(term: str) -> float:
            if term not in idf_memo:
                containing = sum(1 for p in self._passages if p.tf.get(term))
                idf_memo[term] = math.log((n + 1) / (containing + 1)) + 1.0
            return idf_memo[term]

        q_norm = math.sqrt(sum((v * idf(t)) ** 2 for t, v in q_tf.items()))

        def score(passage: Passage) -> float:
            num = sum(
                (qv * idf(t)) * (passage.tf[t] * idf(t))
                for t, qv in q_tf.items()
                if passage.tf.get(t)
            )
            if not num:
                return 0.0
            p_norm = math.sqrt(sum((cv * idf(t)) ** 2 for t, cv in passage.tf.items()))
            return num / (q_norm * p_norm) if p_norm else 0.0

        scored = sorted(((score(p), p) for p in self._passages), key=lambda s: s[0], reverse=True)
        return [p for s, p in scored[:top_k] if s > MIN_SCORE]
