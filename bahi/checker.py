"""Turns Patram's readings of one bill into nine checked values. Each is either sure, with reasons, or a question for the person.

The program never makes a value up: amounts are printed on the page or the sum of printed ones, a GST number passes its check
digit, a bill number or date was read the same way more than once.
"""
import re
from datetime import date
from decimal import Decimal

from .books import MONEY, RARE, Bill
from .names import agreed, bare, gap, gst_numbers, small_text
from .reply import to_dict
from .rules import STATE_CODES, clean_id, lines_of, parse_money

FIELDS = ("supplier_gstin", "buyer_gstin", "invoice_no", "invoice_date", *MONEY)
# How many points a value needs. Set on the learning bills only (tools/learn.py), before any locked bill was read.
NEED = {"supplier_gstin": 2.0, "buyer_gstin": 2.0, "invoice_no": 3.0, "invoice_date": 3.0, "books": 10.0, "margin": 1.0}
SPLIT = date(2025, 9, 22)  # since this day the 12% and 28% rates are gone


def money(v):
    return None if v is None else f"{Decimal(v):.2f}"


def answers_of(row):
    untag = lambda v: re.sub(r"</?[a-z_]+>", "", v) if isinstance(v, str) else v  # Patram marks print that is hard to read
    return {k[:-7]: {f: untag(v) for f, v in to_dict(a["reply"]).items()} for k, a in row["asks"].items() if k.endswith("_fields")}


def texts_of(row):
    return [row["asks"][k]["reply"] for k in ("top_copy", "low_copy") if k in row["asks"]]


ALIKE = str.maketrans("OQDILTSBZGU", "00011158260")  # letters that small OCR mixes up with digits; only used to find a place, never a value


def spot(row, value, field):
    """Where the second reader saw about the same characters: {"part", "box"} in thousandths of that half, or None."""
    fold = lambda s: bare(s).translate(ALIKE)
    if field in MONEY:
        want = {f"{Decimal(value):.2f}", f"{Decimal(value):.2f}".rstrip("0").rstrip(".")}
    elif field == "invoice_date":
        d, m, y = value.split("-")
        want = {d + m + y, d + m + y[2:], y + m + d}
    else:
        want = {fold(value)}
    best = None
    for part in ("top", "low"):
        for x in (x for r in (row.get("small") or {}).get(part, []) for x in r if len(x) == 3):
            text = x[0].replace(",", "") if field in MONEY else fold(x[0])
            for w in want:
                at, miss = text.find(w), 0
                if field in MONEY and (at < 0 or re.search(re.escape(w) + r"[.\d]", text) or re.search(r"[.\d]" + re.escape(w), text)):
                    continue  # part of a longer number
                if at < 0 and len(w) >= 6:
                    miss, at = min((gap(text[i:i + len(w)], w), i) for i in range(max(1, len(text) - len(w) + 1)))
                if at < 0 or miss > len(w) // 5:
                    continue
                score = -4 * miss + 2 * (part == ("low" if field in MONEY else "top")) + (x[2][1] / 1000 if field in MONEY else 0)
                if best is None or score > best[0]:
                    x0, y0, x1, y1 = x[2]
                    n, wide = max(len(text), 1), x1 - x0  # a long line: only the share that holds the value
                    best = score, {"part": part, "box": [round(x0 + wide * at / n), y0, round(x0 + wide * min(n, at + len(w)) / n), y1]}
    return best and best[1]


def amounts_in(text):
    return {Decimal(x) for x in re.findall(r"(?<![\d.])\d+\.\d\d(?!\d)", text.replace(",", ""))}


GOES_ON = re.compile(r"(?i)(?<![a-z])(?:contin\w*|cont'?d\b)(?!\W*(?:page\W*)?(\d+)\s*of\s*\1\b)|carried (?:over|forward)")
SUMS = re.compile(r"(?i)(?:total|payable|rupees|round(?:ed)?\s*off|net\s*am\w*|amount in words)[^\n]*\d|\b(?:rupees|hundred|thousand)\b[^\n]*\bonly\b")


def more_pages(row):
    """The bill goes on behind this page and its sums are not here: a reader sees "continued", and none sees a line with a total."""
    copies = [row["asks"][k]["reply"] for k in ("top_copy", "low_copy") if k in row["asks"]]
    small = small_text(row)
    return any(GOES_ON.search(t) for t in (*copies, small)) and not any(SUMS.search(x) for t in copies for x in lines_of(t)) and not SUMS.search(small)


def doubts(row, best, bill):
    """Printed amounts of the winning set in which the second reader saw one other digit: {what Patram wrote: what the second reader saw}.
    The arithmetic has some play (651.12 or 651.14 at 18%; a sum rounded to a rupee), so then a person decides."""
    seen = set(re.findall(r"(?<!\d)\d+\.\d\d(?!\d)", small_text(row).replace(",", "")))
    out = {}
    room = {best.half: "1", best.igst: "1", best.taxable: "50", best.total: "1000"} | {s[1]: "50" for s in best.slabs} | {s[2]: "1" for s in best.slabs}
    for v, far in room.items():
        text = f"{v:.2f}"
        if (v in bill.at or v in bill.net) and text not in seen:
            for x in seen:
                if len(x) == len(text) and sum(p != q for p, q in zip(x, text)) == 1 and abs(Decimal(x) - v) <= Decimal(far) and Decimal(x) not in bill.at:
                    out[text] = x
    return out


def check(row, own=None, known=()):
    """row: one line written by bahi.reader. own: the firm's GST number. known: suppliers' numbers from earlier bills."""
    answers, texts = answers_of(row), texts_of(row)
    out = {"id": row.get("id"), "read_sec": row.get("sec", {}).get("all"), "fields": {}, "slabs": [], "notes": []}

    def put(field, value, sure, why, choices=()):
        out["fields"][field] = {"value": value, "sure": bool(sure), "why": list(why), "choices": [c for c in dict.fromkeys(choices) if c and c != value][:4],
                                "spot": spot(row, value, field) if value else None, "by": "program"}

    for role, (v, points, why, choices) in gst_numbers(row, answers, own, known).items():
        put(role, v, points >= NEED[role], why, choices)
    for f in ("invoice_no", "invoice_date"):
        v, points, why, choices = agreed(row, answers, f)
        put(f, v, points >= NEED[f], why, choices)
    direct = [{k: parse_money(a.get(k)) for k in MONEY} for a in answers.values()]
    bill = Bill(texts, direct, [x["reply"] for x in row.get("closer") or () if x["kind"] == "sums"], amounts_in(small_text(row)), small_text(row))
    if more_pages(row):
        for k in MONEY:
            put(k, None, True, ["this page ends with \"continued\" and carries no total"])
        out["points"] = 0
        out["notes"] = renote(out, own)
        return out
    ways = bill.solutions()
    paid = {a["grand_total"] for n, a in zip(answers, direct) if n != "top" and a["grand_total"] is not None}
    page = next((a["grand_total"] for n, a in zip(answers, direct) if n == "page"), None)
    for w in ways:  # the total must be named for the whole page: the upper half alone may name the sum of one line
        w.whole = any(abs(x - w.total) <= 1 for x in paid) or bill.says(w.total)
        w.points -= 0 if w.whole else 3
        if page in bill.at and page > w.total + 1:  # the whole page names a larger printed total: w may be one line, or the larger one an old balance
            w.whole = False
    ways.sort(key=lambda w: (-w.points, -w.total))
    best = ways[0] if ways else None
    if best and best.points >= NEED["books"] / 2:
        rates_known = all(s[0] not in RARE for s in best.slabs)
        odd = doubts(row, best, bill)
        paise = best.total != best.total.to_integral_value()  # nearly every bill is paid in whole rupees
        for k, v in best.values().items():
            other = [w for w in ways[1:] if w.values()[k] != v]
            margin = best.points - other[0].points if other else 99
            put(k, money(v), best.points >= NEED["books"] and margin >= NEED["margin"] and rates_known and best.whole and not best.loose and not (best.rough and k == "taxable_value") and not (best.bent and k in ("cgst", "sgst")) and not (paise and k == "grand_total") and not (odd and k not in ("igst", "grand_total") or money(v) in odd),
                best.why + ([f"for the whole page Patram names another total: {page}"] if not best.whole and page in bill.at and page > best.total + 1 else []) + [f"the second reader sees {b} instead of {a}" for a, b in odd.items()] + (["nearly all bills are paid in whole rupees; this total has paise"] if paise and k == "grand_total" else []),
                [odd.get(money(v))] + ([money(best.total.to_integral_value())] if paise and k == "grand_total" else []) + ([money(page)] if k == "grand_total" and not best.whole and page in bill.at else []) + ([money(w.values()[k]) for w in other[:3]] if margin < 4 or odd or not best.whole else []))
        out["slabs"] = [{"rate": str(r), "taxable": money(t), "tax": money(x)} for r, t, x in best.slabs]
        out["points"] = best.points
    else:
        fix = bill.repairs()
        for k in MONEY:
            seen = [money(a[k]) for a in direct if a[k] is not None]
            v = seen[0] if seen else None
            put(k, v, False, ["the amounts on this bill do not add up as they were read"], seen + [money(s.values()[k]) for _, _, _, s in fix[:2]])
        out["points"] = best.points if best else 0
    out["notes"] = renote(out, own)
    return out


def renote(bill, own=None):
    """Remarks for the firm. They never change a value."""
    f = {k: (bill["fields"].get(k) or {}).get("value") for k in FIELDS}
    tax = sum((Decimal(f[k]) for k in ("cgst", "sgst", "igst") if f[k]), Decimal(0))
    notes = []

    def note(kind, text, rupees=None):
        notes.append({"kind": kind, "text": text, "rupees": money(rupees) if rupees else None})

    if tax and own and f["buyer_gstin"] and clean_id(f["buyer_gstin"]) != clean_id(own):
        note("other_buyer", f"The bill carries another firm's GST number, {f['buyer_gstin']}. Your firm gets no tax credit for it. Ask the supplier for a corrected bill.", tax)
    elif tax and not f["buyer_gstin"] and (bill["fields"].get("buyer_gstin") or {}).get("sure"):
        note("no_buyer_gstin", "The bill does not carry your GST number. The supplier will report it as a sale to an unregistered buyer, and the tax credit is lost. Ask for a corrected bill.", tax)
    if f["grand_total"] is None and (bill["fields"].get("grand_total") or {}).get("sure"):
        note("more_pages", "This is not the last page of the bill: it ends with \"continued\" and carries no total. Add the page with the total as well, or this bill counts with zero rupees.")
    s = f["supplier_gstin"]
    if s and s[:2] in STATE_CODES and f["buyer_gstin"]:
        same = s[:2] == f["buyer_gstin"][:2]
        if same and f["igst"] and Decimal(f["igst"]) and not (f["cgst"] and Decimal(f["cgst"])):
            note("igst_inside", "Both firms are in the same state, but the bill charges IGST. That is only right when the goods went to another state.")
        if not same and f["cgst"] and Decimal(f["cgst"]):
            note("cgst_across", f"The supplier is in {STATE_CODES[s[:2]]} and the buyer in {STATE_CODES.get(f['buyer_gstin'][:2], 'another state')}, but the bill charges CGST and SGST instead of IGST.")
    if f["invoice_date"]:
        d, m, y = map(int, f["invoice_date"].split("-"))
        day = date(y, m, d)
        if day >= SPLIT and any(x["rate"] in ("12", "28") for x in bill["slabs"]):
            note("old_rate", "The bill uses a 12% or 28% rate. These rates ended on 22 September 2025 for almost all goods.")
        if day > date.today():
            note("future", "The date on the bill lies in the future.")
    if not s and tax:
        note("no_supplier_gstin", "No GST number of the supplier was found. Without it there is no tax credit.", tax)
    return notes
