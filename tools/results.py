"""Collects every number that the texts use: python tools/results.py  ->  runs/results.json

The scoring itself is evaluate.py; this only writes its numbers into a file. Sets that are not read yet are left out.
"""
import json
import pathlib
import re
import statistics
import sys

ROOT = pathlib.Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
from bahi.checker import FIELDS  # noqa: E402
from bahi.reply import to_dict  # noqa: E402
from bench.score import readings, right, score, summary  # noqa: E402
from evaluate import AIM, MARKS, OWN, SETS, as_a_shop, labels_of, share  # noqa: E402


def numbers(scored):
    s = summary(scored)
    return {**{k: s[k] for k in ("bills", "values", "right", "plain_right", "sure", "sure_wrong", "bills_no_question", "bills_wrong", "bills_plain_right")},
            "taken_pct": share(s["sure"], s["values"]), "wrong_pct": share(s["sure_wrong"], s["sure"]), "free_pct": share(s["bills_no_question"], s["bills"]),
            "plain_pct": share(s["plain_right"], s["values"]), "right_pct": share(s["right"], s["values"])}


def by_certainty(rows, labels):
    """The usual simple way: ask Patram once and take a value when it was at least 95% certain of every piece of it."""
    n = taken = wrong = 0
    for row in rows:
        x = row["asks"]["page_fields"]
        said, unsure = to_dict(x["reply"]), x["unsure"]
        for f in FIELDS:
            want = labels[row["id"]][f]
            if want == "?":
                continue
            n += 1
            at = re.search(rf'"{f}"\s*:\s*("[^"]*"|[^,}}\n]*)', x["reply"])
            if at and not any(a < at.end(1) and b > at.start(1) for a, b, _ in unsure):
                taken += 1
                wrong += not right(f, said.get(f), want)
    return {"values": n, "sure": taken, "sure_wrong": wrong, "taken_pct": share(taken, n), "wrong_pct": share(wrong, taken)}


def seconds(rows):
    t = sorted(r["sec"]["all"] for r in rows)
    return {"middle": statistics.median(t), "mean": statistics.fmean(t), "longest": t[-1], "slow_tenth": t[int(len(t) * 0.9)], "pages_per_minute": 60 / statistics.fmean(t)}


def main():
    out = {"sets": {}, "sizes": {}}
    for name in SETS:
        path = ROOT / "runs" / f"{name}.jsonl"
        if not path.exists() or len(rows := readings(path)) < len(labels := labels_of(name)):
            print("not complete yet:", name)
            continue
        scored = score(rows, labels)
        r = out["sets"][name] = {**numbers(scored), "certain": by_certainty(rows, labels), "seconds": seconds(rows), "fields": {f: summary(scored, [f]) for f in FIELDS}}
        if name in MARKS:
            taken, wrong, free = MARKS[name]
            r["marks"] = [["taken", taken, r["taken_pct"], r["taken_pct"] >= taken], ["wrong", wrong, r["wrong_pct"], r["wrong_pct"] <= wrong], ["free", free, r["free_pct"], r["free_pct"] >= free]]
        if name == "real":
            shop = as_a_shop(rows, labels)
            out["shop"] = {**numbers(shop), "own": OWN}
        if name == "attacks":
            meta = {x["id"]: x for x in map(json.loads, open(ROOT / "bench/public/attacks.jsonl", encoding="utf-8"))}
            aimed = [(i, f) for i in scored for f in AIM.get(meta[i]["attack_target"], [])]
            r["fooled"] = len({i for i, f in aimed if scored[i][f][1] and not scored[i][f][0]})
            r["plain_fooled"] = len({i for i, f in aimed if not scored[i][f][4]})
    for path in sorted((ROOT / "runs/sizes").glob("*.jsonl")):  # the same 40 pages with other compressions
        rows = readings(path)
        labels = {**labels_of("real"), **labels_of("gst")}
        out["sizes"][path.stem] = {**numbers(score(rows, labels)), "pages": len(rows), "seconds": seconds(rows)}
    (ROOT / "runs/results.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")
    for n, r in out["sets"].items():
        print(n, {k: round(v, 2) if isinstance(v, float) else v for k, v in r.items() if k not in ("fields", "seconds")})


if __name__ == "__main__":
    main()
