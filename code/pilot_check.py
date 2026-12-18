"""Re-run the new definitions on the 30 disclosed study-71 pilot records only (not part of the main sample)."""
import json, pathlib, sys
from common import S3, fetch
from run75 import latest_version
from signals75 import signals
from signals75b import visible2
ROOT = pathlib.Path(__file__).resolve().parent.parent
rows = json.loads((ROOT / "pilot" / "pilot71_rows.json").read_text(encoding="utf-8"))
res = []
for r in rows:
    ver = latest_version(fetch(S3 + "?list-type=2&delimiter=/&prefix=" + r["pmcid"] + ".", pause=0.1).decode())
    s = signals(fetch(S3 + f"{ver}/{ver}.xml", pause=0.1))
    d = fetch(S3 + f"{ver}/{ver}.xml", pause=0.1)
    res.append(dict(pmid=r["pmid"], any=s["any"], visible=s["visible"], mention=s["mention"], second=visible2(d), meta_only=s["meta_only"]))
(ROOT / "pilot" / "pilot75_flags.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
print(len(res), "visible", sum(x["visible"] for x in res), "mention", sum(x["mention"] for x in res),
      "second", sum(x["second"] for x in res), "meta_only", sum(x["meta_only"] for x in res))
