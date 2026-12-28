"""What happens when a digit is misread? One digit of one amount on every real bill is changed in the saved readings, and the checker decides again.

python tools/misread.py        about a minute, no graphics card needed

"Patram alone": the small OCR still sees the right digit. "Both": both readers make the same mistake, the worst case.
The changed digit is drawn with a fixed seed for each bill. Bills without amounts are left out.
"""
import copy
import pathlib
import random
import re
import sys

ROOT = pathlib.Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
from bahi.checker import MONEY  # noqa: E402
from bench.score import readings, right, side_by_side  # noqa: E402
from evaluate import REAL, VERSIONS, labels_of  # noqa: E402

for check in VERSIONS.values():  # the suggestions for a person take most of the time and change no decision
    sys.modules[check.__module__].Bill.repairs = lambda self, limit=6: []


def misread(row, old, new, both):
    seen = re.compile(r"(?<![\d.,])" + ",?".join(map(re.escape, old)) + r"(?!\d)")
    row = copy.deepcopy(row)
    for a in row["asks"].values():
        a["reply"] = seen.sub(new, a["reply"])
    for x in row.get("closer") or ():
        x["reply"] = seen.sub(new, x["reply"])
        if both and "small" in x:
            x["small"] = seen.sub(new, x["small"])
    for cell in (c for part in (row.get("small") or {}).values() for line in part for c in line) if both else ():
        cell[0] = seen.sub(new, cell[0])
    return row


def try_bill(row, label, version, both):
    """(amounts taken, wrong ones among them), or None when the bill has no amounts."""
    amounts = [f"{float(x):.2f}" for k in MONEY if (x := label[k].split("|")[0]) not in "-?"]
    if not amounts:
        return None
    draw = random.Random(f"{row['id']} 4")
    old = draw.choice(amounts)
    at = draw.choice([i for i, c in enumerate(old) if c.isdigit()])
    new = old[:at] + draw.choice([d for d in "0123456789" if d != old[at]]) + old[at + 1:]
    got = VERSIONS[version](misread(row, old, new, both))["fields"]
    taken = [k for k in MONEY if got[k]["sure"]]
    return len(taken), sum(right(k, got[k]["value"], label[k]) is False for k in taken)


def measure(names=REAL, versions=("version 3", "version 4")):
    out = {}
    for v in versions:
        rows = [(r, labels[r["id"]]) for n in names if (ROOT / "runs" / f"{n}.jsonl").exists() for labels in [labels_of(n)] for r in readings(ROOT / "runs" / f"{n}.jsonl", v)]
        for both in (False, True):
            got = [x for x in side_by_side([(try_bill, r, l, v, both) for r, l in rows]) if x]
            out[v, "both" if both else "patram"] = {"bills": len(got), "taken": sum(t for t, _ in got), "wrong": sum(w for _, w in got), "bills_wrong": sum(w > 0 for _, w in got)}
    return out


if __name__ == "__main__":
    for (v, who), s in measure().items():
        print(f"{v}, {'both readers' if who == 'both' else 'Patram alone'} misread one digit: a wrong amount is accepted on {s['bills_wrong']} of {s['bills']} bills ({100 * s['bills_wrong'] / s['bills']:.1f}%); {s['taken']} amounts accepted, {s['wrong']} of them wrong")
