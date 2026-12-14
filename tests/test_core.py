import io
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
os.environ["DOCUMIND_DATA"] = tempfile.mkdtemp()
import docx
from fastapi.testclient import TestClient
from reportlab.pdfgen.canvas import Canvas

from main import app

client = TestClient(app)


def post(url, **x):
    r = client.post("/api/" + url, json=x)
    assert r.status_code == 200, r.text
    return r.json()


def get(url):
    return client.get("/api/" + url).json()


def test_core():
    f = io.BytesIO()
    c = Canvas(f)
    for n in range(105):
        c.drawString(
            40,
            500,
            "Amberjack registration costs $452." if n == 101 else "Chapter " + str(n),
        )
        c.showPage()
    c.save()
    w = docx.Document()
    w.add_heading("Shipping", 1)
    w.add_paragraph("Delivery is free.")
    w.add_table(1, 1).cell(0, 0).text = "Vermilion parcel arrives Tuesday."
    b = io.BytesIO()
    w.save(b)
    files = [
        ("files", ("../big.pdf", f.getvalue())),
        ("files", ("guide.docx", b.getvalue())),
    ]
    a, d, e, bad = client.post(
        "/api/documents/upload", files=files + files[:1] + [("files", ("x.exe", b"x"))]
    ).json()
    assert "Duplicate" in e["error"] and bad["error"]
    i = a["id"]
    url = "documents/" + str(i)
    assert get(url)["pages"] == 105
    assert get(url + "/chunks")[101]["num"] == 102
    assert "Amberjack" in get(url + "/pages/102")["text"]
    assert client.get("/api/" + url + "/preview?page=102").content.startswith(
        b"\x89PNG"
    )
    for m in ["Combined", "BM25", "TF-IDF"]:
        r = post(
            "chat", query="What does Amberjack registration cost?", method=m, ids=[i]
        )
        assert "$452" in r["answer"] and r["hits"][0]["num"] == 102
        assert get("conversations/" + str(r["chat"]))["messages"][0] == r
    assert post("chat", query="Amberjack registration", ids=[d["id"]])[
        "answer"
    ].startswith("I could")
    assert (
        post("chat", query="Vermilion parcel", ids=[d["id"]])["hits"][0]["ref"]
        == "Shipping"
    )
    assert not post("chat", query="Lunar chess championship")["hits"]
    post("index/rebuild")
    assert post("search", query="Amberjack")["hits"]
    client.delete("/api/" + url)
    assert not post("search", query="Amberjack")["hits"]


def test_memory_and_collections():
    group = post("collections", name="Interns", ids=[2])[0]
    q = post(
        "chat",
        query="What is the internship eligibility requirement?",
        collection=group["id"],
    )
    assert q["parts"] and all(h["doc"] == 2 for h in q["hits"])
    more = post("chat", query="Explain this further.", chat=q["chat"], ids=[2])
    assert "transcript" in more["answer"]
    assert post("chat", query="What is the internship salary?", ids=[2])[
        "answer"
    ].startswith("I could")
    assert not post("search", query="annual leave", collection=group["id"], exact=True)[
        "hits"
    ]
    assert post("chat", query="Which page mentions this?", ids=[1], chat=q["chat"])[
        "answer"
    ].startswith("Please")
    client.delete("/api/collections/" + str(group["id"]))
    assert get("documents/2")["id"] == 2


def test_validation():
    import pymupdf

    p = pymupdf.open()
    p.new_page()
    empty = p.tobytes()
    locked = p.tobytes(
        encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="test", owner_pw="owner"
    )
    bad = client.post(
        "/api/documents/upload",
        files=[("files", ("bad.pdf", s)) for s in (empty, locked, b"not a pdf")],
    ).json()
    assert (
        "OCR" in bad[0]["error"] and "Password" in bad[1]["error"] and bad[2]["error"]
    )
    cfg = get("settings")
    assert (
        client.put("/api/settings", json=dict(cfg, overlap=cfg["size"])).status_code
        == 422
    )
    assert (
        client.post("/api/search", json={"query": "test", "ids": []}).status_code == 422
    )
    assert get("health")["status"] == "online"


def test_chunk_modes_and_exports():
    import zipfile

    from chunking import chunks
    from schemas import Config

    text = "This is a long sentence about weather. Another sentence begins now.\n" * 80
    for mode in ["Sentence", "Paragraph", "Fixed"]:
        spans = list(chunks(text, Config(strategy=mode, size=60, overlap=10)))
        assert len(spans) > 1 and all(text[a:b] == s for a, b, s in spans)
        assert all(a[1] > b[0] for a, b in zip(spans, spans[1:]))
    assert client.post(
        "/api/report", json={"name": "Test", "content": "Report"}
    ).content.startswith(b"%PDF")
    with zipfile.ZipFile(io.BytesIO(client.get("/api/export").content)) as z:
        assert "database.sql" in z.namelist()
