import re


def chunks(text, cfg):
    spans = list(re.finditer(r"\S+", text))
    i = 0
    while i < len(spans):
        j = min(len(spans), i + cfg.size)
        if j < len(spans) and cfg.strategy != "Fixed":
            for p in range(j, i + max(cfg.overlap, cfg.size // 2), -1):
                if "\n" in text[spans[p - 1].end() : spans[p].start()] or (
                    cfg.strategy == "Sentence"
                    and spans[p - 1][0].endswith((".", "?", "!"))
                ):
                    j = p
                    break
        a, b = spans[i].start(), spans[j - 1].end()
        yield a, b, text[a:b]
        if j == len(spans):
            break
        i = j - cfg.overlap
