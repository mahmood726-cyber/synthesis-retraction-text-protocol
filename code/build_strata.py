"""Attach Retraction Watch metadata (publisher, first retraction date, reason group) to the fixed list.
Metadata only: no article file is read. Author, institution and title columns are never kept."""
import csv, datetime, io, pathlib
from common import RW_CSV, fetch

ROOT = pathlib.Path(__file__).resolve().parent.parent
CUTOFF = datetime.date(2023, 12, 18)  # "recent" = retracted within 3 years before 2026-12-17
INTEGRITY = ("Paper Mill", "Compromised Peer Review", "Fake Peer Review", "Falsification", "Misconduct",
             "Plagiarism", "Duplication", "Manipulation", "Euphemisms for", "Computer-Aided", "Rogue Editor",
             "Forged Authorship", "Fabrication", "Sabotage")


def reason_group(reasons):
    r = [x.strip().lstrip("+") for x in reasons.split(";") if x.strip()]
    if any(x.startswith(INTEGRITY) for x in r):
        return "integrity"
    if any(x.startswith("Error") for x in r):
        return "error"
    return "other"


def parse_date(s):
    try:
        return datetime.datetime.strptime(s.strip().split(" ")[0], "%m/%d/%Y").date()
    except ValueError:
        return None


def load_rw(text):
    rw = {}
    for r in csv.DictReader(io.StringIO(text)):
        if r["RetractionNature"].strip() != "Retraction":
            continue
        p = r["OriginalPaperPubMedID"].strip()
        if not p.isdigit() or int(p) <= 0:
            continue
        d = parse_date(r["RetractionDate"])
        rec = rw.setdefault(p, dict(date=d, publisher=r["Publisher"].strip(), reasons=set()))
        if d and (rec["date"] is None or d < rec["date"]):
            rec["date"], rec["publisher"] = d, r["Publisher"].strip()
        rec["reasons"].update(x.strip() for x in r["Reason"].split(";") if x.strip())
    return rw


def main():
    rw = load_rw(fetch(RW_CSV).decode("utf-8", "replace"))
    with open(ROOT / "data" / "sample71.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    with open(ROOT / "data" / "strata.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["arm", "pmid", "pmcid", "rw_match", "publisher", "publisher_group", "retraction_date", "recent", "reason_group"])
        for r in rows:
            m = rw.get(r["pmid"])
            if not m:
                w.writerow([r["arm"], r["pmid"], r["pmcid"], 0, "", "unmatched", "", "", ""])
                continue
            d = m["date"]
            w.writerow([r["arm"], r["pmid"], r["pmcid"], 1, m["publisher"],
                        "Hindawi" if m["publisher"] == "Hindawi" else "other", d.isoformat() if d else "",
                        (1 if d >= CUTOFF else 0) if d else "", reason_group(";".join(m["reasons"]))])


if __name__ == "__main__":
    main()
