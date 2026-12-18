"""Primary implementation: retraction signals in one JATS file. Reference lists are never read."""
import re
import xml.etree.ElementTree as ET

XL = "{http://www.w3.org/1999/xlink}"
LINK = re.compile(r"retract|withdr", re.I)
TITLE = re.compile(
    r"^\W*(retracted|withdrawn)\b\s*(article|paper|publication|chapter)?\s*[:\]\[.\-\u2013\u2014]"
    r"|^\W*(retracted (article|paper|publication)|retraction( (notice|note|statement))?\s*:|retraction (notice|note)\b|withdrawal notice|withdrawn\W*$)"
    r"|[\(\[]\s*(retracted|withdrawn)[^\)\]]{0,40}[\)\]]\W*$", re.I)
SUBJECT = re.compile(r"\bretract(ed|ion)\b|\bwithdrawn\b|\bwithdrawal (of publication|notice)", re.I)
SENTENCE = re.compile(
    r"\b(this|the) (article|paper|publication|manuscript|chapter)('s)?"
    r"( has| have)?( been| was| is)?( now| since| subsequently)? (retracted|withdrawn)\b"
    r"|^\W*(retracted|withdrawn)( article| paper)?\W*$"
    r"|^\W*(retraction (notice|note|statement)|this retraction)\b", re.I)


def text(e):
    return " ".join("".join(e.itertext()).split())


def local(tag):
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def walk(e, skip=("ref-list", "sub-article", "response")):
    yield e
    for c in e:
        if local(c.tag) not in skip:
            yield from walk(c, skip)


def signals(data):
    root = ET.fromstring(data)
    for e in root.iter():
        e.tag = local(e.tag)
    front, body = root.find("front"), root.find("body")
    meta = front.find("article-meta") if front is not None else None
    s = dict(link=False, article_type=False, title=False, subject=False, front_notice=False,
             body_notice=False, pi_or_meta=False)
    s["article_type"] = bool(LINK.search(root.get("article-type", "")))
    for e in walk(root):
        if e.tag in ("related-article", "related-object"):
            if LINK.search(e.get("related-article-type", "") + " " + e.get("link-type", "") + " " + e.get(XL + "title", "")):
                s["link"] = True
        elif e.tag == "custom-meta":
            if LINK.search(text(e)):
                s["pi_or_meta"] = True
    if re.search(rb"<\?(?!xml )[\w\-]*\s*[^<>]{0,200}?(retract|withdrawn)[^<>]{0,200}?\?>", data, re.I):
        s["pi_or_meta"] = True
    abstract_hit = False
    if meta is not None:
        tg = meta.find("title-group")
        if tg is not None:
            s["title"] = any(TITLE.search(text(e)) for e in tg.iter() if e.tag.endswith("title"))
        cats = meta.find("article-categories")
        if cats is not None:
            s["subject"] = any(SUBJECT.search(text(e)) for e in cats.iter("subject"))
        abstract_hit = any(SENTENCE.search(text(p)) for a in meta.findall("abstract") for p in a.iter()
                           if p.tag in ("p", "title"))
    if front is not None:
        s["front_notice"] = any(
            SENTENCE.search(text(p)) for n in walk(front) if n.tag in ("notes", "fn", "boxed-text", "disclaimer", "abstract", "author-notes")
            for p in n.iter() if p.tag in ("p", "title"))
    if body is not None:
        s["body_notice"] = any(SENTENCE.search(text(p)) for p in walk(body) if p.tag in ("p", "title"))
    s["any"] = any(s.values())
    # What a title + abstract + body extraction would keep
    s["text_pipeline"] = s["title"] or abstract_hit or s["body_notice"]
    s["root_type"] = root.get("article-type", "")
    return s
