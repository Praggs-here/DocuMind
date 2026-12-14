import re


def resolve(question, previous, ids):
    """Return a lexical query and a scope that never expands the user's selection."""
    prev = previous.get("resolved", "")
    if re.search(r"\b(second|first) document\b", question, re.I):
        n = int("second" in question.lower())
        if len(ids) <= n or not prev:
            return "", ids
        return prev, [ids[n]]
    more = re.search(
        r"explain this|show more|which page mentions this|tell me more|^more information",
        question,
        re.I,
    )
    dependent = re.search(
        r"\b(its|their)\b|^what are the (limitations|advantages)\??$", question, re.I
    )
    if more or dependent:
        sources = {
            previous["hits"][p["source"] - 1]["doc"] for p in previous.get("parts", [])
        }
        if len(sources) > 1 or (sources and not sources.intersection(ids)):
            return "", ids
        if sources:
            ids = [i for i in ids if i in sources]
        if more:
            return prev, ids
        if not prev and len(ids) > 1 and re.search(r"\b(its|their)\b", question, re.I):
            return "", ids
    return question, ids
