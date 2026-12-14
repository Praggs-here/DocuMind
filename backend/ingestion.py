from threading import RLock

from database import uploads

pdf_lock = RLock()
import hashlib
import io
import uuid
import zipfile

import docx
import pymupdf as pdf

from chunking import chunks
from schemas import Config


def config(c):
    r = c.execute("select value from settings where key='config'").fetchone()
    return Config.model_validate_json(r[0]) if r else Config()


def parse(raw, t):
    if t == "pdf":
        with pdf_lock, pdf.open(stream=raw, filetype="pdf") as f:
            if not f.is_pdf:
                raise ValueError("Invalid PDF")
            if f.needs_pass:
                raise ValueError("Password protected PDF. Upload an unlocked copy.")
            bookmarks={page:" · "+title for level,title,page in f.get_toc()}
            return f.metadata.get("title"), [
                (f"Page {p.number + 1}"+bookmarks.get(p.number+1,""), p.get_text()) for p in f
            ]
    if t == "docx":
        stream = io.BytesIO(raw)
        with zipfile.ZipFile(stream) as z:
            if sum(x.file_size for x in z.infolist()) > 150_000_000:
                raise ValueError("Expanded DOCX too large")
        f = docx.Document(stream)
        parts = []
        head = ""
        n = 0
        for el in f.iter_inner_content():
            n += 1
            if hasattr(el, "rows"):
                s = "\n".join(
                    " | ".join(cell.text for cell in r.cells) for r in el.rows
                )
            else:
                s = el.text
                if el.style and el.style.name.startswith("Heading"):
                    head = s
            if head and parts and parts[-1][0] == head:
                parts[-1][1] += "\n" + s
            else:
                parts.append([head or f"Block {n}", s])
        return f.core_properties.title, parts
    text = raw.decode("utf-8-sig")
    if "\0" in text:
        raise ValueError("Expected UTF-8 text")
    parts = []
    for n, s in enumerate(text.splitlines(True), 1):
        if (
            not parts
            or s.startswith("#")
            or not parts[-1][1].strip()
            or len(parts[-1][1]) > 12000
        ):
            parts.append([f"Line {n} " + (s.strip() if s.startswith("#") else ""), s])
        else:
            parts[-1][1] += s
    return "", parts


def ingest(c, name, raw, demo=0, id=None):
    cfg = config(c)
    t = name.split(".")[-1].lower()
    if t not in ["pdf", "docx", "md", "txt", "csv"]:
        raise ValueError("Unsupported format")
    if not raw:
        raise ValueError("Empty file")
    h = hashlib.sha256(raw).hexdigest()
    if not id and c.execute("select id from documents where hash=?", (h,)).fetchone():
        raise ValueError("Duplicate file")
    try:
        title, parts = parse(raw, t)
    except Exception as e:
        if isinstance(e, ValueError) and not isinstance(e, UnicodeError):
            raise
        raise ValueError("Unreadable or corrupt document")
    words = sum(len(s.split()) for _, s in parts)
    if not words:
        raise ValueError("No extractable text. Scans require OCR before upload.")
    blank = [str(i) for i, (_, s) in enumerate(parts, 1) if not s.strip()]
    status = "Indexed"
    if t == "pdf" and blank:
        status += " · No text on " + ", ".join(blank[:12]) + " (may need OCR)"
    path = uploads / (uuid.uuid4().hex + "." + t)
    if not id:
        id = c.execute(
            "insert into documents(name,original,title,path,hash,type,size,pages,words,characters,demo) values(?,?,?,?,?,?,?,?,?,?,?)",
            (
                name,
                name,
                title or name,
                path.name,
                h,
                t,
                len(raw),
                len(parts) if t == "pdf" else None,
                words,
                sum(len(s) for _, s in parts),
                demo,
            ),
        ).lastrowid
        path.write_bytes(raw)
    else:
        for table in ["pages", "chunks"]:
            c.execute(f"delete from {table} where doc=?", (id,))
    k = 0
    for num, (section, s) in enumerate(parts, 1):
        c.execute("insert into pages values(?,?,?,?)", (id, num, section, s))
        for a, b, text in chunks(s, cfg):
            k += 1
            ref = section
            if t in ("txt", "md", "csv"):
                start = int(section.split()[1]) + s[:a].count("\n")
                ref = f"Lines {start}-{start + text.count(chr(10))}"
            c.execute(
                "insert into chunks(doc,num,ref,text,start,end,position) values(?,?,?,?,?,?,?)",
                (id, num, ref, text, a, b, k),
            )
    c.execute("update documents set chunks=?,status=? where id=?", (k, status, id))
    c.execute("insert into logs(event) values(?)", ("Indexed " + name,))
    return id
