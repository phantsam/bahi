"""GST numbers, bill number and date: several independent readings must agree, and a GST number must pass its own check digit."""
import re
from collections import Counter
from itertools import product

from .rules import STATE_CODES, gstin_check_digit, gstin_problem, parse_date

LETTER = dict(zip("0156782", "OISGTBZ"))
DIGIT = dict(zip("OQDILSGTBZ", "0001156782"))
SHAPE = "99AAAAA9999A*Z*"
ALIKE = ["0ODQ", "1I", "2Z", "5S", "6G", "8B", "MNHW", "EF", "PFR", "UVY", "CG", "38", "17T", "4A", "KX"]  # often taken for each other
GST_WORD = r"g\s*\.?\s*s\s*\.?\s*t\s*\.?\s*(?:t?in|no|number|#)?"
NUMBER_WORD = r"(?:inv(?:oice)?|bill|memo|doc(?:ument)?|receipt)\s*\.?\s*(?:no|num(?:ber)?|#)"
DATE_WORD = r"(?:inv(?:oice)?|bill)?\s*\.?\s*(?<!due )(?<!exp )(?:date|dt)"
DAY = r"(\d{1,2}[-/. ]\d{1,2}[-/. ]\d{2,4}|\d{1,2}[-/. ]?[A-Za-z]{3,9}[-/. ]?\d{2,4}|\d{4}-\d\d-\d\d)"
OTHER_DAY = re.compile(r"(?i)(?:\bprint(?:ed)?|\bdue|\bexp(?:iry)?|\border|\bp\.?o|\bchallan|\back\w*|\be-?way\w*|\bdeliver\w*|\bvalid\w*|\bupto|\btill)\W*(?:bill|no)?\W*(?:[o0]n|date|dt|dated)?\W*$")  # days of something else
CERTAIN = 0.75  # Patram's own certainty that a bill number or date needs, at its least certain character, in the best of its readings
AFTER_DATE_WORD, AFTER_NUMBER_WORD = (re.compile(r"(?i)(?<![A-Za-z])" + word + r"\s*\.?\s*[:|\-.\s]{0,4}\s*" + what)
                                      for word, what in ((DATE_WORD, DAY), (NUMBER_WORD, r"([0-9A-Z][0-9A-Z/\-]*(?: ?[/\-] ?[0-9A-Z]+)*)")))


def bare(s):
    return re.sub(r"[^0-9A-Z]", "", str(s or "").upper())


def repaired(s):
    """A 15 character GST number with every character of the kind its place demands. Only look-alikes are exchanged."""
    s, out = bare(s), ""
    if len(s) != 15:
        return None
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


def after_word(text):
    """What stands behind the word GSTIN, right or wrong."""
    flat = re.sub(r"<[^<>]*>", " ", text)
    out = []
    for m in re.finditer(r"(?i)" + GST_WORD + r"[^0-9A-Za-z\n]{0,6}((?:[0-9A-Z] ?){13,24})", flat):
        s = bare(m.group(1))
        if all(DIGIT.get(c, c).isdigit() for c in s[:2]) and "PAN" not in s[2:6]:  # it starts with a state code
            out.append(s[:16] if repaired(s[:15]) is None else s[:15])
    return out


def together(readings, most=3000):
    """Several faulty readings of one GST number, put together character by character. Only a result with a right check digit counts, and only if it is the only one."""
    votes = [Counter() for _ in range(15)]
    for s in readings:
        for i in ([None] if len(s) == 15 else range(15) if len(s) == 14 else []):  # one character missing: try every gap
            t = s if i is None else s[:i] + "?" + s[i:]
            fixed = [c if k == "*" or c == "?" else DIGIT.get(c, c) if k == "9" else "Z" if k == "Z" else LETTER.get(c, c) for c, k in zip(t, SHAPE)]
            good = sum(c == "?" or k == "*" or c.isdigit() == (k == "9") for c, k in zip(fixed, SHAPE))
            if good >= 14:
                for v, c, k in zip(votes, fixed, SHAPE):
                    if c != "?" and (k == "*" or c.isdigit() == (k == "9")):
                        v[c] += 1 if i is None else 0.1
    if not all(votes):
        return []
    size = 1
    for v in votes:
        size *= len(v)
    if size > most:
        return []
    found = []
    for cs in product(*[[c for c, _ in v.most_common()] for v in votes]):
        g = "".join(cs)
        if gstin_problem(g) is None:
            found.append((sum(v[c] for v, c in zip(votes, cs)), g))
    return [g for _, g in sorted(found, reverse=True)]


def one_off(s):
    """GST numbers with a right check digit that differ from s in one character of similar shape. Offered to the person, never taken."""
    g = repaired(s)
    if not g:
        return []
    out = []
    for i, c in enumerate(g):
        for group in ALIKE:
            if c in group:
                out += [x for x in (g[:i] + d + g[i + 1:] for d in group if d != c) if gstin_problem(x) is None]
    fixed = g[:14] + gstin_check_digit(g[:14])
    return list(dict.fromkeys(out + ([fixed] if gstin_problem(fixed) is None else [])))


def copies_of(row):
    return "\n".join(re.sub(r"<[^<>]*>", " ", row["asks"][k]["reply"]) for k in ("top_copy", "low_copy") if k in row["asks"])


def small_text(row, parts=("top", "low")):
    """What the small OCR saw, on the halves and on the enlarged spots of a closer look."""
    return "\n".join([" ".join(x[0] for x in r) for p in parts for r in (row.get("small") or {}).get(p, [])] + [x["small"] for x in row.get("closer") or () if x.get("small")])


def gst_numbers(row, answers, own=None, known=()):
    """{role: (value, points, reasons, choices)} for the supplier and the buyer.
    own: the firm's GST number, if it was entered once. known: GST numbers of suppliers from earlier bills that a person or the program was sure of."""
    votes, how, role = Counter(), {}, {"supplier_gstin": Counter(), "buyer_gstin": Counter()}
    copies, small = copies_of(row), small_text(row)
    closer = "\n".join(x["reply"] for x in row.get("closer") or () if x["kind"] == "gst")

    def vote(g, source, weight):
        if g and (g, source) not in how:
            votes[g] += weight
            how[g, source] = True

    for name, a in answers.items():
        for r in role:
            g = repaired(a.get(r) or "")
            vote(g, name, 1)
            if g:
                role[r][g] += 1
    order = in_text(copies)
    for g in order:
        vote(g, "copy", 1)
    for g in in_text(small):
        vote(g, "small", 1.5)
    for g in in_text(closer):
        vote(g, "closer", 1.5)
    flat = bare(small)
    for g in list(votes):
        if g in flat:
            vote(g, "small", 1.5)
    valid = [g for g in votes if gstin_problem(g) is None]
    for g in valid:  # the closer look saw this number, but for one character
        if (g, "closer") not in how and any(gap(s, g) == 1 for s in after_word(closer)):
            vote(g, "nearly", 1)
        elif (g, "small") in how and not any((g, x) in how for x in (*answers, "copy", "closer")) and any(gap(bare(a.get(r)), g) == 1 for a in answers.values() for r in role):
            vote(g, "almost", 1)  # a sound number from the second reader; Patram wrote one character too many, too few or wrong, and its number is not sound
    for a in answers.values():  # a faulty reading of the same number still tells whose it is
        for r in role:
            s = bare(a.get(r))
            for g in valid:
                if len(s) > 12 and repaired(s) != g and gap(s, g) <= 2:
                    role[r][g] += 1
    if own and (own in valid or own in bare(copies)):
        role["supplier_gstin"].pop(own, None)
        role["buyer_gstin"][own] += 9
        if own not in valid:
            valid.append(own)
            vote(own, "copy", 1)
    found = {}

    def say(g):
        n = [s for x, s in how if x == g and s not in ("nearly", "almost")]
        return ["the check digit is right", f"read the same way {len(n)} times" if len(n) > 1 else "read only once"] + (["the second reader sees the same"] if "small" in n else []) + (["a closer look says the same"] if "closer" in n else ["a closer look differs in one character"] if (g, "nearly") in how else []) + (["Patram's reading differs in one character and has no right check digit"] if (g, "almost") in how else [])

    sup = max((g for g in valid if g != own), key=lambda g: (role["supplier_gstin"][g] - role["buyer_gstin"][g], votes[g], -order.index(g) if g in order else -99), default=None)
    if sup and role["buyer_gstin"][sup] > role["supplier_gstin"][sup]:  # the only number on the page belongs to the buyer
        sup = None
    broken = [bare(a.get("supplier_gstin")) for a in answers.values()] + after_word(copies) + after_word(small) + after_word(closer)
    broken = [s for s in broken if 13 <= len(s) <= 16 and s != own and s not in valid]
    if sup:
        found["supplier_gstin"] = (sup, votes[sup], say(sup), [])
    else:
        close = [k for k in known if any(len(s) in (14, 15, 16) and gap(s, k) <= 2 for s in broken)]
        joined = [g for g in together(broken) if g != own]
        if len(close) == 1:
            found["supplier_gstin"] = (close[0], 2.0, ["badly printed here, but it fits a supplier from earlier bills"], joined[:3])
        elif joined:
            found["supplier_gstin"] = (joined[0], 1.6 if len(joined) == 1 and len(broken) > 2 else 0.5, ["put together from several faulty readings; the check digit is right"], joined[1:4])
        else:
            s = Counter(repaired(b) or b for b in broken).most_common(1)
            v = s[0][0] if s else None
            found["supplier_gstin"] = (v, 0, [gstin_problem(v) if v else "no GST number of the supplier was found"], one_off(v)[:4] if v else [])
    turned = sup and own is None and any(sup in bare(x[0]) and x[2][0] > 500 for r in (row.get("small") or {}).get("top", []) for x in r) \
        and not any(under(stands(row, sup), stands(row, g)) for g in valid if g != sup)
    if turned:
        found["supplier_gstin"] = (sup, 0.5, say(sup) + ["it stands on the right, where most bills print the buyer"], [g for g in valid if g != sup])
    rest = [g for g in valid if g not in (sup, own)]
    buy = own if own in valid else max(rest, key=lambda g: (role["buyer_gstin"][g], votes[g]), default=None)
    if buy:
        foreign = own and buy != own and (buy, "almost") in how  # "this bill is made out to another firm" needs Patram's own reading
        found["buyer_gstin"] = (buy, votes[buy] + (1 if buy == own else -1 if foreign else 0), say(buy), [])
    else:
        first = found["supplier_gstin"][0]
        hint = [s for s in (bare(a.get("buyer_gstin")) for a in answers.values()) if len(s) in (14, 15, 16)] + [s for s in broken if s in bare(copies)]
        hint = [s for s in hint if sum(c.isalpha() for c in s) in range(5, 10) and DIGIT.get(s[0], s[0]).isdigit() and gap(s, first or "") > 5]
        found["buyer_gstin"] = (None, 0 if hint else 2.5, ["something like a GST number of the buyer stands there, but it cannot be read"] if hint else ["no GST number of the buyer on the bill"],
                                list(dict.fromkeys(x for s in hint for x in one_off(s)))[:4])
    if sup and buy and own is None and not turned and (role["supplier_gstin"][buy] or role["buyer_gstin"][sup]):
        turned = True
        found["supplier_gstin"] = (sup, 0.5, say(sup) + ["the readings disagree about which number is the supplier's"], [buy])
    if turned:
        v, _, why, choices = found["buyer_gstin"]
        found["buyer_gstin"] = (v, 0.5, why + ["the two GST numbers of this bill may be the other way round"], [sup, *choices])
    return found


def stands(row, g):
    """Box of a GST number in the upper half, as the second reader saw it, or None."""
    for r in (row.get("small") or {}).get("top", []):
        for x in (x for x in r if len(x) == 3):
            s = bare(x[0])
            if g in s or len(s) >= 14 and min(gap(s[i:i + 15], g) for i in range(max(1, len(s) - 14))) <= 2:
                return x[2]


def under(a, b):
    """b stands two to twelve lines below a: from whom above, to whom below. Side by side, the supplier is on the left."""
    return b is not None and 2 * (a[3] - a[1]) < b[1] - a[1] < 12 * (a[3] - a[1])


def gap(a, b):
    """Number of changed, missing or extra characters."""
    last = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        now = [i]
        for j, y in enumerate(b, 1):
            now.append(min(last[j] + 1, now[-1] + 1, last[j - 1] + (x != y)))
        last = now
    return last[-1]


def number(s):
    """A bill number without "/Credit" and the like behind it."""
    s = re.sub(r"\s+", " ", str(s)).strip(" :.-|")
    return re.sub(r"(?i)\s*[/(|-]?\s*\b(credit|cash|debit|original|duplicate)\b.*$", "", s).strip(" :/.-") or None


def token(v, text):
    """How v stands in a text: 2 as a whole, 1 as a part of something longer, 0 not at all. Spaces do not matter."""
    parts = re.findall(r"[0-9A-Z]+", v.upper())
    if not parts:
        return 0
    body = r"[\s/.\-]*".join(map(re.escape, parts))
    if re.search(r"(?<![0-9A-Z])(?<![0-9A-Z][/\-])" + body + r"(?![0-9A-Z]|[/\-][0-9])", text.upper()):
        return 2
    return 1 if re.search(body, text.upper()) else 0


def like(text, v):
    """Words of a text that differ from v only in characters of the same shape."""
    fold = lambda s: "".join(DIGIT.get(c, c) for c in bare(s))
    return [w for w in dict.fromkeys(re.findall(r"[0-9A-Za-z][0-9A-Za-z/\-]*", text)) if len(bare(w)) == len(bare(v)) and bare(w) != bare(v) and fold(w) == fold(v)]


def no_bill_number(v, text):
    """A phone, licence or tax number that Patram took for the bill number: the word before it says what it is."""
    body = r"[\s/.\-]*".join(map(re.escape, re.findall(r"[0-9A-Z]+", v.upper())))
    kinds = r"(?:\bmo\w*|\bph\w*|\btel\w*|\bcontact|\bd\s*\.?\s*l\.?|\blic\w*|\bpan|\ba/?c|\bfssai|\bgst\w*|\bhsn)[ .:]*(?:no|num\w*|code|#)?[ .:\-]*"
    return bool(body) and re.search(r"(?i)" + kinds + body, text) is not None


def other_day(v, text):
    """Wherever this day stands on the page, the words before it say that it is not the day of the bill: printed on, due date."""
    body = r"[\s/.\-]*".join(map(re.escape, re.findall(r"[0-9A-Z]+", re.sub(r"<[^<>]*>", "", v.upper()))))
    found = [text[max(0, m.start() - 30):m.start()] for m in re.finditer(body, text.upper())] if body else []
    return bool(found) and all(OTHER_DAY.search(x) for x in found)


def certainty(v, row):
    """How certain Patram was of v at its least certain character, in the best of its readings. 1 when that was not written down."""
    body = r"[\s/.\-]*".join(map(re.escape, re.findall(r"[0-9A-Z]+", v.upper())))
    asked = [a for a in [*row["asks"].values(), *(x for x in row.get("closer") or ())] if "unsure" in a] if body else []
    return max((min((p for s, e, p in a["unsure"] if s < m.end() and e > m.start()), default=1.0) for a in asked for m in re.finditer(body, a["reply"].upper())), default=1.0)


def longer(v, row, answers):
    """Other readings of a bill number that hold v and more: one of the two is cut short, by a line break, a stamp or the edge."""
    copies, small, k, out = copies_of(row), small_text(row), bare(v), []
    texts = [copies, small] + [x["reply"] for x in row.get("closer") or () if x["kind"] == "invoice_no"]
    said = [a.get("invoice_no") for a in answers.values()] + [m.group(1) for t in texts for m in list(AFTER_NUMBER_WORD.finditer(t))[:1]]
    for s in (number(s) for s in said if s):
        w = bare(s)
        if w.startswith(k) and len(w) > len(k) + 3 and gap(w[len(k):], "CREDIT") <= 3:  # the word "Credit" behind the number, badly read
            continue
        if len(w) == len(k) + 1 and s[0].islower():  # a dot or colon before the number, read as a letter
            continue
        if w != k and len(k) > 2 and (w.startswith(k) or w.endswith(k)) and not no_bill_number(s, copies + "\n" + small):
            out.append(s)
    return list(dict.fromkeys(out))


def same_seen(v, small):
    """The second reader sees the same bill number, in one piece or broken over two lines at a dash or slash."""
    if bare(v) in bare(small):
        return True
    head, _, tail = re.sub(r"[^0-9A-Z]+", "-", v.upper()).strip("-").rpartition("-")
    return bool(head and len(tail) > 2 and token(tail, small) == 2 and re.search(r"(?i)" + NUMBER_WORD + r"[\W_]*" + re.escape(head).replace("\\-", r"\W*") + r"[ ]?[/\-]", small))


def agreed(row, answers, field):
    """Bill number or date: (value, points, reasons, choices)."""
    copies, small = copies_of(row), small_text(row)
    day = field == "invoice_date"
    form = parse_date if day else (lambda v: bare(number(v) or "") or None)
    votes, first, who = Counter(), {}, {}

    def vote(v, weight, source):
        k = form(v) if v else None
        if k and (not other_day(str(v), copies + "\n" + small) if day else re.search(r"\d", k) and not (re.fullmatch(DAY, str(v).strip()) and parse_date(v)) and not no_bill_number(str(v), copies + "\n" + small)):
            votes[k] += weight
            who.setdefault(k, []).append(source)
            if k not in first or len(number(v) or "") > len(first[k]):
                first[k] = number(v) if not day else str(v)

    for name, a in answers.items():
        vote(a.get(field), {"page": 1.2, "top": 1.1}.get(name, 0.6), "answer")
    for text, weight in ((copies, 1.0), (small, 0.8)):
        for m in list((AFTER_DATE_WORD if day else AFTER_NUMBER_WORD).finditer(text))[:1]:
            vote(m.group(1), weight, "label")
    if not votes:
        return None, 0, ["not found on the bill"], []
    best = {}
    for k, n in votes.items():
        v, why = first[k], [f"{len(who[k])} readings agree" if len(who[k]) > 1 else "read only once"]
        seen = [token(v, copies), token(v, small)]
        if seen[0] == 2:
            n += 1
            why.append("it stands in the copied text")
        elif seen[0] == 1:
            n -= 0.5
        if seen[1] == 2 and len(bare(v)) >= 2:
            n += 1.5
            why.append("the second reader sees the same")
        if any(token(v, x["reply"]) == 2 or day and form(v) in map(parse_date, re.findall(DAY, x["reply"])) for x in row.get("closer") or () if x["kind"] == field):
            n += 1.5
            why.append("a closer look says the same")
        best[k] = (n, v, why)
    k = max(best, key=lambda k: best[k][0])
    n, v, why = best[k]
    twins = [] if day else [x for x in like(small, v) if x not in copies]
    if twins:  # 1 or I, 0 or O: the two readers differ in a character that looks the same
        n = min(n, 2)
        why.append("the second reader sees a similar character instead")
    others = sorted((b for q, b in best.items() if q != k), key=lambda b: -b[0])
    n -= 0.5 * others[0][0] if others else 0
    more = [] if day else longer(v, row, answers)
    if more:
        n = min(n, 2)
        why.append(f"another reading is longer: {more[0]}")
    letters = [x for x in row.get("closer") or () if x["kind"] == "letters" and bare(x["value"]) == bare(v)] if not day else []
    for one, other, p in (a for x in letters for a in x["alike"] if a[2] > 0.05):  # both readers write the digit, but the second one nearly wrote the letter
        n = min(n, 2)
        why.append(f"the second reader hesitates between {one} and {other}")
    seen = {parse_date(x) for x in re.findall(DAY, small)} - {None} if day else set()
    other = [d for d in seen if k not in seen and sum(a != b for a, b in zip(d, k)) == 1]
    if other:
        n = min(n, 2)
        why.append(f"the second reader sees {other[0]} instead of {k}")
    if (p := certainty(v, row)) < CERTAIN:
        n = min(n, 2)
        why.append(f"Patram itself is only {100 * p:.0f}% certain of one character")
    if not day and not same_seen(v, small):  # a bill number has no arithmetic and no check digit: two different readers must see the same
        n = min(n, 2)
        why.append("the second reader does not see the same characters")
    return (k if day else v), n, why, other + more[:2] + [parse_date(b[1]) if day else b[1] for b in others[:3]] + twins[:2]
