from test_core import get, post


def test_tools():
    r = post("summarize", ids=[1], sections=["1:2"])
    assert all(x["num"] == 2 and x["sentence"] in x["text"] for x in r["hits"])
    assert len(post("compare", ids=[1, 2], query="eligibility")["columns"]) == 2
    assert any(x["value"] == "$850" for x in post("extract", ids=[2]))
    assert len(post("evaluation/run")) == 3
    assert get("monitoring")["chunks"] >= 20


def test_benchmark_sources():
    for r in post("evaluation/run"):
        assert r["extracted"] == 20
        assert all(
            d["answer"].startswith("I could") for d in r["details"] if d["name"] is None
        )
    assert (
        "March 31"
        in post("chat", query="When do unused carryover days expire?", ids=[1])[
            "answer"
        ]
    )
