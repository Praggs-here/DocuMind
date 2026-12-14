import json
import re

import numpy as np
from rank_bm25 import BM25Plus
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer

from database import rows

stop = ENGLISH_STOP_WORDS | set(
    "does did tell document documents mention mentions say available particular according explain show compare".split()
)


def tokens(s):
    return [
        w[:-1] if len(w) > 4 and w.endswith("s") and not w.endswith("ss") else w
        for w in re.findall(r"\w+", s.casefold())
        if w not in stop
    ]


def scope(c, q):
    return [
        d["id"]
        for d in rows(c, "select id,type from documents order by id")
        if (q.ids is None or d["id"] in q.ids)
        and (not q.type or q.type == d["type"])
        and (
            q.collection is None
            or c.execute(
                "select 1 from membership where collection=? and doc=?",
                (q.collection, d["id"]),
            ).fetchone()
        )
    ]


def corpus(c, ids):
    return rows(
        c,
        "select chunks.*,name,type,demo from chunks join documents on doc=documents.id where doc in (select value from json_each(?)) order by doc,position",
        json.dumps(ids),
    )


def norm(s):
    return " ".join(s.lower().split())


class Index:
    def __init__(self, data):
        self.data = data
        self.terms = [tokens(r["text"]) or ["_empty_"] for r in data]
        if data:
            self.bm = BM25Plus(self.terms, delta=0)
            self.vec = TfidfVectorizer(analyzer=lambda s: tokens(s) or ["_empty_"])
            self.mat = self.vec.fit_transform([r["text"] for r in data])

    def rank(self, query, method, k, threshold=0, exact=False):
        if not self.data:
            return []
        terms = tokens(query)
        if not terms and not exact:
            return []
        bm = self.bm.get_scores(terms) if method != "TF-IDF" else None
        tf = (self.mat @ self.vec.transform([query]).T).toarray().ravel()
        if method == "Combined":
            scores = np.zeros(len(tf))
            for s in [bm, tf]:
                for rank, i in enumerate(np.argsort(-s, kind="stable"), 1):
                    if s[i] > 0:
                        scores[i] += 1 / (60 + rank)
        else:
            scores = bm if method == "BM25" else tf
        seen = set()
        out = []
        for i in np.argsort(-scores, kind="stable"):
            r = self.data[i]
            key = norm(r["text"])
            if exact and norm(query) not in key:
                continue
            if (not exact and scores[i] <= 0) or tf[i] < threshold or key in seen:
                continue
            seen.add(key)
            out.append(dict(r, score=round(float(scores[i]), 6)))
            if len(out) == k:
                break
        return out


from threading import RLock

_lock = RLock()
_current = None


def index_for(c, ids):
    # A single bounded cache. Re-indexed chunks get new autoincrement IDs.
    global _current
    key = tuple(
        c.execute(
            "select documents.id,name,max(chunks.id) from documents join chunks on documents.id=doc where doc in (select value from json_each(?)) group by doc order by doc",
            (json.dumps(ids),),
        )
    )
    with _lock:
        if _current is None or key != _current[0]:
            _current = (key, Index(corpus(c, ids)))
        return _current[1]


def invalidate():
    global _current
    with _lock:
        _current = None
