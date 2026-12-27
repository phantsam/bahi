"""Works out the amounts of a GST bill from the bill's own arithmetic.

Patram copies the page. A bill repeats itself: taxable value x rate = tax, CGST = SGST, the rates add up, and taxable
value + taxes, rounded to a rupee, is what must be paid. This module looks for the set of printed numbers that fits all of
that at once. It never makes up a number: a value is printed on the page or the sum of printed values, and says which.
"""
import re
from bisect import bisect_left, bisect_right
from dataclasses import dataclass, field, replace
from decimal import ROUND_HALF_UP, Decimal
from itertools import combinations

from bahi.rules import lines_of, near_misses, page_numbers, page_words

D = Decimal
RATES = [D(r) for r in ("5", "12", "18", "28", "40")]  # 12 and 28 until September 2025, 40 since then
RARE = [D(r) for r in ("0.25", "1", "1.5", "3", "6", "7.5")]  # gold, stones, exports, homes, old works contracts
CENT = D("0.01")
MONEY = ("taxable_value", "cgst", "sgst", "igst", "grand_total")
WORDS = {  # words that name an amount on Indian bills
    "taxable_value": r"taxable|tax\s*able|assess|sub\s*-?total|goods value|basic",
    "cgst": r"c\s*\.?gst|central tax", "sgst": r"s\s*\.?gst|state tax|utgst", "igst": r"i\s*\.?gst|integrated",
    "less": r"disc|less|\bds\.? ?am", "tax": r"gst|tax|vat", "grand_total": r"grand|net\b|total|payable|to pay|bill am|inv\w* (?:am|val)|round(?:ed)? ?total|amount due|\bdbt\b"}


@dataclass
class Number:
    value: Decimal
    row: int
    col: int
    name: str  # printed words that belong to it
    part: int  # which half of the page
    money: bool = True  # printed with paise, or large; a bare 5 or 10 is a count


def cells(line):
    line = line.strip()
    if line.startswith("|"):  # | a | b |
        line = line[1:-1] if line.endswith("|") else line[1:]
    return [c.strip() for c in line.split("|")]


def numbers(texts):
    """All printed amounts with the words in their row and column."""
    found, base = [], 0
    for part, text in enumerate(texts):
        rows = [cells(x) for x in lines_of(text)]
        for i, row in enumerate(rows):
            for j, c in enumerate(row):
                for v, percent in page_numbers(c):
                    if percent or v == 0:
                        continue
                    before = re.split(r"\d[\d,.]*\s*$|" + re.escape(format(abs(v), "f")), c)[0][-40:]
                    above = next((r[j] for r in reversed(rows[max(0, i - 30):i]) if len(r) == len(row) and re.search(r"[A-Za-z]{2}", r[j])), "") if len(row) > 1 else ""
                    left = next((x for x in reversed(row[:j]) if re.search(r"[A-Za-z]{2}", x)), "")
                    found.append(Number(abs(v), base + i, j, " ".join(x for x in (before, above, left[-40:]) if x).lower(), part, v.as_tuple().exponent < 0 or abs(v) >= 100))
        base += len(rows) + 5
    return found


@dataclass
class Books:
    """One way to read the bill, with everything on the page that speaks for it."""
    taxable: Decimal
    half: Decimal  # CGST = SGST; zero when IGST applies
    igst: Decimal
    total: Decimal
    slabs: list = field(default_factory=list)  # (rate, taxable, tax at this rate)
    why: list = field(default_factory=list)
    points: float = 0

    @property
    def key(self):
        return self.taxable, self.half, self.igst, self.total

    seen: bool = False  # a direct answer or the amount in words names the same total
    whole: bool = True  # set by the checker
    rough: bool = False  # the taxable value looks like a rounded one
    loose: bool = False  # one more amount between sum and total, and no tax rate or printed taxable value either: that also happens by chance

    def values(self):
        return dict(zip(MONEY, (self.taxable, self.half, self.half, self.igst, self.total)))


class Bill:
    def __init__(self, texts, answers=(), again=()):
        """texts: the copied halves. again: copies of a closer look at some parts. answers: Patram's direct answers, as dictionaries of amounts."""
        self.words = page_words("\n".join(texts))
        self.answers, self.first = answers, len(texts)
        self.index(numbers([*texts, *again]))

    def index(self, nums):
        self.nums, self.at = nums, {}
        for n in self.nums:
            self.at.setdefault(n.value, []).append(n)
        self.sorted = sorted(self.at)
        self.money = [v for v in self.sorted if any(n.money for n in self.at[v])]
        less = [v for v in self.money if self.named(v, "less")]
        self.net = {}  # amount before discount, less a printed discount, for bills that do not print the result
        for a in self.money:
            for d in less:
                if d < a * D("0.6") and self.close(a, d) and a - d not in self.at:
                    self.net[a - d] = (a, d)

    def times(self, v):
        """How often a number is printed. A closer look shows the same print again, so it is counted by itself."""
        parts = [n.part for n in self.at.get(v, ())]
        return max([sum(p < self.first for p in parts), *(parts.count(p) for p in set(parts) if p >= self.first)])

    def near(self, x, tol):
        return self.sorted[bisect_left(self.sorted, x - tol):bisect_right(self.sorted, x + tol)]

    def named(self, v, what):
        return any(re.search(WORDS[what], n.name) for n in self.at.get(v, ()))

    def slabs(self):
        """Printed pairs of taxable value and tax that fit a GST rate: (rate, taxable, half tax, full tax, how the tax is printed)."""
        out = []
        for t in [*(v for v in self.money if v >= 1), *self.net]:
            for r in RATES + RARE:
                full = t * r / 100
                tol = D("0.02") + (full * D("0.0004")).min(D("0.06"))
                if full < D("0.05"):
                    continue
                for c in self.near(full / 2, tol):
                    if self.close(t, c):
                        out.append((r, t, c, 2 * c, "half"))
                for c in self.near(full, tol):
                    if self.close(t, c):
                        out.append((r, t, None, c, "full"))
        return out

    def close(self, a, b):
        """Both stand within a few rows of each other."""
        a = self.net[a][0] if a in self.net and a not in self.at else a
        return any(abs(x.row - y.row) <= 9 for x in self.at[a] for y in self.at[b])

    def totals(self, exact):
        """Printed numbers that can be the amount to pay when the sums give `exact`: (number, difference, how)."""
        out = []
        for g in self.near(exact, D("1.00")):
            d = g - exact
            if abs(d) <= D("0.02"):
                out.append((g, d, "exact"))
            elif g == g.to_integral_value() and abs(d) <= D("0.52"):
                out.append((g, d, "rounded"))
            elif g == g.to_integral_value() and any(abs(abs(d) - a) <= CENT for a in self.at):
                out.append((g, d, "rounded"))
        for a in self.sorted:  # one more printed amount between the sum and the total: freight, credit note, TCS, discount
            if a >= 1 and a < exact and any(re.search(r"c\.?n\b|cr\w* ?note|credit|tcs|freight|other|less|adjust|packing|courier|cartage|cess|disc", n.name) for n in self.at[a]):
                for s in (a, -a):
                    for g in self.near(exact + s, D("0.52")):
                        if g != a and (g == g.to_integral_value() or abs(g - exact - s) <= D("0.02")) and self.named(g, "grand_total"):
                            out.append((g, g - exact - s, f"{'plus' if s > 0 else 'less'} {a}"))
        return out

    def solutions(self):
        slabs, found = self.slabs(), {}
        # one rate, or several rates whose printed values add up; then any printed pair of equal taxes
        by_rate = {}
        for s in slabs:
            if s[0] in RATES:
                by_rate.setdefault(s[0], []).append(s)
        single = [([s], s[1], s[3]) for s in slabs]
        many = []
        for k in (2, 3, 4):
            for rates in combinations(sorted(by_rate), k):
                combos = [[]]
                for r in rates:  # the largest value at each rate is the sum of that rate; smaller ones are single lines
                    pool = sorted({(s[1], s[4]): s for s in by_rate[r]}.values(), key=lambda s: -s[1])[:8]
                    combos = [c + [s] for c in combos for s in pool if not c or c[0][4] == s[4]]
                many += [(c, sum(s[1] for s in c), sum(s[3] for s in c)) for c in combos]
        for used, t, full in single + many:
            for g, d, how in self.totals(t + full):
                self.add(found, used, t, full, g, d, how)
        twice = [v for v in self.money if self.times(v) > 1 or self.named(v, "cgst") or self.named(v, "sgst")]
        for c in twice:
            for t in [v for v in self.money if c * 5 <= v <= c * 900 and (self.named(v, "taxable_value") or self.named(v, "grand_total") or self.times(v) > 1)] + [v for v in self.net if c * 5 <= v <= c * 900]:
                for g, d, how in self.totals(t + 2 * c):
                    self.add(found, [], t, 2 * c, g, d, how)
        for x in [v for v in self.sorted if self.named(v, "igst")]:
            for t in [v for v in self.sorted if x * D("2.4") <= v <= x * 450 and self.named(v, "taxable_value")]:
                for g, d, how in self.totals(t + x):
                    self.add(found, [], t, x, g, d, how, igst=True)
        for b in [b for b in found.values() if b.total != b.total.to_integral_value()]:  # what is paid is the rounded total, if the bill shows both
            g = b.total.to_integral_value(ROUND_HALF_UP)
            r = found.get((*b.key[:3], g))
            if r:
                r.points = max(r.points, b.points + (2 if r.points >= b.points - 4 else -2))
            elif g in self.words or any(a.get("grand_total") == g for a in self.answers):
                found[(*b.key[:3], g)] = replace(b, total=g, points=b.points + 0.5, why=b.why[:-1] + [b.why[-1].replace(" is the printed total", f", rounded to {g}")])
        every = list(found.values())
        for a in every:  # a part of the bill also adds up in itself; the whole bill contains it
            part = set(a.slabs)
            if any(part < set(b.slabs) and b.total > a.total and b.points >= a.points - 6 for b in every if len(b.slabs) > len(part) > 0):
                a.points -= 8
        return sorted(every, key=lambda b: (-b.points, -b.total))

    def add(self, found, used, t, full, g, d, how, igst=None):
        half = (full / 2).quantize(CENT, ROUND_HALF_UP)
        if t in self.net and t not in self.at and (self.net[t][0] == g or self.net[t][1] in (full, half)):
            return  # total less tax, plus tax, is the total: that proves nothing
        if igst is None:
            printed = [v for v in (full, *[s[3] for s in used if s[4] == "full"]) if v in self.at]
            igst = any(self.named(v, "igst") and not self.named(v, "cgst") for v in printed) and not (half in self.at and (self.named(half, "cgst") or self.named(half, "sgst")))
        b = Books(t, D(0) if igst else half, full if igst else D(0), g, [(s[0], s[1], s[3]) for s in used])
        say, p = b.why.append, 0.0
        b.loose = how.startswith(("plus", "less")) and (not used or t in self.net and t not in self.at)
        if used:
            p += 3 if all(s[0] in RATES for s in used) else 1
            if any(s[1] == s[1].to_integral_value() and abs(s[1] * s[0] / 100 - s[3]) > CENT for s in used):
                p, b.rough = p - 2, True  # a rounded taxable value: the exact one stands somewhere else
            say("tax fits " + " and ".join(f"{s[0]}% of {s[1]}" for s in used))
        tax = full if igst else half
        if tax in self.at:
            p += 1
            if self.named(tax, "igst" if igst else "cgst") or self.named(tax, "igst" if igst else "sgst"):
                p += 2
                say(f"{tax} is printed as {'IGST' if igst else 'CGST and SGST'}")
            if not igst and self.times(tax) > 1:
                p += 1
        elif full in self.at and self.named(full, "tax"):
            p += 1.5
            say(f"{full} is printed as the whole GST")
        if len(used) > 1:
            p += len(used) - 1
        if t in self.net:
            p += 1.5
            say("{} less {} = {}".format(*self.net[t], t))
        if t in self.at:
            p += 1 + (1 if self.named(t, "taxable_value") else 0)
        if self.named(g, "grand_total"):
            p += 2
        if how == "exact":
            p += 2
        elif how == "rounded":
            p += 1.5 + (1 if abs(d) in self.at else 0)
            if any(abs(v - t - full) <= D("0.02") for v in self.near(t + full, D("0.02"))):
                p += 2.5  # printed before and after rounding: the rounded one is paid
        else:
            p += 0.5
        say(f"{t} + {full} = {t + full}" + (f", {how}," if how.startswith(("plus", "less")) else "") + (f", rounded to {g}" if g != t + full else " is the printed total"))
        if g.to_integral_value(ROUND_HALF_UP) in self.words or int(g) in self.words:
            p += 3
            say("the total agrees with the amount in words")
        for a in self.answers:
            p += 1.0 * (a.get("grand_total") == g) + 0.5 * (a.get("taxable_value") == t) + 0.5 * (a.get("igst" if igst else "cgst") == tax)
        b.points = p
        b.seen = any(a.get("grand_total") is not None and abs(a["grand_total"] - g) <= 1 for a in self.answers) or int(g) in self.words
        if b.key not in found or found[b.key].points < p:
            found[b.key] = b

    def repairs(self, limit=6):
        """When nothing fits: which single misread digit would make the bill add up? Only ever offered as a suggestion."""
        out = []
        for n in {v for v in self.sorted if v >= 10 and (self.named(v, "grand_total") or self.named(v, "taxable_value") or self.named(v, "tax"))}:
            for m in near_misses(n):
                if m in self.at or m <= 0:
                    continue
                b = Bill.__new__(Bill)
                b.words, b.answers, b.first = self.words, self.answers, self.first
                b.index([Number(m, x.row, x.col, x.name, x.part, x.money) if x.value == n else x for x in self.nums])
                for s in b.solutions()[:1]:
                    if m in s.key or any(m in (x[1], x[2]) for x in s.slabs):
                        out.append((s.points, n, m, s))
        return sorted(out, key=lambda x: -x[0])[:limit]
