"""What does each part add? The same checker, version 4, gets the saved replies with one reader taken away.

python tools/parts.py grocery2 gst         no graphics card needed
The checker was made for all parts together, so this shows what it loses without one, not how good another program could be with fewer.
"""
import copy
import pathlib
import sys

ROOT = pathlib.Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
from bahi.checker import check  # noqa: E402
from bench.score import readings, score_all, summary  # noqa: E402
from evaluate import SETS, labels_of, share  # noqa: E402

EMPTY = {"top": [], "low": []}


def without(row, closer=True, copies=True, small=True, patram=True):
    row = copy.deepcopy(row)
    if not (closer and copies and small and patram):
        row.pop("closer", None)  # it needs all of them
    for name, ask in row["asks"].items():
        part, what = name.split("_")
        if not patram:  # the small OCR's text takes the place of Patram's copies
            text = "\n".join("  ".join(x[0] for x in line) for line in row["small"].get(part, []))
            ask.update(reply=text if what == "copy" else "{}", unsure=[])
        elif not copies and what == "copy":
            ask.update(reply="", unsure=[])
    if not small:
        row["small"] = EMPTY
    return row


WAYS = {"All parts (version 4)": {}, "Without the closer look": {"closer": False}, "Without the small OCR as second witness": {"small": False},
        "Without Patram's copies, only its answers": {"copies": False}, "Without Patram, the small OCR alone": {"patram": False}}


def measure(names):
    jobs = {(n, w): ([without(r, **off) for r in readings(ROOT / "runs" / f"{n}.jsonl")], labels_of(n), check) for n in names for w, off in WAYS.items()}
    out = {}
    for (n, w), scored in score_all(jobs).items():
        s = summary(scored)
        out.setdefault(w, {})[n] = {"taken_pct": share(s["sure"], s["values"]), "sure": s["sure"], "sure_wrong": s["sure_wrong"], "wrong_pct": share(s["sure_wrong"], s["sure"]), "free_pct": share(s["bills_no_question"], s["bills"])}
    return out


if __name__ == "__main__":
    names = sys.argv[1:] or ["grocery2", "gst"]
    for way, got in measure(names).items():
        print(way)
        for n, s in got.items():
            print(f"    {SETS[n]}: {s['taken_pct']:.1f}% taken, {s['sure_wrong']} of {s['sure']} wrong ({s['wrong_pct']:.2f}%), {s['free_pct']:.0f}% of the bills without a question")
