"""Study 75 exposure definitions. signals71.py is an unchanged copy of the study 71 detector.
visible  = a retraction/withdrawal statement in running text: title, abstract, front-matter notes, body.
meta_only = a metadata signal (link, article-type, subject, processing instruction, custom-meta) but not visible.
mention  = the word 'retract' anywhere in title, abstract, front notes or body (reference lists excluded); broad sensitivity.
Reference lists, sub-articles and responses are never searched."""
import re
import xml.etree.ElementTree as ET
from signals71 import signals as base, walk, text, local

MENTION = re.compile(r"retract", re.I)


def signals(data):
    s = base(data)
    s["visible"] = bool(s["title"] or s["text_pipeline"] or s["front_notice"])
    s["meta_only"] = bool(s["any"] and not s["visible"])
    root = ET.fromstring(data)
    for e in root.iter():
        e.tag = local(e.tag)
    parts = []
    front = root.find("front")
    if front is not None:
        meta = front.find("article-meta")
        tg = meta.find("title-group") if meta is not None else None
        if tg is not None:  # titles inside related-article are metadata about the notice, not this article's text
            parts.append(text(tg))
        parts += [text(e) for e in walk(front) if e.tag in ("abstract", "notes", "fn", "author-notes", "boxed-text")]
    body = root.find("body")
    if body is not None:
        parts.append(text(body))
    s["mention"] = bool(MENTION.search(" ".join(parts)))
    return s
