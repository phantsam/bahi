"""Compares checked bills with labels. Used for the learning bills and for the locked ones."""
import json
import os
import pathlib
from concurrent.futures import ProcessPoolExecutor
from decimal import Decimal

from bahi.checker import FIELDS, check
from bahi.names import bare, number
from bahi.reply import to_dict
from bahi.rules import clean_id, parse_date, parse_money

AMOUNTS = FIELDS[4:]


def plain(field, v):
    """One form for every way to write the same value. Zero tax and no tax are the same."""
    if v in (None, "", "-"):
        return "0" if field in ("cgst", "sgst", "igst") else None
    if field in AMOUNTS:
        m = v if isinstance(v, Decimal) else parse_money(str(v))
        return None if m is None else format(m.normalize(), "f")
    if field == "invoice_date":
        return parse_date(v)
    if field == "invoice_no":
        return bare(number(v))
    return clean_id(v)


def right(field, value, label):
    """label: "a|b" when both are right. None when nobody can read it, so it is not scored."""
    return None if label == "?" else plain(field, value) in {plain(field, x) for x in label.split("|")}


def table_labels(path):
    rows = [x.split("\t") for x in pathlib.Path(path).read_text(encoding="utf-8").splitlines()]
    return {r[0]: dict(zip(rows[0][1:], r[1:])) for r in rows[1:]}


def public_labels(path, ids=None):
    """Labels of the public benchmark (Divya52, synthetic GST invoices)."""
    out = {}
    for line in open(path, encoding="utf-8"):
        r = json.loads(line)
        if ids is not None and r["id"] not in ids:
            continue
        x = json.loads(r["label"], parse_float=Decimal, parse_int=Decimal) if isinstance(r["label"], str) else r["label"]
        t, get = x["totals"], lambda v: "-" if v is None else str(v)
        out[r["id"]] = dict(zip(FIELDS, (get((x["supplier"] or {}).get("gstin")), get((x["buyer"] or {}).get("gstin")), get(x["invoice_number"]), get(x["invoice_date"]),
                                         *(get(t.get(k)) for k in AMOUNTS))), kind=f"{r.get('layout')} {r.get('level')}")
    return out


def readings(path, by=None):
    """The saved replies of Patram, with the closer looks from their own file.
    by: the version that looks, the current one when None. The first two versions did not turn sideways photos upright; those few pages were read again
    for version 3 (turned/). Every version takes its own closer looks: those of version 2 are kept in second/, those of version 3 in third/."""
    path = pathlib.Path(path)

    def rows(p):
        return {r["id"]: r for r in map(json.loads, open(p, encoding="utf-8"))} if p.exists() else {}

    early = by in ("version 1", "version 2")
    closer = rows(path.parent / ("second" if early else "third" if by == "version 3" else "") / "closer" / path.name)
    turned = {} if early else rows(path.parent / "turned" / path.name)
    return [r | ({"closer": closer[i]["closer"], "closer_sec": closer[i]["sec"]} if i in closer else {}) for i, r in (rows(path) | turned).items()]


def score(rows, labels, own=None, check=check):
    """One dictionary per bill: for every field (right, sure, value, label, plain answer right)."""
    out = {}
    for row in rows:
        if row["id"] not in labels:
            continue
        got, want = check(row, own), labels[row["id"]]
        first = to_dict(row["asks"]["page_fields"]["reply"]) if "page_fields" in row["asks"] else {}
        out[row["id"]] = {f: (right(f, got["fields"][f]["value"], want[f]), got["fields"][f]["sure"], got["fields"][f]["value"], want[f], right(f, first.get(f), want[f])) for f in FIELDS}
    return out


def job(a):
    how, *rest = a
    return how(*rest)


def side_by_side(jobs):
    """Runs (function, argument, ...) on all cores and gives the results in the same order."""
    with ProcessPoolExecutor(max(1, min(12, os.cpu_count() - 2))) as pool:
        return list(pool.map(job, jobs))


def score_all(sets):
    """sets: {key: (rows, labels, check)} -> {key: result of score}. The bills are dealt out in small parts."""
    parts = [(k, (score, rows[i:i + 8], labels, None, check)) for k, (rows, labels, check) in sets.items() for i in range(0, len(rows), 8)]
    out = {k: {} for k in sets}
    for (k, _), got in zip(parts, side_by_side([j for _, j in parts])):
        out[k].update(got)
    return out


def summary(scored, fields=FIELDS):
    """Counts over all fields that can be scored."""
    cells = [(i, f, *s[f]) for i, s in scored.items() for f in fields if s[f][0] is not None]
    n = len(cells)
    sure = [c for c in cells if c[3]]
    bills = {i: [c for c in cells if c[0] == i] for i in scored}
    return {"bills": len(scored), "values": n, "right": sum(c[2] for c in cells), "plain_right": sum(bool(c[6]) for c in cells), "sure": len(sure), "sure_right": sum(c[2] for c in sure),
            "sure_wrong": sum(not c[2] for c in sure), "asked": n - len(sure), "bills_no_question": sum(all(c[3] for c in b) for b in bills.values()),
            "bills_wrong": sum(any(c[3] and not c[2] for c in b) for b in bills.values()), "bills_plain_right": sum(all(c[6] for c in b) for b in bills.values())}
