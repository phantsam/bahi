"""Collects every number that the texts use: python tools/results.py  ->  runs/results.json

The scoring itself is evaluate.py; this only writes its numbers into a file. Sets that are not read yet are left out.
"""
import json
import pathlib
import re
import statistics
import sys
from decimal import Decimal

ROOT = pathlib.Path(__file__).parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from bahi.checker import FIELDS, MONEY, check  # noqa: E402
from bahi.names import bare, copies_of, in_text, token  # noqa: E402
from bahi.reply import to_dict  # noqa: E402
from bahi.rules import page_numbers, parse_date  # noqa: E402
from bench.score import readings, right, score, score_all, side_by_side, summary  # noqa: E402
from evaluate import AIM, LEARNED, MARKS, NOW, OWN, REAL, SETS, VERSIONS, as_a_shop, labels_of, share  # noqa: E402
from parts import measure  # noqa: E402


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


def in_copies(rows, labels):
    """How good Patram's copies are: of the values that stand on the page, how many are somewhere in its copy, and how many does the direct answer name?
    A taxable value that is only the sum of printed ones counts as not copied, so the first share is a little too low."""
    count = {f: [0, 0, 0] for f in FIELDS}  # values on the page, in the copy, in the direct answer
    for row in rows:
        text = copies_of(row)
        amounts = {abs(v) for v, percent in page_numbers(text) if not percent}
        dates = {parse_date(x) for x in re.findall(r"\d{1,2}[-/. ](?:\d{1,2}|[A-Za-z]{3,9})[-/. ]\d{2,4}|\d{4}-\d\d-\d\d", text)}
        said = to_dict(row["asks"]["page_fields"]["reply"])
        for f in FIELDS:
            want = labels[row["id"]][f]
            if want == "?" or set(want.split("|")) & {"-", "0", "0.0", "0.00"}:
                continue
            count[f][0] += 1
            count[f][2] += bool(right(f, said.get(f), want))
            count[f][1] += any(Decimal(x) in amounts if f in MONEY else parse_date(x) in dates if f == "invoice_date" else x in in_text(text) or x in bare(text) if f.endswith("gstin") else token(x, text) > 0 for x in want.split("|"))
    def say(n, copied, named):
        return {"values": n, "copied": copied, "named": named, "copied_pct": share(copied, n), "named_pct": share(named, n)}
    return {**say(*map(sum, zip(*count.values()))), "by": {f: say(*c) for f, c in count.items()}}


def seconds(rows):
    t = sorted(r["sec"]["all"] + r.get("closer_sec", 0) for r in rows)
    return {"middle": statistics.median(t), "mean": statistics.fmean(t), "longest": t[-1], "slow_tenth": t[int(len(t) * 0.9)], "pages_per_minute": 60 / statistics.fmean(t)}


REST, RUPEES = 45, 10  # assumed: watts of the laptop without the graphics card, price of a kilowatt hour


def cost(note, sec):
    kwh = (note["watt"] + REST) * sec["mean"] / 3600  # for 1,000 pages: watts x seconds x 1000 / 3,600,000
    return {"kwh_1000": kwh, "rupees_1000": kwh * RUPEES, "hours_1000": sec["mean"] / 3.6, "memory_gb": note["memory_mb"] / 1024}


def main():
    out = {"sets": {}, "sizes": {}, "assumed": {"rest_watt": REST, "rupees_per_kwh": RUPEES}}
    for name in SETS:
        path = ROOT / "runs" / f"{name}.jsonl"
        if not path.exists() or len(rows := readings(path)) < len(labels := labels_of(name)):
            print("not complete yet:", name)
            continue
        seen = {v: rows if v == NOW else readings(path, second=True) for v in VERSIONS}
        got = score_all({v: (seen[v], labels, c) for v, c in VERSIONS.items()})
        scored = got[NOW]
        r = out["sets"][name] = {**numbers(scored), "versions": {v[-1]: {**numbers(got[v]), "test": (name, v) not in LEARNED} for v in VERSIONS}, "certain": by_certainty(rows, labels), "copies": in_copies(rows, labels), "seconds": seconds(rows), "fields": {f: summary(scored, [f]) for f in FIELDS}}
        if name in MARKS:
            taken, wrong, free = MARKS[name]
            for x in r["versions"].values():
                x["marks"] = [["taken", taken, x["taken_pct"], x["taken_pct"] >= taken], ["wrong", wrong, x["wrong_pct"], x["wrong_pct"] <= wrong], ["free", free, x["free_pct"], x["free_pct"] >= free]]
        if name in REAL:
            for v, x in zip(VERSIONS, side_by_side([(as_a_shop, seen[v], labels, c) for v, c in VERSIONS.items()])):
                r["versions"][v[-1]]["shop"] = numbers(x)
            out["own"] = OWN
        if name == "attacks":
            meta = {x["id"]: x for x in map(json.loads, open(ROOT / "bench/public/attacks.jsonl", encoding="utf-8"))}
            aimed = [(i, f) for i in scored for f in AIM.get(meta[i]["attack_target"], [])]
            for v in VERSIONS:
                r["versions"][v[-1]]["fooled"] = len({i for i, f in aimed if got[v][i][f][1] and not got[v][i][f][0]})
            r["plain_fooled"] = len({i for i, f in aimed if not scored[i][f][4]})
    for path in sorted((ROOT / "runs/sizes").glob("*.jsonl")):  # the same 40 pages with other compressions
        rows = readings(path)
        labels = {**labels_of("real"), **labels_of("gst")}
        note, sec = json.loads(path.with_suffix(".json").read_text(encoding="utf-8")), seconds(rows)
        out["sizes"][path.stem] = {**numbers(score(rows, labels)), "pages": len(rows), "seconds": sec, **note, **cost(note, sec)}
    out["parts"] = measure([n for n in ("last", "gst") if n in out["sets"]])
    (ROOT / "runs/results.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")
    for n, r in out["sets"].items():
        print(n, {k: round(v, 2) if isinstance(v, float) else v for k, v in r.items() if k not in ("fields", "seconds")})


if __name__ == "__main__":
    main()
