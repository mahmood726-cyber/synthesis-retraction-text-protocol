"""List PMCIDs for the owner's 20-minute check (seed 75): 25 files with no visible statement, 10 with one,
and every file where the broad 'retract' mention is present but visible is false (up to 15). Identifiers only."""
import csv, pathlib, random
ROOT = pathlib.Path(__file__).resolve().parent.parent
rows = [r for r in csv.DictReader(open(ROOT / "results" / "flags.csv", encoding="utf-8")) if r["status"] == "ok" and r["arm"] == "A"]
rng = random.Random(75)
t = lambda x: str(x).lower() == "true"
none = [r for r in rows if not t(r["visible"])]
vis = [r for r in rows if t(r["visible"])]
odd = [r for r in none if t(r["mention"])]
pick = [("no_statement", r) for r in rng.sample(none, min(25, len(none)))] + [("statement", r) for r in rng.sample(vis, min(10, len(vis)))] \
    + [("mention_not_statement", r) for r in rng.sample(odd, min(15, len(odd)))]
with open(ROOT / "results" / "human_check.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["group", "pmcid", "pmid", "owner_sees_retraction_on_web_page", "owner_sees_statement_in_text"])
    for g, r in pick:
        w.writerow([g, r["pmcid"], r["pmid"], "", ""])
