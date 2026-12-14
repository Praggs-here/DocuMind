import re

from retrieval import tokens

missing = "I could not find sufficient relevant information in the selected documents to answer this question."


def sentences(r):
    s = r["text"]
    if r["demo"]:
        s = re.sub(r"^N O R T H S T A R.*?\n.*?\n\d{2}    .*?\n", "", s)
        s = s.partition("PROCEDURE")[0]
    for x in re.split(r"(?<=[.!?])\s+|\n(?=\s*(?:[-•#]|\d+\s{2,}))", s):
        x = x.strip()
        if x:
            yield x


def answer(question, hits, length):
    if not question:
        return "Please clarify the topic or select a specific document.", []
    if re.search(
        r"\b(predict|calculate|infer|speculate|recommend|prove|should i|differences|contradictions)\b",
        question,
        re.I,
    ):
        return (
            "The extractive engine cannot reliably perform that reasoning. Inspect the source passages or use Compare for side-by-side evidence.",
            [],
        )
    q = (
        set(tokens(question)) - {"requirement"}
        if len(tokens(question)) > 3
        else set(tokens(question))
    )
    candidates = []
    required = q.intersection(
        {
            "salary",
            "cost",
            "price",
            "budget",
            "deadline",
            "fee",
            "stipend",
            "percentage",
            "phone",
            "email",
        }
    )
    for i, r in enumerate(hits):
        lines = list(sentences(r))
        for j, s in enumerate(lines):
            t = set(tokens(s))
            common = q & t
            if not common:
                continue
            if len(common) < len(q) * 0.6 and j + 1 < len(lines) and len(common) >= 2:
                # Extend only to a contiguous source span, retaining punctuation and whitespace.
                start = r["text"].find(s)
                end = r["text"].find(lines[j + 1], start + len(s))
                if start >= 0 and end >= 0 and end - start - len(s) < 6:
                    span = r["text"][start : end + len(lines[j + 1])]
                    if len(q.intersection(tokens(span))) > len(common):
                        s = span
                        t = set(tokens(s))
                        common = q & t
            if (
                required
                and not required.intersection(t)
                and not ("cost" in required and re.search(r"[$£€₹]", s))
            ):
                continue
            if len(common) >= len(q) * 0.6:
                candidates.append(
                    (len(common) + len(common) / max(1, len(t)), -i, s, t)
                )
    picked = []
    seen = []
    best = max((i[0] for i in candidates), default=0)
    for score, neg, s, t in sorted(candidates, key=lambda x: -x[0]):
        if score < best * 0.79 or any(len(t & z) / len(t | z) > 0.78 for z in seen):
            continue
        picked.append(dict(text=s, source=1 - neg))
        seen.append(t)
        if len(picked) >= length:
            break
    return (
        "\n".join(x["text"] + " [" + str(x["source"]) + "]" for x in picked) or missing
    ), picked
