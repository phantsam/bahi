"""Blanks what the register does not need before a reading is saved: phone, bank account and card numbers, IFSC codes, e-mail addresses and PANs.
GST numbers stay, because the register is about them. Digits become x, so the text keeps its shape."""
import re

PHONE = re.compile(r"(?<![\d.])(?:\+?91[ -]?)?(?:[6-9]\d{4}[ -]?\d{5}|[6-9]\d{3}[ -]\d{2}[ -]\d{4}|[6-9]\d{3}[ -]\d{3}[ -]\d{3}|[6-9]\d{2}[ -]\d{3}[ -]\d{4})(?!\.?\d)")
GST = re.compile(r"\d{2}[A-Z]{5}\d{4}[A-Z][0-9A-Z]{3}")
FIND = [
    re.compile(r"[\w.+-]+\s?@\s?(?:[A-Za-z][\w.-]*|[\w-]+(?:\.[\w-]+)+)"),
    re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b"),  # IFSC
    re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"),  # PAN
    re.compile(r"(?<![\w.,/-])(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?![\d.,])|(?<!\d)(?:91)?[6-9]\d{9}(?!\d)"),  # mobile
    PHONE,
    re.compile(r"(?<!\d)0\d{2,4}[\s-]\d{3,4}[\s-]?\d{3,4}(?!\d)|(?<!\d)0\d{4}[ -]\d{3}[ -]\d{3}(?!\d)"),  # landline
    re.compile(r"(?<![\d.])\d{4} \d{4} \d{4}(?![\d.])"),  # the shape of an Aadhaar number
    re.compile(r"(?i)(?<=ph)[\w .:]{0,12}[\d ,/-]{7,}|(?i:\b(?:mo|mob|tele|phone|whatsapp|office|contact)\b)[^\n<|]{0,25}?\d[\d ,/-]{6,}"),
    re.compile(r"(?i)(?:\ba\s?/?\s?c\b|account|bank ?a/?c|(?<=bank)a/?c|a/c)[^\n<|]{0,14}?\d[\d ]{7,}"),
    re.compile(r"(?i)ifsc[^\n<|]{0,28}|bank\W?a/?c\W{0,3}\w{6,}|ac\s?no\W{0,3}\d[\d ]{6,}|pay\W{0,3}[6-9][\d-]{7,11}(?![\d.])"),  # as the small OCR writes them
    re.compile(r"(?<!\d)\d{11,}(?!\d)"),  # any other very long number
]


def blank(text, spare=()):
    """spare: the bill numbers, which can look like phone numbers."""
    keep = {}

    def hide(m):
        keep[f"\ue000{len(keep)}\ue001"] = m.group(0)
        return f"\ue000{len(keep) - 1}\ue001"

    out = GST.sub(hide, text)
    for s in spare:
        if len(s) > 3:
            out = re.sub(r"(?<!\w)" + re.escape(s) + r"(?!\w)", hide, out)
    out = FIND[0].sub(lambda m: re.sub(r"\w", "x", m.group(0)), out)
    for f in FIND[1:3]:
        out = f.sub(lambda m: "x" * len(m.group(0)), out)
    for f in FIND[3:]:
        out = f.sub(lambda m: re.sub(r"\d", "x", m.group(0)), out)
    for k, v in keep.items():
        out = out.replace(k, v)
    return out


def stand_in(number):
    """A made-up number of the same shape: first digit kept, then zeros, last digit 1."""
    digits = [i for i, c in enumerate(number) if c.isdigit()]
    return "".join("0" if i in digits[1:-1] else "1" if i == digits[-1] else c for i, c in enumerate(number))


def clean(row):
    """A saved reading without private numbers. Lengths do not change, so the marks for unsure places still fit.
    When Patram gave a phone or account number as the bill number, a stand-in takes its place everywhere on the page, so that this mistake still counts as one."""
    from .reply import to_dict
    spare = {str(to_dict(v["reply"]).get("invoice_no") or "") for k, v in row["asks"].items() if k.endswith("fields")}
    phones = {s for s in spare if PHONE.fullmatch(s.strip()) or re.fullmatch(r"\d{11,}", s.strip())}
    swap = {x: stand_in(x) for s in phones for x in (s.strip(), re.sub(r"[ -]", "", s))}
    spare = (spare - phones) | set(swap.values())

    def one(text):
        for a, b in swap.items():
            text = text.replace(a, b)
        return blank(text, spare)

    row = dict(row, asks={k: dict(v, reply=one(v["reply"])) for k, v in row["asks"].items()})
    if "small" in row:
        row["small"] = {p: [[[one(x[0]), *x[1:]] for x in r] for r in rows] for p, rows in row["small"].items()}
    return row
