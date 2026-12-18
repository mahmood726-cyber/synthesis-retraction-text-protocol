"""Shared access rules. No contact details, default client, sequential, paced, no retry after 401/403."""
import hashlib, time, urllib.error, urllib.parse, urllib.request

EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
S3 = "https://pmc-oa-opendata.s3.amazonaws.com/"
RW_CSV = "https://gitlab.com/crossref/retraction-watch-data/-/raw/main/retraction_watch.csv"
PILOT_SALT = "study71-pilot:"
N_PILOT = 30


class Refused(SystemExit):
    pass


def fetch(url, data=None, pause=0.4, tries=3):
    for attempt in range(tries):
        time.sleep(pause)
        try:
            with urllib.request.urlopen(url, data=data, timeout=180) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise Refused(f"HTTP {e.code}: stopping, no retry")
            if e.code == 404:
                return None
            if attempt == tries - 1:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if attempt == tries - 1:
                raise
        time.sleep(10 * (attempt + 1))


def pilot_set(pmids):
    return set(sorted(pmids, key=lambda p: hashlib.sha256((PILOT_SALT + p).encode()).hexdigest())[:N_PILOT])


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()
