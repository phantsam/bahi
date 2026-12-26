"""Compares checked bills with labels. Used for the learning bills and for the locked ones."""
import json
import pathlib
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


def readings(path):
    return [json.loads(x) for x in open(path, encoding="utf-8")]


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


def summary(scored, fields=FIELDS):
    """Counts over all fields that can be scored."""
    cells = [(i, f, *s[f]) for i, s in scored.items() for f in fields if s[f][0] is not None]
    n = len(cells)
    sure = [c for c in cells if c[3]]
    bills = {i: [c for c in cells if c[0] == i] for i in scored}
    return {"bills": len(scored), "values": n, "right": sum(c[2] for c in cells), "plain_right": sum(bool(c[6]) for c in cells), "sure": len(sure), "sure_right": sum(c[2] for c in sure),
            "sure_wrong": sum(not c[2] for c in sure), "asked": n - len(sure), "bills_no_question": sum(all(c[3] for c in b) for b in bills.values()),
            "bills_wrong": sum(any(c[3] and not c[2] for c in b) for b in bills.values()), "bills_plain_right": sum(all(c[6] for c in b) for b in bills.values())}
