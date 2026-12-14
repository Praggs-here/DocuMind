import json
import re
import sqlite3
from pathlib import Path
from time import perf_counter

from fastapi import FastAPI, HTTPException, Response, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from answers import answer, sentences
from citations import persist
from database import db, init, rows, uploads
from ingestion import config, ingest, pdf, pdf_lock
from interfaces import AnswerProvider
from memory import resolve
from retrieval import corpus, index_for, invalidate, scope
from schemas import Config, Edit, Query
from seed_data import generate

answer_provider: AnswerProvider = answer
app = FastAPI(title="DocuMind")
init()
with db() as c:
    if not c.execute("select 1 from settings where key='seed'").fetchone():
        for n, b in generate():
            ingest(c, n, b, 1)
        c.execute("insert into settings values('seed','1')")


@app.exception_handler(sqlite3.IntegrityError)
async def conflict(request, exc):
    return JSONResponse({"detail": "Duplicate or invalid reference"}, 409)


def get(c, table, id):
    r = rows(c, f"select * from {table} where id=?", id)
    if not r:
        raise HTTPException(404, "Item no longer available")
    return r[0]


def docs(c):
    result = rows(c, "select * from documents order by id")
    for d in result:
        d["collections"] = [
            r[0]
            for r in c.execute(
                "select collection from membership where doc=?", (d["id"],)
            )
        ]
    return result


@app.get("/api/health")
def health():
    with db() as c:
        return {
            "status": "online",
            "chunks": c.execute("select count(*) from chunks").fetchone()[0],
        }


@app.get("/api/documents")
def documents():
    with db() as c:
        return docs(c)


@app.post("/api/documents/upload")
def upload(files: list[UploadFile]):
    out = []
    for f in files:
        name = Path((f.filename or "").replace("\\", "/")).name[:240]
        try:
            with db() as c:
                limit = config(c).max_mb * 1048576
                raw = f.file.read(limit + 1)
                if len(raw) > limit:
                    raise ValueError("File exceeds size limit")
                id = ingest(c, name, raw)
            out.append(dict(name=name, id=id))
        except (ValueError, sqlite3.IntegrityError) as e:
            out.append(dict(name=name, error=str(e)))
    return out


@app.get("/api/documents/{id}")
def document(id: int):
    with db() as c:
        return dict(
            get(c, "documents", id),
            outline=rows(
                c, "select num,section from pages where doc=? order by num", id
            ),
        )


@app.patch("/api/documents/{id}")
def update(id: int, x: Edit):
    with db() as c:
        get(c, "documents", id)
        c.execute(
            "update documents set name=coalesce(?,name),notes=coalesce(?,notes) where id=?",
            (x.name, x.notes, id),
        )
    return document(id)


def remove(c, id):
    d = get(c, "documents", id)
    c.execute("delete from documents where id=?", (id,))
    c.execute("insert into logs(event) values(?)", ("Deleted " + d["name"],))
    return uploads / d["path"]


@app.delete("/api/documents/{id}")
def delete(id: int):
    with db() as c:
        p = remove(c, id)
    invalidate()
    p.unlink(missing_ok=True)
    return health()


@app.post("/api/documents/{id}/reindex")
def reindex(id: int):
    with db() as c:
        d = get(c, "documents", id)
        ingest(c, d["original"], (uploads / d["path"]).read_bytes(), id=id)
    return health()


@app.post("/api/index/rebuild")
def rebuild():
    for d in documents():
        reindex(d["id"])
    return health()


@app.get("/api/documents/{id}/download")
def download(id: int):
    with db() as c:
        d = get(c, "documents", id)
    return FileResponse(
        uploads / d["path"],
        filename=d["original"],
        media_type="application/octet-stream",
    )


@app.get("/api/documents/{id}/chunks")
def inspect(id: int):
    with db() as c:
        return corpus(c, [id])


@app.get("/api/documents/{id}/pages/{page}")
def page_text(id: int, page: int):
    with db() as c:
        a = rows(c, "select * from pages where doc=? and num=?", id, page)
        if not a:
            raise HTTPException(404, "Unknown page")
        return a[0]


@app.get("/api/documents/{id}/preview")
def preview(id: int, page: int = 1):
    with db() as c:
        d = get(c, "documents", id)
    if not d["pages"]:
        return page_text(id, page)
    if not 1 <= page <= d["pages"]:
        raise HTTPException(404, "Unknown page")
    with pdf_lock, pdf.open(uploads / d["path"]) as f:
        p = f[page - 1]
        z = min(2, 1800 / max(p.rect.width, p.rect.height))
        return Response(
            p.get_pixmap(matrix=pdf.Matrix(z, z)).tobytes(), media_type="image/png"
        )


@app.get("/api/conversations")
def chats():
    with db() as c:
        return rows(
            c,
            "select *,2*(select count(*) from messages where chat=conversations.id) as count from conversations order by updated desc,id desc",
        )


@app.post("/api/conversations")
def create(x: Edit):
    with db() as c:
        id = c.execute(
            "insert into conversations(name,ids) values(?,?)",
            (x.name or "New chat", json.dumps(x.ids or [])),
        ).lastrowid
    return conversation(id)


@app.get("/api/conversations/{id}")
def conversation(id: int):
    with db() as c:
        a = get(c, "conversations", id)
        a["messages"] = [
            json.loads(m[0])
            for m in c.execute(
                "select answer from messages where chat=? order by id", (id,)
            )
        ]
        return a


@app.patch("/api/conversations/{id}")
def change(id: int, x: Edit):
    with db() as c:
        if x.clear:
            c.execute("delete from messages where chat=?", (id,))
        c.execute(
            "update conversations set name=coalesce(?,name),updated=current_timestamp where id=?",
            (x.name, id),
        )
    return conversation(id)


@app.delete("/api/conversations/{id}")
def forget(id: int):
    with db() as c:
        c.execute("delete from conversations where id=?", (id,))
    return chats()


@app.delete("/api/conversations")
def clear():
    with db() as c:
        c.execute("delete from conversations")
        c.execute("delete from history where kind='chat'")
    return []


@app.get("/api/settings")
def settings():
    with db() as c:
        return config(c)


@app.put("/api/settings")
def save(x: Config):
    with db() as c:
        c.execute(
            "insert or replace into settings values('config',?)", (x.model_dump_json(),)
        )
    return x


def run(q, kind):
    start = perf_counter()
    if not q.query.strip():
        raise HTTPException(422, "Enter a question")
    with db() as c:
        cfg = config(c)
        ids = scope(c, q)
        method = q.method or cfg.method
        if not ids:
            raise HTTPException(422, "Select at least one indexed document")
        prev = {"resolved": q.previous}
        if q.chat and kind == "chat" and cfg.history:
            get(c, "conversations", q.chat)
            last = c.execute(
                "select answer from messages where chat=? order by id desc limit 1",
                (q.chat,),
            ).fetchone()
            if last:
                prev = json.loads(last[0])
        query, selected = (
            resolve(q.query, prev, ids) if kind == "chat" else (q.query, ids)
        )
        hits = index_for(c, selected).rank(
            query, method, q.k or cfg.k, cfg.threshold, q.exact
        )
        if (
            kind == "chat"
            and query != q.query
            and prev.get("parts")
            and "second document" not in q.query.lower()
            and "first document" not in q.query.lower()
        ):
            previous_ids = [prev["hits"][p["source"] - 1]["id"] for p in prev["parts"]]
            hits.sort(key=lambda h: h["id"] not in previous_ids)
        latency = round(1000 * (perf_counter() - start), 3)
        a, parts = (
            answer_provider(query, hits, cfg.length) if kind == "chat" else ("", [])
        )
        if parts and re.search("show more|explain this|tell me more", q.query, re.I):
            r = hits[parts[0]["source"] - 1]
            evidence = list(sentences(r))
            if parts[0]["text"] in evidence:
                n = evidence.index(parts[0]["text"])
                parts = [
                    dict(text=t, source=parts[0]["source"])
                    for t in evidence[n : n + cfg.length]
                ]
                a = "\n".join(p["text"] + " [" + str(p["source"]) + "]" for p in parts)
        total = round(1000 * (perf_counter() - start), 3)
        result = dict(
            question=q.query,
            resolved=query,
            ids=selected,
            method=method,
            latency=latency,
            total=total,
            hits=hits,
            answer=a,
            parts=parts,
            chat=None,
        )
        if kind == "search" or cfg.history:
            c.execute(
                "insert into history(kind,query,ids,latency,total,hits) values(?,?,?,?,?,?)",
                (kind, q.query, json.dumps(selected), latency, total, len(hits)),
            )
        if kind == "chat" and cfg.history:
            chat = (
                q.chat
                or c.execute(
                    "insert into conversations(name) values(?)", (q.query[:70],)
                ).lastrowid
            )
            result["chat"] = chat
            c.execute(
                "update conversations set updated=current_timestamp,ids=?,collection=? where id=?",
                (json.dumps(ids), q.collection, chat),
            )
            persist(c, chat, result)
    return result


@app.post("/api/chat")
def ask(q: Query):
    return run(q, "chat")


@app.post("/api/search")
def search(q: Query):
    return run(q, "search")


from extras import router

app.include_router(router)
if Path("../frontend/dist").exists():
    app.mount("/", StaticFiles(directory="../frontend/dist", html=True))
