"""Blanks what the register does not need before a reading is saved: phone, bank account and card numbers, IFSC codes, e-mail addresses and PANs.
GST numbers stay, because the register is about them. Digits become x, so the text keeps its shape."""
import re

GST = re.compile(r"\d{2}[A-Z]{5}\d{4}[A-Z][0-9A-Z]{3}")
FIND = [
    re.compile(r"[\w.+-]+\s?@\s?[\w-]+(?:\.[\w-]+)+"),
    re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b"),  # IFSC
    re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"),  # PAN
    re.compile(r"(?<![\w.,/-])(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?![\d.,])"),  # mobile
    re.compile(r"(?<![\w.,/-])0\d{2,4}[\s-]\d{6,8}(?![\d.,])"),  # landline
    re.compile(r"(?i)(?<=ph)[\w .:]{0,12}[\d ,/-]{7,}|(?i:\b(?:mo|mob|tele|phone|whatsapp|office|contact)\b)[^\n<|]{0,25}?\d[\d ,/-]{6,}"),
    re.compile(r"(?i)\b(?:a\s?/?\s?c|account|bank ac)\b[^\n<|]{0,14}?\d[\d ]{7,}"),
    re.compile(r"(?<![\w.,/-])\d{11,}(?![\w.,/])"),  # any other very long number
]


def blank(text, spare=(), only=len(FIND)):
    """spare: the bill numbers, which can look like phone numbers. only: how many of the patterns to use."""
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
    for f in FIND[3:only]:
        out = f.sub(lambda m: re.sub(r"\d", "x", m.group(0)), out)
    for k, v in keep.items():
        out = out.replace(k, v)
    return out


def clean(row):
    """A saved reading without private numbers. Lengths do not change, so the marks for unsure places still fit."""
    from .reply import to_dict
    spare = {str(to_dict(v["reply"]).get("invoice_no") or "") for k, v in row["asks"].items() if k.endswith("fields")}
    row = dict(row, asks={k: dict(v, reply=blank(v["reply"], spare, 3 if k.endswith("fields") else len(FIND))) for k, v in row["asks"].items()})
    if "small" in row:
        row["small"] = {p: [[[blank(t, spare), s] for t, s in r] for r in rows] for p, rows in row["small"].items()}
    return row
