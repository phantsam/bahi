"""Compares the purchase register with GSTR-2B, the monthly list of bills that the suppliers have reported to the GST portal.

A firm gets tax credit only for bills in that list. Nothing is changed here; the result only says where to look.
"""
import re
from decimal import Decimal

from .names import gap

SMALL = Decimal("1.00")  # suppliers round differently when they report
TAXES = ("taxable", "cgst", "sgst", "igst")
NAMES = {"value": "total", "taxable": "taxable value", "cgst": "CGST", "sgst": "SGST", "igst": "IGST"}


def plain(number):
    """INV/0012-A and INV12A are the same bill: no signs, and no zeros in front of a run of digits."""
    return re.sub(r"(?<!\d)0+(?=\d)", "", re.sub(r"[^A-Z0-9]+", "/", str(number or "").upper())).replace("/", "")


def value(bill, field):
    v = (bill["fields"].get(field) or {}).get("value")
    return Decimal(v or 0) if field in ("taxable_value", "cgst", "sgst", "igst", "grand_total") else v


def tax_of(bill):
    return sum(value(bill, f) for f in ("cgst", "sgst", "igst"))


def differences(bill, e):
    mine = {"value": value(bill, "grand_total"), "taxable": value(bill, "taxable_value"), **{t: value(bill, t) for t in TAXES[1:]}}
    out = [f"{NAMES[k]}: {v:.2f} on the bill, {e[k]:.2f} on the portal" for k, v in mine.items() if abs(v - e[k]) > SMALL]
    if e["date"] and value(bill, "invoice_date") != e["date"]:
        out.append(f"date: {value(bill, 'invoice_date')} on the bill, {e['date']} on the portal")
    return out


def match(bills, entries, own=None):
    """bills: only those whose values are settled. Returns bill ids, and for bills without paper the entries themselves."""
    out = {"good": [], "differs": [], "blocked": [], "missing": [], "no_bill": []}
    open_entries = [e for e in entries if e["kind"] == "bill"]
    credit_ok = at_risk = Decimal(0)
    unmatched = []
    for b in bills:
        s, n = value(b, "supplier_gstin"), plain(value(b, "invoice_no"))
        e = next((e for e in open_entries if s and n and e["gstin"] == s and plain(e["number"]) == n), None)
        if e is None:
            unmatched.append(b)
            continue
        open_entries.remove(e)
        what = differences(b, e)
        reported = e["cgst"] + e["sgst"] + e["igst"]
        if not e["credit"]:
            out["blocked"].append({"bill": b["id"], "reason": e["reason"] or "The portal gives no reason."})
            at_risk += tax_of(b)
        else:
            (out["differs"].append({"bill": b["id"], "what": what, "entry": e}) if what else out["good"].append(b["id"]))
            credit_ok += min(tax_of(b), reported)
            at_risk += max(tax_of(b) - reported, Decimal(0))
    for b in unmatched:
        near = None
        for e in open_entries:  # same supplier and nearly the same number, or the same total on the same day
            if e["gstin"] == value(b, "supplier_gstin") and (gap(plain(e["number"]), plain(value(b, "invoice_no"))) <= 1 or
                                                             (abs(e["value"] - value(b, "grand_total")) <= SMALL and e["date"] == value(b, "invoice_date"))):
                near = e
                break
        out["missing"].append({"bill": b["id"], "tax": tax_of(b), "near": near})
        at_risk += tax_of(b)
    out["no_bill"] = open_entries
    out["credit_ok"], out["at_risk"] = credit_ok, at_risk
    return out
