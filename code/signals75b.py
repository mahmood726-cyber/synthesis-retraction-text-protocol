"""Independent second implementation of `visible` (streaming, whole-block regex instead of per-paragraph).
Used only to cross-check signals75.py; disagreements are listed and read by hand."""
import io, re
import xml.etree.ElementTree as ET

STMT = re.compile(r"\b(this|the) (article|paper|publication|manuscript|chapter)\W{0,3}s?\s+(has |have )?(been |was |is )?(now |since |subsequently )?(retracted|withdrawn)\b", re.I)
WHOLE = re.compile(r"^\W*(retracted|withdrawn)( article| paper)?\W*$|^\W*(retraction (notice|note|statement)|this retraction)\b", re.I)
TITLE = re.compile(r"^\W*(retracted|withdrawn)\b\s*(article|paper|publication|chapter)?\s*[:\]\[.\-\u2013\u2014]|^\W*retracted (article|paper|publication)|^\W*retraction( (notice|note|statement))?\s*:|^\W*retraction (notice|note)\b|^\W*withdrawal notice|^\W*withdrawn\W*$|[\(\[]\s*(retracted|withdrawn)[^\)\]]{0,40}[\)\]]\W*$", re.I)
KEEP = {"abstract", "notes", "fn", "author-notes", "boxed-text", "body"}
SKIP = {"ref-list", "sub-article", "response"}


def visible2(data):
    stack, buf, hits = [], {}, False
    for ev, e in ET.iterparse(io.BytesIO(data), events=("start", "end")):
        name = e.tag.split("}")[-1]
        if ev == "start":
            stack.append(name)
            continue
        stack.pop()
        if SKIP & set(stack) or name in SKIP:
            continue
        if name == "article-title" and stack[-2:] == ["article-meta", "title-group"]:
            t = " ".join("".join(e.itertext()).split())
            hits = hits or bool(TITLE.search(t))
        elif name in ("p", "title") and KEEP & set(stack + [name]):
            t = " ".join("".join(e.itertext()).split())
            hits = hits or bool(STMT.search(t) or WHOLE.search(t))
    return hits
