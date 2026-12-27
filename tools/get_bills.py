"""Fetches the public bills from the place where they were published and lays them out as data/test and data/learn.

python tools/get_bills.py        687 pages, no extra package needed

Real bills:  huggingface.co/datasets/rajdeepsingh67/indian-pharmacy-invoices, CC BY 4.0
New bills:   kaggle.com/datasets/dhruvasingh/medical-bills-dataset, MIT (130 of its pictures, listed in bench/new/pages.tsv and bench/last/pages.tsv)
Groceries:   kaggle.com/datasets/surajitsadhukhan/indian-grocery-tax-invoice-image-dataset, CC BY 4.0 (114 of its photos, listed in bench/grocery/pages.tsv and bench/grocery2/pages.tsv, 440 MB)
GST bills:   huggingface.co/datasets/Divya52/indian-gst-invoices, CC BY 4.0
All as we used them: the two on Hugging Face at a fixed version, the ones on Kaggle checked by fingerprint. The pictures are not part of this repository, because the real ones show phone and account numbers of the suppliers.
"""
import hashlib
import json
import pathlib
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).parents[1]
REAL = "https://huggingface.co/datasets/rajdeepsingh67/indian-pharmacy-invoices/resolve/f839f1440dbc4ac688d93730a81c1d4d27494c78/images/"
GST = "https://huggingface.co/datasets/Divya52/indian-gst-invoices/resolve/fece40b9a96ac3949934fc05c714853a5283d730/"

NEW = "https://www.kaggle.com/api/v1/datasets/download/dhruvasingh/medical-bills-dataset/archived%2Ftrain%2Fimages%2F"
GROCERY = "https://www.kaggle.com/api/v1/datasets/download/surajitsadhukhan/indian-grocery-tax-invoice-image-dataset/Photos%2FPhotos%2F"
PRINTS = {}  # place on disk: SHA-256


def pages():
    """(address, place on disk) of every page."""
    def rows(name):
        return [json.loads(x) for x in open(ROOT / name, encoding="utf-8")]

    ids = [x.split("\t")[0] for x in (ROOT / "bench/real/labels.tsv").read_text(encoding="utf-8").splitlines()[1:]]
    out = [(REAL + f"{i}.jpg", f"test/real/{i}.jpg") for i in ids]
    out += [(REAL + f"{r['id']}.jpg", f"learn/real/{r['id']}.jpg") for r in rows("runs/learn_real.jsonl")]
    for part, where in (("new", NEW), ("last", NEW), ("grocery", GROCERY), ("grocery2", GROCERY)):
        for i, file, sha in (x.split("\t") for x in (ROOT / f"bench/{part}/pages.tsv").read_text(encoding="utf-8").splitlines()[1:]):
            out.append((where + file, f"test/{part}/{i}.jpg"))
            PRINTS[f"test/{part}/{i}.jpg"] = sha
    for name, part in (("gst", "synthetic"), ("scripts", "regional"), ("attacks", "injection")):
        out += [(f"{GST}{part}/{r['file_name']}", f"test/{name}/{r['file_name'].split('/')[-1]}") for r in rows(f"bench/public/{name}.jsonl")]
    clean = "00150 00220 00458 00529 00588 00623 00669 00810 00896 00967 01023 01187 01266 01334 01576 01723".split()
    names = [r["id"] + (".png" if r["id"][-5:] in clean else ".jpg") for r in rows("runs/learn_gst.jsonl")]
    return out + [(f"{GST}synthetic/images/{f}", f"learn/gst/{f}") for f in names]


def fetch(job):
    address, place = job
    path = ROOT / "data" / place
    if path.exists():
        return True
    path.parent.mkdir(parents=True, exist_ok=True)
    for wait in (1, 3, 9, 0):
        try:
            with urllib.request.urlopen(address, timeout=60) as r:
                data = r.read()
            if hashlib.sha256(data).hexdigest() != PRINTS.get(place, hashlib.sha256(data).hexdigest()):
                raise OSError("the file at this address is not the one we used")
            part = path.with_suffix(".part")
            part.write_bytes(data)
            part.replace(path)
            return True
        except OSError as e:
            error = e
            time.sleep(wait)
    print("not fetched:", place, error)
    return False


if __name__ == "__main__":
    jobs = pages()
    with ThreadPoolExecutor(12) as pool:
        ok = sum(pool.map(fetch, jobs))
    print(f"{ok} of {len(jobs)} pages are in {ROOT / 'data'}")
    sys.exit(ok != len(jobs))
