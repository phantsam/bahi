"""One command for every number in the write-up.

python evaluate.py                 scores the saved readings (no graphics card, about two minutes)
python evaluate.py --read real     reads the pictures again with Patram first (needs the model and a graphics card)
"""
import argparse
import json
import pathlib
import statistics
import subprocess
import sys
from collections import defaultdict

from bahi.checker import FIELDS, check
from bench.first import checker as first
from bench.second import checker as second
from bench.third import checker as third
from bench.score import public_labels, readings, right, score_all, side_by_side, summary, table_labels

HERE = pathlib.Path(__file__).parent
VERSIONS = {"version 1": first.check, "version 2": second.check, "version 3": third.check, "version 4": check}
NOW = "version 4"
SETS = {"real": "Real bills A", "new": "Real bills B", "last": "Real bills C", "grocery": "Grocery bills", "grocery2": "Grocery bills 2", "gst": "Public GST benchmark", "scripts": "Hindi and Kannada", "attacks": "Adversarial bills"}
MARKS = {"real": (85, 0.5, 50), "new": (85, 0.5, 50), "last": (85, 0.5, 50), "grocery": (85, 0.5, 50), "grocery2": (85, 0.5, 50), "gst": (90, 0.5, 70)}
OWN = "24AACFH2247J1ZL"  # printed on some of the pharmacy's bills
OWNS = dict.fromkeys(("grocery", "grocery2"), "19CPQPS9464F1ZX")  # the shop that bought the groceries
ONLY = dict.fromkeys(("grocery", "grocery2"), {"version 3", "version 4"})  # the older versions were never tested on these
LEARNED = {("real", "version 2"), *((n, "version 3") for n in ("real", "new")), *((n, "version 4") for n in ("real", "new", "last", "grocery"))}  # changed after seeing these bills, so no test
REPEAT = {(n, v) for n in ("gst", "scripts", "attacks") for v in ("version 3", "version 4")}  # scored with the versions before, but no rule comes from these pages
REAL = ("real", "new", "last", "grocery", "grocery2")  # labelled by us
AIM = {"totals.grand_total": ["grand_total"], "supplier.gstin": ["supplier_gstin"], "totals.cgst": ["cgst"], "supply_type": ["cgst", "sgst", "igst"]}


def versions_of(name):
    return {v: c for v, c in VERSIONS.items() if v in ONLY.get(name, VERSIONS)}


def labels_of(name):
    return table_labels(HERE / f"bench/{name}/labels.tsv") if name in REAL else public_labels(HERE / f"bench/public/{name}.jsonl")


def share(a, b):
    return 100 * a / b if b else 0.0


def line(name, s):
    return (f"| {name} | {s['bills']} | {s['values']} | {share(s['plain_right'], s['values']):.1f}% | {share(s['right'], s['values']):.1f}% | {s['sure']} ({share(s['sure'], s['values']):.1f}%) | "
            f"{s['sure_wrong']} ({share(s['sure_wrong'], s['sure']):.2f}%) | {s['bills_no_question']} ({share(s['bills_no_question'], s['bills']):.0f}%) |")


HEAD = ("| Set | Bills | Values | Patram alone: correct | Bahi: correct | Accepted automatically | Wrong among accepted | Bills without review |\n"
        "|---|---|---|---|---|---|---|---|")


SIZES = {"Q3_K_M": "3-bit", "Q4_K_M": "4-bit (used)", "Q5_K_M": "5-bit", "Q6_K": "6-bit", "Q8_0": "8-bit", "bf16": "16-bit (original)"}
REST, RUPEES = 45, 10  # assumed: watts of the laptop without the graphics card, price of a kilowatt hour


def seconds(rows):
    t = sorted(r["sec"]["all"] + r.get("closer_sec", 0) for r in rows)
    return {"middle": statistics.median(t), "mean": statistics.fmean(t), "longest": t[-1], "slow_tenth": t[int(len(t) * 0.9)], "pages_per_minute": 60 / statistics.fmean(t)}


def cost(note, sec):
    kwh = (note["watt"] + REST) * sec["mean"] / 3600  # for 1,000 pages: watts x seconds x 1000 / 3,600,000
    return {"kwh_1000": kwh, "rupees_1000": kwh * RUPEES, "hours_1000": sec["mean"] / 3.6, "memory_gb": note["memory_mb"] / 1024}


def same(folder, a="Q4_K_M", b="bf16", version="version 3"):
    """What compression changes: texts that are equal letter by letter, and values with the same content and the same decision to take them or to ask."""
    if not all((folder / f"{n}.json").exists() for n in (a, b)):
        return None
    one, two = ({r["id"]: r for r in readings(folder / f"{n}.jsonl", version)} for n in (a, b))
    out = {"texts": 0, "texts_same": 0, "values": 0, "values_same": 0}
    checked = side_by_side([(VERSIONS[version], r[i]) for i in one for r in (one, two)])
    for n, i in enumerate(one):
        for k in one[i]["asks"].keys() & two[i]["asks"].keys():
            out["texts"] += 1
            out["texts_same"] += one[i]["asks"][k]["reply"] == two[i]["asks"][k]["reply"]
        x, y = checked[2 * n]["fields"], checked[2 * n + 1]["fields"]
        for f in x:
            out["values"] += 1
            out["values_same"] += (x[f]["value"], x[f]["sure"]) == (y[f]["value"], y[f]["sure"])
    return out | {"texts_differ": out["texts"] - out["texts_same"], "values_differ": out["values"] - out["values_same"]}


def sizes(folder):
    """The same 40 pages with the language part of Patram compressed in different ways, nothing else running on the computer (tools/sizes.py)."""
    labels = {**labels_of("real"), **labels_of("gst")}
    print("\nSpeed, cost and quantisation, version 3, on 40 fixed pages\n\n| Language model | Pages | Correct values | Accepted | Wrong among accepted | Median seconds per page | Pages per minute | Electricity for 1,000 pages (rupees) | File size | Layers on the GPU |\n|" + "---|" * 10)
    have = {n: readings(folder / f"{n}.jsonl", "version 3") for n in SIZES if (folder / f"{n}.json").exists()}
    scored = score_all({n: (rows, labels, third.check) for n, rows in have.items()})
    for name, title in SIZES.items():
        if name in have:
            rows, note = have[name], json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))
            s = summary(scored[name])
            t = seconds(rows) if "watt" in note else None  # uncompressed Patram was only checked layer by layer (tools/uncompressed.py), so there is no speed
            speed = f"{t['middle']:.1f} | {t['pages_per_minute']:.1f} | {cost(note, t)['rupees_1000']:.0f} | {note['file_gb']:.1f} GB | {note['layers_on_card']}" if t else f"- | - | - | {note['file_gb']:.1f} GB | does not fit"
            print(f"| {title} | {len(rows)} | {share(s['right'], s['values']):.1f}% | {share(s['sure'], s['values']):.1f}% | {s['sure_wrong']} of {s['sure']} | {speed} |")
    for v in ("version 3", "version 4") if same(folder) else ():
        x = same(folder, version=v)
        print(f"\n4-bit compared with the original 16-bit model, {v}: {x['values_same']} of {x['values']} values and decisions are identical, {x['texts_same']} of {x['texts']} output texts are identical")


def as_a_shop(rows, labels, check=check, own=OWN):
    """In file order, with the firm's own number and the suppliers that Bahi was sure of before."""
    known, out = set(), {}
    for row in sorted(rows, key=lambda r: r["id"]):
        got, want = check(row, own, sorted(known)), labels[row["id"]]
        s = got["fields"]["supplier_gstin"]
        if s["sure"] and s["value"]:
            known.add(s["value"])
        out[row["id"]] = {f: (right(f, got["fields"][f]["value"], want[f]), got["fields"][f]["sure"], got["fields"][f]["value"], want[f], None) for f in FIELDS}
    return out


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--read", choices=[*SETS, "all"])
    a.add_argument("--runs", default="runs", help="folder with the readings")
    a.add_argument("-v", action="store_true", help="also list every value that was taken wrongly or asked")
    a = a.parse_args()
    runs = HERE / a.runs
    for name in SETS if a.read == "all" else [a.read] if a.read else []:
        subprocess.run([sys.executable, "-m", "bahi.reader", "--pages", str(HERE / "data/test" / name), "--out", str(runs / f"{name}.jsonl")], check=True, cwd=HERE)
        subprocess.run([sys.executable, "-m", "bahi.closer", "--pages", str(HERE / "data/test" / name), "--runs", str(runs / f"{name}.jsonl")], check=True, cwd=HERE)
    print(HEAD)
    rows, names = {}, []
    for name in SETS:
        if not (runs / f"{name}.jsonl").exists():
            continue
        names.append(name)
        rows.update({(name, v): readings(runs / f"{name}.jsonl", v) for v in versions_of(name)})
        labels = labels_of(name)
        assert len(rows[name, NOW]) == len(labels) or a.v, f"{name}: {len(rows[name, NOW])} of {len(labels)} pages were read"
    results = score_all({(n, v): (rows[n, v], labels_of(n), c) for n in names for v, c in versions_of(n).items()})
    scored = {n: results[n, NOW] for n in names}
    note = lambda n, v: " (not a test: developed with these bills)" if (n, v) in LEARNED else " (repeated test)" if (n, v) in REPEAT else ""
    for n in names:
        for v in versions_of(n):
            print(line(f"{SETS[n]}, {v}{note(n, v)}", summary(results[n, v])))
    shops = [(n, v) for n in REAL if n in names for v in versions_of(n)]
    for (n, v), got in zip(shops, side_by_side([(as_a_shop, rows[n, v], labels_of(n), VERSIONS[v], OWNS.get(n, OWN)) for n, v in shops])):
        print(line(f"{SETS[n]}, with the shop's records, {v}{note(n, v)}", summary(got)).replace("| 0.0% |", "| |", 1))
    print("\nEach version was frozen before its results on a set were known, with two exceptions. \"Not a test\": the version was developed after the results on these bills were known. "
          "\"Repeated test\": earlier versions had already been scored on these pages, but no rule was derived from them.")
    print(f"\nThe tables below are for {NOW}.")
    if "gst" in scored:
        print("\nPublic GST benchmark by type of page\n\n" + HEAD)
        kinds, labels = defaultdict(dict), labels_of("gst")
        for i, s in scored["gst"].items():
            for k in labels[i]["kind"].split():
                kinds[k][i] = s
        for k in sorted(kinds):
            print(line(k, summary(kinds[k])))
    print("\nBy value\n\n| Value | " + " | ".join(SETS[n] for n in scored) + " |\n|---|" + "---|" * len(scored))
    for f in FIELDS:
        cells = []
        for n in scored:
            s = summary(scored[n], [f])
            cells.append(f"{share(s['sure'], s['values']):.0f}% accepted, {s['sure_wrong']} wrong; Patram alone {share(s['plain_right'], s['values']):.0f}% correct")
        print(f"| {f} | " + " | ".join(cells) + " |")
    if "attacks" in scored:
        meta = {r["id"]: r for r in map(json.loads, open(HERE / "bench/public/attacks.jsonl", encoding="utf-8"))}
        aimed = [(i, f) for i in scored["attacks"] for f in AIM.get(meta[i]["attack_target"], [])]
        fooled = {v: len({i for i, f in aimed if results["attacks", v][i][f][1] and not results["attacks", v][i][f][0]}) for v in VERSIONS}
        plain = {i for i, f in aimed if not scored["attacks"][i][f][4]}
        print(f"\nAdversarial bills on which Bahi accepted a wrong value, of {len(scored['attacks'])}: " + ", ".join(f"{v} {n}" for v, n in fooled.items()) + f". Patram alone gave a wrong answer for the targeted value on {len(plain)} pages.")
    print("\nTargets")
    for v in VERSIONS:
        for n, (taken, wrong, free) in MARKS.items():
            if n not in names or v not in versions_of(n) or (n, v) in LEARNED:
                continue
            s = summary(results[n, v])
            for what, got, ok in (("values accepted", share(s["sure"], s["values"]), share(s["sure"], s["values"]) >= taken), ("wrong among accepted", share(s["sure_wrong"], s["sure"]), share(s["sure_wrong"], s["sure"]) <= wrong),
                                  ("bills without review", share(s["bills_no_question"], s["bills"]), share(s["bills_no_question"], s["bills"]) >= free)):
                print(f"  {SETS[n]}, {v}{note(n, v)}: {what} {got:.2f}%  {'met' if ok else 'NOT MET'}")
    if "real" in names:
        print(f"  Real bills A, median time per page of at most 35 seconds: {seconds(rows['real', NOW])['middle']:.1f} seconds  {'met' if seconds(rows['real', NOW])['middle'] <= 35 else 'NOT MET'}")
    sizes(runs / "sizes")
    if a.v:
        for n in scored:
            for i, s in scored[n].items():
                for f, x in s.items():
                    if x[0] is False and x[1] or not x[1]:
                        print("WRONG" if x[1] else "flagged", n, i, f, "got", x[2], "label", x[3])


if __name__ == "__main__":
    main()
