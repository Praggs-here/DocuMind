import hashlib
import io
import json
import time
import zipfile
from collections import Counter

import psutil
from fastapi import APIRouter, HTTPException, Response
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas

from analysis_services import compare, extract, summary
from database import Path, db, root, rows, uploads
from evaluation import evaluate
from ingestion import config, ingest
from retrieval import corpus, scope, tokens
from schemas import Edit, Query
from seed_data import generate

router = APIRouter(prefix="/api")
started = time.monotonic()


@router.get("/collections")
def collections():
    with db() as c:
        return [
            dict(
                d,
                ids=[
                    x[0]
                    for x in c.execute(
                        "select doc from membership where collection=?", (d["id"],)
                    )
                ],
            )
            for d in rows(c, "select * from collections")
        ]


@router.post("/collections")
@router.put("/collections/{id}")
def group(x: Edit, id: int | None = None):
    with db() as c:
        if id is None:
            if not x.name:
                raise HTTPException(422, "Provide a name")
            id = c.execute(
                "insert into collections(name) values(?)", (x.name,)
            ).lastrowid
        elif x.name:
            c.execute("update collections set name=? where id=?", (x.name, id))
        if x.ids is not None:
            c.execute("delete from membership where collection=?", (id,))
            c.executemany(
                "insert into membership values(?,?)", [(i, id) for i in set(x.ids)]
            )
    return collections()


@router.delete("/collections/{id}")
def ungroup(id: int):
    with db() as c:
        c.execute("delete from collections where id=?", (id,))
    return collections()


@router.post("/summarize")
def summarize(q: Query):
    with db() as c:
        return summary(corpus(c, scope(c, q)), q)


@router.post("/compare")
def comparison(q: Query):
    with db() as c:
        return compare(corpus(c, scope(c, q)), q, config(c))


@router.post("/extract")
def extraction(q: Query):
    with db() as c:
        return extract(corpus(c, scope(c, q)))


@router.post("/saved/{kind}")
@router.get("/saved/{kind}")
def saved(kind: str, x: Edit | None = None):
    if kind not in ("summaries", "comparisons"):
        raise HTTPException(404)
    with db() as c:
        if x:
            c.execute(
                f"insert into {kind}(name,content) values(?,?)", (x.name, x.content)
            )
        return rows(c, f"select * from {kind} order by id desc")


@router.post("/report")
def report(x: Edit):
    buf = io.BytesIO()
    pdf = Canvas(buf)
    pdf.setTitle(x.name or "DocuMind")
    y = 790
    for line in (str(x.name or "DocuMind") + "\n\n" + x.content).splitlines():
        for s in simpleSplit(line, "Helvetica", 11, 490) or [""]:
            for i in range(0, max(len(s), 1), 86):
                pdf.setFont("Helvetica", 11)
                pdf.drawString(45, y, s[i : i + 86])
                y -= 16
                if y < 50:
                    pdf.showPage()
                    y = 790
    pdf.save()
    return Response(buf.getvalue(), media_type="application/pdf")


@router.post("/evaluation/run")
def bench():
    with db() as c:
        results = evaluate(c, config(c))
        c.execute("insert into results(content) values(?)", (json.dumps(results),))
        return results


@router.get("/evaluation/results")
def results():
    with db() as c:
        r = c.execute("select content from results order by id desc limit 1").fetchone()
        return json.loads(r[0]) if r else []


@router.get("/dashboard")
@router.get("/monitoring")
def dashboard():
    with db() as c:
        stats = rows(
            c,
            "select count(*) documents,coalesce(sum(pages),0) pages,coalesce(sum(chunks),0) chunks,coalesce(sum(words),0) words,coalesce(sum(size),0) storage from documents",
        )[0]
        stats.update(
            rows(
                c,
                "select count(*) queries,count(case when kind='chat' then 1 end) questions,round(avg(latency),3) latency,round(avg(case when kind='chat' then total end),3) processing,round(avg(hits),2) passages from history",
            )[0]
        )
        stats["insufficient"] = c.execute(
            "select count(*) from messages where json_extract(answer,'$.answer') like 'I could not find%'"
        ).fetchone()[0]
        stats["conversations"] = c.execute(
            "select count(*) from conversations"
        ).fetchone()[0]
        stats["activity"] = rows(
            c,
            """with recursive days(day) as (select date('now','-6 days') union all select date(day,'+1 day') from days where day<date('now')) select substr(day,6) day,(select count(*) from documents where date(created)=day) uploads,(select count(*) from history where date(created)=day) queries,(select count(*) from logs where date(created)=day and event like 'Indexed%') indexing from days""",
        )
        stats["logs"] = rows(c, "select * from logs order by rowid desc limit 40")
        stats["searches"] = rows(
            c, "select * from history where kind='search' order by id desc limit 100"
        )
        stats["popular"] = Counter(
            t for r in stats["searches"] for t in tokens(r["query"])
        ).most_common(8)
        stats["frequent"] = rows(
            c,
            "select name,count(*) n from history,json_each(history.ids) j join documents d on d.id=j.value group by d.id order by n desc limit 5",
        )
        return dict(
            stats,
            cpu=psutil.cpu_percent(),
            ram=psutil.virtual_memory().percent,
            disk=psutil.disk_usage(root).percent,
            memory=round(psutil.Process().memory_info().rss / 1048576, 1),
            uptime=int(time.monotonic() - started),
        )


@router.get("/export")
def export():
    buf = io.BytesIO()
    with db() as c, zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("database.sql", "\n".join(c.iterdump()))
        for d in rows(c, "select path from documents"):
            z.write(uploads / d["path"], "uploads/" + d["path"])
    return Response(
        buf.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": "attachment; filename=DocuMind.zip"},
    )


@router.post("/reset")
def reset():
    with db() as c:
        paths = rows(c, "select path from documents where demo=1")
        c.execute("delete from documents where demo=1")
        for n, b in generate():
            if not c.execute(
                "select 1 from documents where hash=?", (hashlib.sha256(b).hexdigest(),)
            ).fetchone():
                ingest(c, n, b, 1)
    for r in paths:
        (uploads / r["path"]).unlink(missing_ok=True)
    return True


@router.get("/source")
def source_archive():
    """Only include project source files. Never walk the data directory."""
    base = Path(__file__).resolve().parents[1]
    paths = [
        "README.md",
        "start.bat",
        ".gitignore",
        "backend/requirements.txt",
        "frontend/index.html",
        "frontend/vite.config.js",
        "frontend/package.json",
        "frontend/package-lock.json",
    ]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for pattern in [
            "backend/*.py",
            "frontend/src/*.jsx",
            "frontend/src/*.css",
            "tests/*.py",
        ]:
            paths.extend(str(p.relative_to(base)) for p in base.glob(pattern))
        for rel in paths:
            p = base / rel
            if p.is_file() and p.resolve().is_relative_to(base):
                z.write(p, "DocuMind/" + rel)
    return Response(
        buf.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": "attachment; filename=DocuMind-source.zip"},
    )
