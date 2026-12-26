"""Shows how the checker does on the learning bills. The limits in bahi/checker.py were set with it, never with a locked bill.
python tools/learn.py runs/learn_real.jsonl bench/learn/labels.tsv [-v]"""
import sys

sys.path.insert(0, ".")
from bahi.checker import FIELDS  # noqa: E402
from bench.score import public_labels, readings, score, summary, table_labels  # noqa: E402

rows = readings(sys.argv[1])
labels = table_labels(sys.argv[2]) if sys.argv[2].endswith(".tsv") else public_labels(sys.argv[2], {r["id"] for r in rows})
got = score(rows, labels)
print(summary(got))
for f in FIELDS:
    s = summary(got, [f])
    print(f"{f:16} right {s['right']:3} of {s['values']:3}   plain answer {s['plain_right']:3}   sure {s['sure']:3}   sure but wrong {s['sure_wrong']}")
for i, s in got.items():
    for f, (ok, sure, v, want, _) in s.items():
        if ok is False and (sure or "-v" in sys.argv):
            print("WRONG" if sure else "asked", i, f, "got", v, "want", want)
        elif ok and not sure and "-v" in sys.argv:
            print("asked though right", i, f, v)
