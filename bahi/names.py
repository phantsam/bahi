"""GST numbers, bill number and date: several independent readings must agree, and a GST number must pass its own check digit."""
import re
from collections import Counter

from .rules import STATE_CODES, clean_id, gstin_check_digit, gstin_problem, parse_date

LETTER = dict(zip("0156782", "OISGTBZ"))
DIGIT = dict(zip("OQDILSGTBZ", "0001156782"))
SHAPE = "99AAAAA9999A*Z*"
GST_WORD = re.compile(r"(?i)g\s*\.?s\s*\.?t\s*\.?\s*(?:i\s*\.?n|no)?|gstin")


def repaired(s):
    """A 15 character GST number with every character of the kind its place demands. Only look-alikes are exchanged."""
    s = re.sub(r"[^0-9A-Z]", "", str(s).upper())
    if len(s) != 15:
        return None
    out = ""
    for c, kind in zip(s, SHAPE):
        if kind == "9" and not c.isdigit():
            c = DIGIT.get(c)
        elif kind == "A" and not c.isalpha():
            c = LETTER.get(c)
        elif kind == "Z":
            c = "Z" if c in "Z27" else None
        if c is None:
            return None
        out += c
    return out if out[:2] in STATE_CODES else None


def in_text(text):
    """GST numbers printed in a text, also with a space inside or a look-alike character."""
    flat = re.sub(r"<[^<>]*>", " ", text).upper()
    out = []
    for m in re.finditer(r"(?<![0-9A-Z])[0-9OIQSB]{2}(?:[ .-]?[0-9A-Z]){13}(?![0-9A-Z])", flat):
        g = repaired(m.group(0))
        if g:
            out.append(g)
    return out


def bare(s):
    return re.sub(r"[^0-9A-Z]", "", str(s).upper())


def small_text(row, parts=("top", "low")):
    return "\n".join(" ".join(t for t, _ in r) for p in parts for r in row.get("small", {}).get(p, []))


def gst_numbers(row, answers, own=None):
    """(supplier, buyer), each as (value, points, reasons). own: the firm's GST number, if it was entered once."""
    votes, how = Counter(), {}
    copies = "\n".join(row["asks"][k]["reply"] for k in ("top_copy", "low_copy") if k in row["asks"])
    small = bare(small_text(row))

    def vote(g, source, weight):
        if g:
            if (g, source) not in how:
                votes[g] += weight
            how[g, source] = True

    for name, a in answers.items():
        for role in ("supplier_gstin", "buyer_gstin"):
            vote(repaired(a.get(role) or ""), "answer " + name, 1)
    for g in in_text(copies):
        vote(g, "copy", 1)
    out = {}
    valid = [g for g in votes if gstin_problem(g) is None]
    for g in valid:
        if g in small:
            vote(g, "small", 1.5)
    role = {"supplier_gstin": Counter(), "buyer_gstin": Counter()}
    for name, a in answers.items():
        for r in role:
            g = repaired(a.get(r) or "")
            if g in valid:
                role[r][g] += 1
    if own:
        for r in role:
            role[r].pop(own, None)
        if own in valid:
            role["buyer_gstin"][own] = 9
    order = in_text(copies)
    sup = [g for g in valid if g != own]
    best = max(sup, key=lambda g: (role["supplier_gstin"][g] - role["buyer_gstin"][g], votes[g], -order.index(g) if g in order else -99), default=None)
    out["supplier_gstin"] = best
    rest = [g for g in valid if g != best]
    out["buyer_gstin"] = own if own in valid else max(rest, key=lambda g: (role["buyer_gstin"][g], votes[g]), default=None)
    found = {}
    for r, g in out.items():
        raw = next((a.get(r) for a in answers.values() if a.get(r)), None)
        if g:
            n = [s for (x, s) in how if x == g]
            found[r] = (g, votes[g], [f"the check digit is right; read the same way {len(n)} times" + (", also by the second reader" if "small" in n else "")])
        elif r == "supplier_gstin":
            bad = Counter(filter(None, (repaired(a.get(r) or "") for a in answers.values()))).most_common(1)
            v = bad[0][0] if bad else (clean_id(raw) if raw and len(bare(raw)) >= 12 else None)
            found[r] = (v, 0, [gstin_problem(v) if v else "no GST number was read"])
        else:
            found[r] = (None, 0, ["no GST number of the buyer was read"])
    return found


def agreed(row, answers, field):
    """Bill number or date: (value, points, reasons)."""
    copies = "\n".join(re.sub(r"<[^<>]*>", " ", row["asks"][k]["reply"]) for k in ("top_copy", "low_copy") if k in row["asks"])
    small = small_text(row)
    form = (lambda v: parse_date(v)) if field == "invoice_date" else clean_id
    votes, first = Counter(), {}
    for name, a in answers.items():
        v = a.get(field)
        k = form(v) if v else None
        if k:
            votes[k] += {"page": 1.2, "top": 1.1}.get(name, 0.6)
            first.setdefault(k, str(v))
    if not votes:
        return None, 0, ["not read"]
    best = {}
    for k, n in votes.items():
        v, why = first[k], [f"{sum(1 for a in answers.values() if a.get(field) and form(a[field]) == k)} answers agree"]
        if bare(v) in bare(copies):
            n += 1
            why.append("it stands in the copied text")
        if len(bare(v)) >= 3 and bare(v) in bare(small):
            n += 1.5
            why.append("the second reader sees the same characters")
        best[k] = (n, v, why)
    k = max(best, key=lambda k: best[k][0])
    n, v, why = best[k]
    rival = max((b[0] for q, b in best.items() if q != k), default=0)
    return (k if field == "invoice_date" else v), n - 0.5 * rival, why
