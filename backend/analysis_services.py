from collections import Counter

from fastapi import HTTPException
from sklearn.metrics.pairwise import cosine_similarity

from answers import sentences
from retrieval import *


def body(r):
    if r["demo"]:
        return "\n".join(r["text"].splitlines()[2:]).partition("PROCEDURE")[0]
    return r["text"]


def keywords(rs):
    return Counter(
        t for r in rs for t in tokens(body(r)) if len(t) > 2 and not t.isnumeric()
    )


def summary(data, q):
    pairs = []
    seen = set()
    for r in data:
        if q.sections and f"{r['doc']}:{r['num']}" not in q.sections:
            continue
        for s in sentences(r):
            if norm(s) not in seen and tokens(s):
                seen.add(norm(s))
                pairs.append((s, r))
    if not pairs:
        raise HTTPException(422, "No text in selection")
    mat = TfidfVectorizer(analyzer=tokens).fit_transform([s for s, r in pairs])
    order = np.argsort(-cosine_similarity(mat, np.asarray(mat.mean(axis=0))).ravel())
    return dict(
        keywords=list(
            dict(
                keywords(
                    [
                        r
                        for r in data
                        if not q.sections or f"{r['doc']}:{r['num']}" in q.sections
                    ]
                ).most_common(12)
            )
        ),
        hits=[
            dict(pairs[i][1], sentence=pairs[i][0]) for i in sorted(order[: q.length])
        ],
    )


def compare(data, q, cfg):
    groups = {
        i: [r for r in data if r["doc"] == i]
        for i in dict.fromkeys(r["doc"] for r in data)
    }
    if len(groups) < 2:
        raise HTTPException(422, "Select two or more documents")
    counts = [keywords(g) for g in groups.values()]
    common = set.intersection(*map(set, counts))
    texts = [" ".join(body(r) for r in g) for g in groups.values()]
    mat = TfidfVectorizer(analyzer=tokens).fit_transform(
        [s + " _empty_" for s in texts]
    )
    sims = cosine_similarity(mat).round(4).tolist()
    cols = []
    for i, g in enumerate(groups.values()):
        other = set().union(*(set(k) for j, k in enumerate(counts) if j != i))
        hits = (
            Index(g).rank(q.query, q.method or cfg.method, q.k or cfg.k, cfg.threshold)
            if q.query.strip()
            else g[:1]
        )
        cols.append(
            dict(
                doc=g[0]["doc"],
                name=g[0]["name"],
                unique=[w for w, n in counts[i].most_common() if w not in other][:12],
                hits=hits,
                similarity=sims[i],
            )
        )
    return dict(
        common=sorted(common, key=lambda w: (-sum(x[w] for x in counts), w))[:20],
        columns=cols,
    )


patterns = {
    "Email": r"[\w.+-]+@[\w.-]+\.\w+",
    "Phone": r"(?<!\w)\+?\d[\d ().-]{8,}\d",
    "URL": r"https?://[^\s]+(?<![.,])",
    "Date": r"\b(?:\d{1,4}[/-]\d{1,2}[/-]\d{1,4}|(?:January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}(?:,? \d{4})?)\b",
    "Money": r"(?:[$€£₹]|USD |EUR |INR )\s?\d[\d,.]*\d|[$€£₹]\d",
    "Percentage": r"\d+(?:\.\d+)?\s?%",
    "Reference": r"\b(?:[A-Z]{2,}-[\dA-Z-]*\d|Ref(?:erence)?[ #:]+[\w-]+)",
    "Heading": r"^(?:#{1,6} .+|\d{2}    .+|[A-Z][A-Z ]{4,})$",
}


def extract(data):
    out = []
    seen = set()

    def add(r, t, v):
        key = (r["doc"], r["num"], t, v)
        if key not in seen:
            seen.add(key)
            out.append(
                dict(
                    doc=r["doc"],
                    num=r["num"],
                    name=r["name"],
                    ref=r["ref"],
                    id=r["id"],
                    kind=t,
                    value=v,
                )
            )

    for r in data:
        if r["type"] == "docx" and not r["ref"].startswith("Block "):
            add(r, "Heading", r["ref"])
        for t, p in patterns.items():
            for m in re.finditer(p, r["text"], re.M):
                add(r, t, m[0])
        for w, n in keywords([r]).most_common(5):
            if n > 1:
                add(r, "Keyword", w)
    return out
