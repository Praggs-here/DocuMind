from time import perf_counter

from answers import answer, missing
from chunking import chunks
from database import rows
from ingestion import parse
from retrieval import Index
from seed_data import books, generate, unknown


def evaluate(c, cfg):
    data = []
    c.execute("delete from questions")
    for i, (name, raw) in enumerate(generate(), 1):
        for p, (ref, text) in enumerate(parse(raw, "pdf")[1], 1):
            question = books[name[:-4]][p - 1][3]
            c.execute("insert into questions values(?,?,?)", (question, name, p))
            for a, b, s in chunks(text, cfg):
                data.append(dict(doc=i, num=p, name=name, text=s, demo=True))
    for q in unknown:
        c.execute("insert into questions values(?,null,null)", (q,))
    idx = Index(data)
    out = []
    for method in ["BM25", "TF-IDF", "Combined"]:
        details = []
        ranks = []
        lat = []
        rejected = []
        times = []
        for x in rows(c, "select * from questions"):
            start = perf_counter()
            hits = idx.rank(x["question"], method, cfg.k, cfg.threshold)
            lat.append((perf_counter() - start) * 1000)
            a, _ = answer(x["question"], hits, cfg.length)
            times.append((perf_counter() - start) * 1000)
            rank = next(
                (
                    i
                    for i, h in enumerate(hits, 1)
                    if (h["name"], h["num"]) == (x["name"], x["page"])
                ),
                0,
            )
            if x["name"]:
                ranks.append(rank)
                ok = bool(rank)
            else:
                ok = a == missing
                rejected.append(ok)
            details.append(
                dict(
                    **x,
                    rank=rank,
                    ok=ok,
                    answer=a,
                    retrieved=[f"{h['name']} p.{h['num']}" for h in hits],
                )
            )
        rate = sum(bool(r) for r in ranks) / len(ranks)
        out.append(
            dict(
                method=method,
                k=cfg.k,
                precision=rate / cfg.k,
                recall=rate,
                hit=rate,
                mrr=sum(1 / r if r else 0 for r in ranks) / len(ranks),
                rejection=sum(rejected) / len(rejected),
                latency=round(sum(lat) / len(lat), 3),
                answer_ms=round(sum(times) / len(times), 3),
                extracted=sum(
                    1 for d in details if d["name"] and d["answer"] != missing
                ),
                success=sum(d["ok"] for d in details),
                failed=sum(not d["ok"] for d in details),
                details=details,
            )
        )
    return out
