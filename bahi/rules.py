"""GST numbers, amounts, dates and printed lines: small exact helpers. Taken from the Track 3 project Gawah."""
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation

STATE_CODES = {
    "01": "Jammu and Kashmir", "02": "Himachal Pradesh", "03": "Punjab", "04": "Chandigarh",
    "05": "Uttarakhand", "06": "Haryana", "07": "Delhi", "08": "Rajasthan", "09": "Uttar Pradesh",
    "10": "Bihar", "11": "Sikkim", "12": "Arunachal Pradesh", "13": "Nagaland", "14": "Manipur",
    "15": "Mizoram", "16": "Tripura", "17": "Meghalaya", "18": "Assam", "19": "West Bengal",
    "20": "Jharkhand", "21": "Odisha", "22": "Chhattisgarh", "23": "Madhya Pradesh", "24": "Gujarat",
    "25": "Daman and Diu", "26": "Dadra and Nagar Haveli and Daman and Diu", "27": "Maharashtra",
    "28": "Andhra Pradesh (old)", "29": "Karnataka", "30": "Goa", "31": "Lakshadweep", "32": "Kerala",
    "33": "Tamil Nadu", "34": "Puducherry", "35": "Andaman and Nicobar Islands", "36": "Telangana",
    "37": "Andhra Pradesh", "38": "Ladakh", "97": "Other Territory",
}
ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
GSTIN = re.compile(r"\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]")


def gstin_check_digit(first14):
    """Official mod-36 check character for the first 14 characters."""
    total = 0
    for i, ch in enumerate(first14):
        p = ALPHABET.index(ch) * (1 + i % 2)
        total += p // 36 + p % 36
    return ALPHABET[(36 - total % 36) % 36]


def clean_id(s):
    """Upper case without spaces, for GSTINs and invoice numbers."""
    return re.sub(r"\s+", "", str(s)).upper() if s not in (None, "") else None


def gstin_problem(g):
    """None when the GSTIN is valid, else the reason in plain words."""
    g = clean_id(g)
    if not g:
        return "no GSTIN was read"
    if len(g) != 15:
        return f"a GSTIN has 15 characters, this has {len(g)}"
    if not GSTIN.fullmatch(g):
        return "letters and digits are not in the GSTIN pattern"
    if g[:2] not in STATE_CODES:
        return f"{g[:2]} is not a state code"
    if gstin_check_digit(g[:14]) != g[14]:
        return "the check digit does not match, so a character is wrong"
    return None


def parse_money(s):
    """Decimal, or None when the text is not clearly an amount. Never guesses."""
    if s is None:
        return None
    t = str(s).strip()
    t = re.sub(r"^\(\s*(.+?)\s*\)$", r"-\1", t)
    t = re.sub(r"(?i)₹|\brs\.?|\binr\b|/-$", "", t).replace("- ", "-").strip()
    if not re.fullmatch(r"-?(\d+|\d{1,3}(,\d{2,3})*,\d{3})(\.\d{1,2})?", t):
        return None
    try:
        return Decimal(t.replace(",", ""))
    except InvalidOperation:
        return None


def parse_date(s):
    """DD-MM-YYYY, reading numeric dates day first; None when impossible."""
    if not s:
        return None
    t = re.sub(r"<[^<>]*>", "", str(s)).strip()  # Patram marks print that is hard to read with a tag
    t = re.sub(r"(?i)[\s,/|t]*\b\d{1,2}:\d\d(:\d\d)?\s*([ap]\.?m\.?)?$", "", t)  # a time behind the date
    t = re.sub(r"(?<=\d)(?=[A-Za-z]{3})|(?<=[A-Za-z]{3})(?=\d)", "-", t)  # 8.Oct2025
    t = re.sub(r"[\s./,-]+", "-", t).strip("-")
    for f in ("%d-%m-%Y", "%Y-%m-%d", "%d-%b-%Y", "%d-%B-%Y", "%d-%m-%y", "%d-%b-%y"):
        try:
            return datetime.strptime(t, f).strftime("%d-%m-%Y")
        except ValueError:
            pass
    return None


ONES = ("Zero One Two Three Four Five Six Seven Eight Nine Ten Eleven Twelve Thirteen Fourteen "
        "Fifteen Sixteen Seventeen Eighteen Nineteen").split()
TENS = "x x Twenty Thirty Forty Fifty Sixty Seventy Eighty Ninety".split()
SCALES = [(10**7, "Crore"), (10**5, "Lakh"), (1000, "Thousand"), (100, "Hundred")]


def number_to_words(n):
    """Whole number in Indian words, title case, without 'and'."""
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + (" " + ONES[n % 10] if n % 10 else "")
    for size, name in SCALES:
        if n >= size:
            rest = n % size
            return f"{number_to_words(n // size)} {name}" + (f" {number_to_words(rest)}" if rest else "")


def words_to_number(s):
    """Whole number from Indian words; None if any word is unknown."""
    if not s:
        return None
    small = {w.lower(): i for i, w in enumerate(ONES)}
    small.update({w.lower(): i * 10 for i, w in enumerate(TENS) if i > 1})
    big = {"lakh": 10**5, "lakhs": 10**5, "lac": 10**5, "crore": 10**7, "crores": 10**7, "thousand": 1000}
    total = part = seen = 0
    for w in re.findall(r"[^\W_]+", str(s).lower()):
        if w in ("rupees", "rupee", "rs", "inr", "only", "and", "indian"):
            continue
        if w in small:
            part += small[w]
        elif w == "hundred":
            part = (part or 1) * 100
        elif w == "crore" or w == "crores":
            total, part = (total + part or 1) * 10**7, 0
        elif w in big:
            total, part = total + (part or 1) * big[w], 0
        else:
            return None
        seen += 1
    return total + part if seen else None


TAG = re.compile(r"</?[A-Za-z][^<>\n]*(?:>|$)", re.M)  # also a tag that the model did not finish, but never more than its line


def squash(text):
    """Letters only, without "and". The small OCR glues words together, and bills write FOURTY."""
    return re.sub(r"[^A-Z]", "", TAG.sub(" ", text).upper()).replace("AND", "").replace("FOURTY", "FORTY")


PARTS = [squash(w) for w in (*ONES, *TENS[2:], "Hundred", "Thousand", "Lakh", "Lac", "Crore")]


def spelled(n, squashed):
    """The whole number n (100 or more) stands in the text in words, and not as a part of a longer number."""
    if n < 100:
        return False
    for m in re.finditer(squash(number_to_words(n)), squashed):
        if not squashed[:m.start()].endswith(tuple(PARTS)) and not squashed[m.end():].startswith(tuple(PARTS)):
            return True
    return False


NUMBER = re.compile(r"(?<![\w.,/-])[-(]?\s?(?:₹|Rs\.?|Rp\.?|INR)?\s?-?(\d[\d,.\u00a0]*\d|\.\d\d(?![\d.,]\d)(?!\d)|\d)(?:\s?%|/-|,-)?(?![\w/])")


def value_of(text, decimal_comma=False):
    """Exact number for a printed one; handles 1,24,800.00 and 23.000 and 45,500."""
    t = re.sub(r"[^\d.,]", "", text)
    if re.fullmatch(r"\d{1,3}(\.\d{3})+(,\d\d)?", t) and decimal_comma:
        t = t.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(,\d{2,3})*,\d{3}(\.\d+)?", t):
        t = t.replace(",", "")
    if t.startswith("."):
        t = "0" + t
    if not re.fullmatch(r"\d+(\.\d+)?", t):
        return None
    return Decimal(t)


def lines_of(text):
    """Printed lines, with one table row per line, whether the page came as HTML, Markdown or plain text."""
    text = re.sub(r"(?i)</t[dh]>\s*<t[dh][^>]*>", " | ", text)
    text = re.sub(r"(?i)</tr>|<br\s*/?>|</p>|</div>|</li>|</h\d>", "\n", text)
    return once([x for x in TAG.sub(" ", text).splitlines() if x.strip()])


def once(lines, times=4, longest=6):
    """A model can get stuck and write the same few lines again and again. Such a block is kept once, or it would look like proof."""
    out, i = [], 0
    while i < len(lines):
        for size in range(1, longest + 1):
            block, n = lines[i:i + size], 1
            while lines[i + n * size:i + (n + 1) * size] == block:
                n += 1
            if n >= times and len(block) == size:
                out, i = out + block, i + n * size
                break
        else:
            out.append(lines[i])
            i += 1
    return out


def page_numbers(text, decimal_comma=False):
    """Numbers in reading order as (value, is_percent)."""
    out = []
    plain = re.sub(r"(?<![\w.,])\.(?=\d{1,3}[.,]\d{3}\b)", " ", text.replace("|", " "))  # a stray point: .20,000
    for m in NUMBER.finditer(plain):
        v = value_of(m.group(1), decimal_comma)
        if v is not None and len(str(v)) <= 14:
            neg = "-" in m.group(0)[:3] or m.group(0).startswith("(")
            out.append((-v if neg else v, m.group(0).rstrip().endswith("%")))
    return out


def page_words(text):
    """Whole numbers written in words anywhere on the page."""
    found = set()
    plain = TAG.sub(" ", text)
    word = (r"(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|"
            r"nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|lakhs?|crores?|and)")
    for m in re.finditer(rf"(?i)\b{word}(?:[\s-]+{word})+\b", plain):
        n = words_to_number(m.group(0))
        if n:
            found.add(Decimal(n))
    return found


def near_misses(v):
    """Every number that differs from v by one changed digit or one swap of neighbours."""
    s, out = str(abs(v)), set()
    for i, ch in enumerate(s):
        if ch.isdigit():
            out |= {s[:i] + d + s[i + 1:] for d in "0123456789" if d != ch}
            if i + 1 < len(s) and s[i + 1].isdigit() and s[i + 1] != ch:
                out.add(s[:i] + s[i + 1] + ch + s[i + 2:])
    sign = -1 if v < 0 else 1
    return {sign * Decimal(x) for x in out if not (len(x.split(".")[0]) > 1 and x[0] == "0")} - {v}
