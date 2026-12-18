"""Main run for study 75. Refuses to start unless every file in PROTOCOL.sha256 is unchanged.
Records are processed in a fixed pseudo-random order (SHA-256 of 'study75-order:'+arm+pmid), so an
interrupted run is a random prefix of the list. Each file is read in memory and discarded; only flags are written."""
import csv, datetime, hashlib, json, pathlib, re
from common import S3, fetch, sha256_file
from signals75 import signals
from signals75b import visible2

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIELDS = ["arm", "pmid", "pmcid", "version", "retrieved", "xml_md5", "status", "is_retracted_json", "license",
          "root_type", "link", "article_type", "title", "subject", "front_notice", "body_notice", "pi_or_meta",
          "any", "visible", "meta_only", "mention", "txt_marker", "second_visible", "second_agrees"]
MARKER = re.compile(r"^(RETRACTED ARTICLE|Retraction in:|This article has been retracted)", re.I | re.M)


def verify_freeze():
    for line in (ROOT / "PROTOCOL.sha256").read_text(encoding="utf-8").split("\n"):
        if line.strip():
            h, rel = line.split()
            if sha256_file(ROOT / rel) != h:
                raise SystemExit("frozen file changed: " + rel)


def order_key(row):
    return hashlib.sha256(("study75-order:" + row["arm"] + row["pmid"]).encode()).hexdigest()


def latest_version(listing):
    v = re.findall(r"<Prefix>(PMC\d+\.(\d+))/</Prefix>", listing)
    return max(v, key=lambda x: int(x[1]))[0] if v else None


def one(row):
    out = dict(arm=row["arm"], pmid=row["pmid"], pmcid=row["pmcid"], retrieved=str(datetime.date.today()))
    if not row["pmcid"]:
        return dict(out, status="no_pmcid")
    ver = latest_version(fetch(S3 + "?list-type=2&delimiter=/&prefix=" + row["pmcid"] + ".", pause=0.1).decode())
    if not ver:
        return dict(out, status="not_in_cloud")
    meta = json.loads(fetch(S3 + f"metadata/{ver}.json", pause=0.1))
    out.update(version=ver, is_retracted_json=meta.get("is_retracted"), license=meta.get("license_code"))
    if not meta.get("is_pmc_openaccess"):
        return dict(out, status="not_open_access")
    data = fetch(S3 + f"{ver}/{ver}.xml", pause=0.1)
    if data is None:
        return dict(out, status="no_xml")
    s = signals(data)
    out.update({k: s[k] for k in FIELDS if k in s})
    out["second_visible"] = visible2(data)
    out["second_agrees"] = out["second_visible"] == s["visible"]
    txt = fetch(S3 + f"{ver}/{ver}.txt", pause=0.1)
    if txt is not None:
        out["txt_marker"] = bool(MARKER.search(txt.decode("utf-8", "replace")))
    out.update(status="ok", xml_md5=hashlib.md5(data).hexdigest())
    return out


def main():
    verify_freeze()
    out = ROOT / "results" / "flags.csv"
    out.parent.mkdir(exist_ok=True)
    done = set()
    if out.exists():  # error rows are dropped and tried again
        with open(out, encoding="utf-8") as f:
            kept = [r for r in csv.DictReader(f) if r["status"] and not r["status"].startswith("error:")]
        with open(out, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            w.writerows(kept)
        done = {(r["arm"], r["pmid"]) for r in kept}
    with open(ROOT / "data" / "sample71.csv", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if (r["arm"], r["pmid"]) not in done]
    rows.sort(key=order_key)
    with open(out, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if f.tell() == 0:
            w.writeheader()
        for i, row in enumerate(rows, 1):
            try:
                w.writerow(one(row))
            except Exception as e:
                w.writerow(dict(arm=row["arm"], pmid=row["pmid"], pmcid=row["pmcid"], status="error:" + type(e).__name__))
            if i % 100 == 0:
                f.flush()
                print(i, "of", len(rows), flush=True)


if __name__ == "__main__":
    main()
