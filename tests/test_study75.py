import csv, hashlib, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "code"))
import analyse75 as an, build_strata, common, run75
from signals75 import signals
from signals75b import visible2

ROOT = pathlib.Path(__file__).resolve().parent.parent


def doc(atype="research-article", title="A study", meta="", body="<p>Text.</p>", back=""):
    return (f'<article xmlns:xlink="http://www.w3.org/1999/xlink" article-type="{atype}"><front><article-meta>'
            f"<title-group><article-title>{title}</article-title></title-group>{meta}</article-meta></front>"
            f"<body>{body}</body><back>{back}</back></article>").encode()


LINK = '<related-article related-article-type="retraction-forward" xlink:title="retraction"><article-title>Retraction: A study</article-title></related-article>'


def test_metadata_only_file_is_not_visible():
    s = signals(doc(meta=LINK))
    assert s["link"] and s["meta_only"] and not s["visible"] and not visible2(doc(meta=LINK))


def test_title_inside_related_article_is_not_text():
    assert not signals(doc(meta=LINK))["mention"]


def test_visible_forms_agree_between_implementations():
    cases = [doc(title="RETRACTED: A study"), doc(title="A study (Retracted)"),
             doc(body="<p>This article has been retracted by the publisher.</p>"),
             doc(meta="<abstract><p>This paper has been withdrawn.</p></abstract>"),
             doc(meta='<author-notes><fn><p>This article was retracted.</p></fn></author-notes>')]
    for d in cases:
        assert signals(d)["visible"] and visible2(d)


def test_not_visible_forms():
    for d in (doc(), doc(body="<p>The retraction of the tongue was measured.</p>"),
              doc(body="<p>Smith et al. was retracted.</p>", back="<ref-list><ref>This article has been retracted</ref></ref-list>")):
        assert not signals(d)["visible"] and not visible2(d)


def test_mention_is_broad_and_ignores_references():
    assert signals(doc(body="<p>The earlier trial was retracted.</p>"))["mention"]
    assert not signals(doc(back="<ref-list><ref>retracted</ref></ref-list>"))["mention"]


def test_wilson_and_newcombe_reference_values():
    lo, hi = an.wilson(26, 30)
    assert abs(lo - 0.7032) < 5e-4 and abs(hi - 0.9469) < 5e-4
    lo, hi = an.newcombe(56, 70, 48, 80, an.Z95)  # Newcombe (1998) method 10 worked example: 0.0524 to 0.3339
    assert abs(lo - 0.0524) < 2e-3 and abs(hi - 0.3339) < 2e-3


def test_verdict_three_ways_and_boundaries():
    assert an.verdict(0.11, 0.2).startswith("difference beyond margin (first group higher")
    assert an.verdict(-0.3, -0.11).startswith("difference beyond margin (first group lower")
    assert an.verdict(-0.05, 0.05) == "equivalent within margin"
    assert an.verdict(-0.05, 0.12) == "inconclusive"
    assert an.verdict(0.10, 0.2) == "inconclusive"          # lower limit exactly at margin is not beyond it
    assert an.verdict(-0.10, 0.05) == "inconclusive"


def test_contrast_small_group_not_assessable_and_symmetric():
    assert an.contrast("x", [True] * 100, [False] * 1000)["verdict"].startswith("not assessable")
    c = an.contrast("x", [True] * 700 + [False] * 300, [True] * 300 + [False] * 700)
    assert c["verdict"].startswith("difference beyond margin (first group higher")
    c2 = an.contrast("x", [True] * 500 + [False] * 500, [True] * 500 + [False] * 500)
    assert c2["verdict"] == "equivalent within margin" and c2["sens"]["0.2"] == "equivalent within margin"


def test_critical_value_is_bonferroni_three():
    assert abs(an.ZC - 2.394) < 0.01


def test_reason_groups_and_dates():
    assert build_strata.reason_group("+Paper Mill;+Error in Data") == "integrity"
    assert build_strata.reason_group("Error in Data;Error in Methods") == "error"
    assert build_strata.reason_group("Investigation by Third Party") == "other"
    assert str(build_strata.parse_date("12/13/2023 0:00")) == "2023-12-13" and build_strata.parse_date("") is None


def test_strata_file_matches_frozen_counts():
    rows = list(csv.DictReader(open(ROOT / "data" / "strata.csv", encoding="utf-8")))
    A = [r for r in rows if r["arm"] == "A"]
    assert len(A) == 19170 and len({r["pmid"] for r in A}) == 19170
    pilot = set(__import__("json").load(open(ROOT / "pilot" / "pilot71_pmids.json")))
    assert not pilot & {r["pmid"] for r in rows}
    assert sum(r["publisher_group"] == "Hindawi" for r in A) > 0


def test_order_is_deterministic():
    r = [dict(arm="A", pmid=str(i)) for i in range(50)]
    assert sorted(r, key=run75.order_key) == sorted(r[::-1], key=run75.order_key)


def test_latest_version():
    assert run75.latest_version("<Prefix>PMC1.2/</Prefix><Prefix>PMC1.10/</Prefix>") == "PMC1.10"


def test_analyse_on_synthetic_flags():
    strata, flags = {}, {}
    def add(i, pub, recent, reason, visible):
        k = ("A", str(i))
        strata[k] = dict(publisher_group=pub, recent=recent, reason_group=reason, publisher="P", retraction_date="2024-01-01")
        flags[k] = dict(status="ok", visible=str(visible), meta_only=str(not visible), any="True", mention=str(visible),
                        txt_marker="True", second_agrees="True")
    for i in range(1500): add(i, "Hindawi", "0", "integrity", i % 10 == 0)
    for i in range(1500, 3000): add(i, "other", "1", "integrity", i % 2 == 0)
    for i in range(3000, 4500): add(i, "other", "0", "error", i % 2 == 0)
    res = an.analyse(flags, strata)
    assert res["overall"]["n"] == 4500 and res["C1_publisher"]["verdict"].startswith("difference beyond margin (first group higher")
    assert res["C2_time"]["n1"] == 1500 and res["C2_time"]["n2"] == 1500
    assert res["C3_reason"]["verdict"].startswith("not assessable") is False and res["C3_reason"]["n1"] == 1500


def test_signals71_unchanged_from_study71():
    src = ROOT.parent / "71-pmc-retraction-signal" / "code" / "signals.py"
    if src.exists():
        assert hashlib.sha256(src.read_bytes()).hexdigest() == hashlib.sha256((ROOT / "code" / "signals71.py").read_bytes()).hexdigest()
