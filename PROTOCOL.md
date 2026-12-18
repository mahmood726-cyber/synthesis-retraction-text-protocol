# Study 75 protocol: how many retracted articles in the PMC open-access subset carry no statement of retraction in their text?

Status: frozen 2026-12-18 (hashes in PROTOCOL.sha256) before any main-sample article file was read. Not externally timestamped. Redesign of parked study 71, which is unchanged.

## Question
A reader, text-mining pipeline or language model that takes the title, abstract and body of a PMC open-access file may see no sign that the article was retracted if the signal sits only in metadata. Among retracted articles in the PMC open-access subset, what share has no statement of retraction in that running text, and does the share differ by publisher, time since retraction and reason?

## Why this is not a repeat of study 71
Study 71 asked whether the file carries any retraction signal; PMC marks nearly all retractions in metadata, so a near-null answer was expected. Study 75 asks about the text layer only and is organised around contrasts whose outcome is not known in advance (see decision rule).

## What was seen before freezing (disclosure)
- 30 pilot records from study 71 (PMIDs in pilot/pilot71_pmids.json) were read before study 71 was frozen. Re-run with the study 75 definitions (code/pilot_check.py, pilot/pilot75_flags.json): 26 of 30 had no statement in title, abstract, front-matter notes or body (4 had a title prefix or suffix); all 30 had a metadata link; 5 of 30 used the word "retract" anywhere in that text. All 30 were also marked in PMC's plain-text file (one of them was opened by hand to see how: a line "RETRACTED ARTICLE" under "ARTICLE INFORMATION"). These 30 are excluded from every analysis below. They were used to find a coding error (titles inside related-article elements counted as text), fixed before freezing, and for nothing else. They were not used to set any margin or threshold.
- The population list is the study 71 list (data/sample71.csv, identical hash). Main sample = 19,170 Arm A records (19,200 retracted open-access records minus the 30 pilot). Arm B has 474.
- Retraction Watch metadata for these PMIDs (publisher, first retraction date, reason) was joined before freezing (data/strata.csv). Counts per stratum were seen; no outcome was. Matched to Retraction Watch: 15,832 of 19,170 (82.6%); Hindawi 6,483; other publishers 9,349; unmatched 3,338. Among non-Hindawi: retracted within 3 years 4,694, earlier 4,655; integrity-type reason 5,773, error-only 828 (other 2,748).
- Retraction Watch retraction dates for Hindawi records are concentrated in 2023, so time since retraction and publisher overlap strongly. For that reason the time and reason contrasts are made inside the non-Hindawi group only.
- No main-sample XML or text file has been read.

## Prior work (searched 2026-12-18)
Searched: PubMed (four query strings combining retraction, full text, PMC, JATS/XML, text mining, language models; one hit on dental retractions, none on file content), OSF (titles containing "retract": first 50 of 117 projects and first 50 of 67 registrations read), web search. Europe PMC REST returned HTTP 503 and was not searched. Embase, Scopus and Google Scholar were not searched. No census of retraction statements inside PMC files was found. This is not proof that none exists.
Nearest items:
- PMC policy: retracted articles are marked and linked (https://pmc.ncbi.nlm.nih.gov/about/guidelines/).
- A software issue reports one parser ignoring the PMC retraction link (https://github.com/cyanheads/pubmed-mcp-server/issues/337); no census.
- A published dataset of citation contexts from the PMC open-access XML of 7,813 retracted papers (Illinois Data Bank IDB-8255619); retraction status there comes from PubMed metadata, and it does not measure statements in the files.
- OSF 2fvgq (audit of correction and retraction status in Crossref, OpenAlex, Europe PMC records), OSF grnv8 (Retraction Watch to Crossref and OpenAlex), OSF 2zcy7 (detection of retracted sources in retrieval corpora), OSF 97m5k (do AI assistants know which papers are retracted), OSF b6j2w (AI tools and retracted trials). All use records, registries or model behaviour, not the XML text.
- PMID 38880438: retraction flags missing across resources.

## Population
Arm A (primary): PubMed publication type "Retracted Publication" within PubMed's "pubmed pmc open access" filter on 2026-12-17, minus the 30 pilot records: 19,170. Every record stays in, including any that is itself a retraction notice (counted by root article-type in a sensitivity analysis).
Arm B (check on circularity): Retraction Watch retractions with a PMID that PubMed does not tag, with a PMCID (474); analysed if the file is in the open-access subset. Not part of the primary estimate or any contrast.

## Access and storage
PMC Cloud Service (pmc-oa-opendata, anonymous HTTPS), latest version of each article, sequential requests, default client, stop on HTTP 401 or 403 with no retry. Each file is read in memory and discarded; nothing but identifiers, version, MD5, licence code and derived flags (about 5 MB) is stored, so disk use is negligible. Retraction Watch is read in memory; author, institution and title columns are not stored. No names or e-mail addresses are stored. Records are processed in a fixed order (SHA-256 of "study75-order:"+arm+PMID) so that an interrupted run is a random prefix of the list; a partial run is analysed as is, and its size is reported. Estimated 5 to 6 hours for a full run.

## Definitions (fixed; code/signals75.py and code/signals71.py are authoritative)
- visible: a sentence stating that this article is retracted or withdrawn, or a retraction prefix or suffix in the article title, in the title, abstract, front-matter notes (notes, footnotes, author notes, boxed text) or body. Reference lists, sub-articles, responses, and titles of linked articles are never searched.
- meta_only: a metadata signal (related-article link, article-type, subject category, processing instruction, custom-meta) with visible false.
- mention (broad sensitivity): the word "retract" anywhere in the text above.
- U = share of analysed files with visible false.
- txt_marker: a marker line in PMC's plain-text rendition (secondary exposure).
The statement rules were written for study 71 before its main sample was read, and one change was made after the pilot here (above).

## Primary estimand and decision rule
There is no verdict on the level of U: it is reported with a 95% Wilson interval and counts, as a description of one date. A precision requirement applies: half-width of that interval at most 2 percentage points (met with 19,170 records, not met only if a run stops very early).
The verdicts are three pre-specified contrasts in U, each a risk difference with a Newcombe hybrid-score interval at level 1 - 0.05/3 (98.33%), and a three-way rule at a margin of 10 percentage points:
- difference beyond margin: interval entirely above +10 points or entirely below -10 points;
- equivalent within margin: interval entirely inside (-10, +10);
- otherwise inconclusive.
A group with fewer than 600 analysed files makes its contrast "not assessable".
- C1 publisher: Hindawi versus all other publishers (Retraction Watch matched records).
- C2 time since retraction: non-Hindawi, retracted on or after 2023-12-18 (within three years of 2026-12-17) versus earlier.
- C3 reason: non-Hindawi, any integrity-type reason (paper mill, peer-review compromise or fabrication, falsification, misconduct, plagiarism, duplication, image manipulation, computer-generated content; list in code/build_strata.py) versus error-only reasons.
Why no foregone verdict: with Hindawi, the pilot says nothing about direction in any contrast; each of the three outcomes is possible, and "equivalent" would be as informative as "different". No direction is predicted.
Margin justification, written without the main sample: a user who must decide whether to add a metadata lookup for one kind of article cares when the share of files lacking an in-text statement differs by about one file in ten; below that, one rule for all files is defensible. This is a judgement; no standard exists. Results are also given at 5 and 20 points. Three contrasts share the 5% error, hence the 98.33% level; no other adjustment.
The headline sentence of any paper will report U with its interval and the three verdicts, whichever way they fall.

## Secondary (descriptive)
1. U by year of retraction and by publisher (groups of 200 or more), with intervals.
2. Files with a metadata signal but no statement (meta_only), and files with no signal of any kind.
3. U with the broad "mention" definition; U counting unretrieved files as unmarked.
4. Share of files with no marker in the plain-text file. This is the main caveat on the headline: if PMC's plain-text rendition carries the marker line, a tool reading that rendition is told, and the finding then applies to tools that read the JATS text.
5. Arm B: U with interval, compared with Arm A by difference (no verdict).
6. Agreement of the second implementation (code/signals75b.py) with signals75.py; every disagreement is read.

## Circularity
(a) Arm A is defined by PubMed's tag, which comes from NLM linking a retraction notice, and PMC's link and plain-text marker may come from the same processing. U measures statements in the article's own text, which that processing does not write, so U is not built in; but articles whose text states the retraction yet were never tagged are outside Arm A. Arm B is the check, and its U may be lower. (b) The statement rules were developed from JATS practice and the study 71 pilot; the human check below and the broad "mention" analysis bound the effect of missed wording. (c) The txt marker (secondary 4) is likely derived from metadata and is not independent evidence about the text.

## Checks
- Second implementation, as above.
- Human check (owner, about 20 minutes): code/human_check.py lists 25 files with no visible statement, 10 with one, and up to 15 with the word "retract" but no statement (seed 75); for each, record whether the PMC web page shows the retraction and whether the file text states it. Reported as agreement counts; it does not change any result.

## Limits
- One date and the current file version; says nothing about copies downloaded earlier.
- PMC open-access subset only. Titles, abstracts and body as parsed here are not any particular tool's input; no software or model was tested.
- The retracted set depends on PubMed and Retraction Watch; 17.4% of Arm A is unmatched to Retraction Watch and is outside the contrasts.
- Publisher and reason are Retraction Watch labels; time and publisher overlap (Hindawi), so C2 and C3 hold within non-Hindawi records only and say nothing about Hindawi records.
- English wording and JATS elements only.
- Expressions of concern and corrections are out of scope.

## Deviations
Any change after freezing goes in DEVIATIONS.md.
