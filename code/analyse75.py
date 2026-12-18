"""Study 75 analysis. Reads results/flags.csv and data/strata.csv; writes results/results.json and results.md.
Primary quantity U = share of analysed Arm A files with NO retraction statement in running text (visible == False).
Three pre-specified contrasts, each with its own three-way verdict at margin DELTA and a 1-0.05/3 interval."""
import csv, collections, json, math, pathlib
from statistics import NormalDist

ROOT = pathlib.Path(__file__).resolve().parent.parent
DELTA = 0.10          # margin in risk-difference units (10 percentage points)
ALPHA_PRIMARY = 0.05 / 3
MIN_GROUP = 600       # smallest group for which a contrast is assessed
OVERALL_HALFWIDTH = 0.02
Z95 = NormalDist().inv_cdf(0.975)
ZC = NormalDist().inv_cdf(1 - ALPHA_PRIMARY / 2)


def wilson(k, n, z=Z95):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def newcombe(k1, n1, k2, n2, z):
    """Newcombe hybrid-score interval for p1 - p2."""
    p1, p2 = k1 / n1, k2 / n2
    l1, u1 = wilson(k1, n1, z)
    l2, u2 = wilson(k2, n2, z)
    d = p1 - p2
    return (d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2), d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2))


def verdict(lo, hi, delta=DELTA):
    if lo > delta:
        return "difference beyond margin (first group higher)"
    if hi < -delta:
        return "difference beyond margin (first group lower)"
    if lo > -delta and hi < delta:
        return "equivalent within margin"
    return "inconclusive"


def contrast(name, g1, g2, delta=DELTA, z=ZC):
    k1, n1, k2, n2 = sum(g1), len(g1), sum(g2), len(g2)
    out = dict(name=name, n1=n1, k1=k1, n2=n2, k2=k2)
    if min(n1, n2) < MIN_GROUP:
        out["verdict"] = "not assessable (group smaller than %d)" % MIN_GROUP
        return out
    lo, hi = newcombe(k1, n1, k2, n2, z)
    out.update(u1=k1 / n1, u2=k2 / n2, rd=k1 / n1 - k2 / n2, lo=lo, hi=hi, verdict=verdict(lo, hi, delta),
               sens={str(d): verdict(*newcombe(k1, n1, k2, n2, z), d) for d in (0.05, 0.20)})
    return out


def b(x):
    return str(x).strip().lower() == "true"


def load():
    with open(ROOT / "results" / "flags.csv", encoding="utf-8") as f:
        flags = {(r["arm"], r["pmid"]): r for r in csv.DictReader(f)}
    with open(ROOT / "data" / "strata.csv", encoding="utf-8") as f:
        strata = {(r["arm"], r["pmid"]): r for r in csv.DictReader(f)}
    return flags, strata


def analyse(flags, strata):
    res = {}
    A = [(strata[k], r) for k, r in flags.items() if k[0] == "A" and k in strata]
    ok = [(s, r) for s, r in A if r["status"] == "ok"]
    res["arm_A_listed"] = sum(1 for k in strata if k[0] == "A")
    res["arm_A_processed"] = len(A)
    res["arm_A_status"] = dict(collections.Counter(r["status"] for _, r in A))
    U = [not b(r["visible"]) for _, r in ok]
    n, k = len(U), sum(U)
    lo, hi = wilson(k, n)
    res["overall"] = dict(n=n, k_no_statement=k, U=k / n if n else None, lo=lo, hi=hi,
                          precise_enough=bool(n and (hi - lo) / 2 <= OVERALL_HALFWIDTH))
    miss = len(A) - n
    res["overall_unretrieved_as_unmarked"] = dict(U=(k + miss) / len(A) if A else None, missing=miss)
    res["metadata_only"] = sum(1 for _, r in ok if b(r["meta_only"]))
    res["no_signal_at_all"] = sum(1 for _, r in ok if not b(r["any"]))
    res["no_mention_of_retract"] = sum(1 for _, r in ok if not b(r["mention"]))
    res["txt_file_no_marker"] = sum(1 for _, r in ok if not b(r["txt_marker"]))
    res["second_parser_disagree"] = sum(1 for _, r in ok if not b(r["second_agrees"]))
    mk = lambda f: [not b(r["visible"]) for s, r in ok if f(s)]
    res["C1_publisher"] = contrast("Hindawi vs other publishers (Retraction Watch matched)",
                                   mk(lambda s: s["publisher_group"] == "Hindawi"), mk(lambda s: s["publisher_group"] == "other"))
    res["C2_time"] = contrast("retracted within 3 y vs earlier (non-Hindawi)",
                              mk(lambda s: s["publisher_group"] == "other" and s["recent"] == "1"),
                              mk(lambda s: s["publisher_group"] == "other" and s["recent"] == "0"))
    res["C3_reason"] = contrast("integrity-type vs error-only reason (non-Hindawi)",
                                mk(lambda s: s["publisher_group"] == "other" and s["reason_group"] == "integrity"),
                                mk(lambda s: s["publisher_group"] == "other" and s["reason_group"] == "error"))
    by_year = collections.defaultdict(list)
    for s, r in ok:
        if s["retraction_date"]:
            by_year[s["retraction_date"][:4]].append(not b(r["visible"]))
    res["by_retraction_year"] = {y: [sum(v), len(v)] for y, v in sorted(by_year.items())}
    by_pub = collections.defaultdict(list)
    for s, r in ok:
        if s["publisher"]:
            by_pub[s["publisher"]].append(not b(r["visible"]))
    res["by_publisher_ge200"] = {p: [sum(v), len(v)] for p, v in sorted(by_pub.items(), key=lambda x: -len(x[1])) if len(v) >= 200}
    B = [(strata[k], r) for k, r in flags.items() if k[0] == "B" and k in strata and r["status"] == "ok"]
    kb = sum(not b(r["visible"]) for _, r in B)
    res["arm_B"] = dict(n=len(B), k=kb, U=kb / len(B) if B else None,
                        ci=wilson(kb, len(B)) if B else None)
    return res


def main():
    flags, strata = load()
    res = analyse(flags, strata)
    (ROOT / "results" / "results.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
