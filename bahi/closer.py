"""The closer look: where a value is still in doubt, Patram reads that spot of the bill once more, cut out and enlarged.

python -m bahi.closer --pages data/test/real --runs runs/real.jsonl        writes runs/closer/real.jsonl

The small OCR says where the spot is, and reads the enlarged spot too. Both new readings are more witnesses for the checker, with the same rules as the others.
"""
import argparse
import json
import pathlib
import re
import time

from PIL import Image, ImageOps

from .names import DIGIT, NUMBER_WORD, bare

MONEY = ("taxable_value", "cgst", "sgst", "igst", "grand_total")
SUMS = re.compile(r"(?i)taxable|total|gst|gross|net\b|net ?am|round|disc|amount|amt|payable|rupees")
NUMBER = re.compile(r"[0-9OIQSB]{2}[A-Z0-9]{5}[0-9OISBLZG]{3,4}[A-Z0-9]{3,5}")
WORD = re.compile(r"(?<![CSIU])GST(?:[IN1]|$)|GSTN|UIN")
AFTER = re.compile(r"(?i)(?<![A-Za-z])" + NUMBER_WORD.replace(r"\s*\.?\s*", r"\W*"))
TWIN = {"1": "Il", "0": "O"}  # in many fonts these look the same
WIDE = 1600  # a cut-out is enlarged to about this width, at most four times


def spots(row, checked):
    """[(kind, half, box in thousandths of that half)] for the values that are not sure."""
    small, fields, out = row.get("small") or {}, checked["fields"], []
    if not (fields["supplier_gstin"]["sure"] and fields["buyer_gstin"]["sure"]):
        lines = []
        for part in ("top", "low"):
            for r in small.get(part, []):
                for text, _, (x0, y0, x1, y1) in (x for x in r if len(x) == 3):
                    b, h = bare(text), 1.2 * (y1 - y0)
                    if n := 2 * bool(NUMBER.search(b)) + bool(WORD.search(b)):
                        lines.append((-n, part, (x0 - 20, y0 - h, x1 + (20 if n > 1 else 330), y1 + h)))
        for n, part, box in sorted(lines, key=lambda x: x[0]):
            inside = [p for _, p, b in out if p == part and b[0] <= box[0] + 60 and b[2] >= box[2] - 60 and abs(b[1] + b[3] - box[1] - box[3]) < b[3] - b[1]]
            if not inside and len(out) < 3:
                out.append(("gst", part, box))
    for k in ("invoice_no", "invoice_date"):
        if not fields[k]["sure"] and fields[k]["spot"]:
            x0, y0, x1, y1 = fields[k]["spot"]["box"]
            out.append((k, fields[k]["spot"]["part"], (x0 - 160, y0 - 1.2 * (y1 - y0), x1 + 60, y1 + 1.2 * (y1 - y0))))
        elif k == "invoice_no" and not fields[k]["sure"]:  # the small OCR did not see that number: look behind the words "invoice no."
            named = [(part, x[2]) for part in ("top", "low") for r in small.get(part, []) for x in r if len(x) == 3 and AFTER.search(x[0])]
            for part, (x0, y0, x1, y1) in named[:1]:
                out.append((k, part, (x0 - 20, y0 - 1.2 * (y1 - y0), x1 + 260, y1 + 1.2 * (y1 - y0))))
    if not all(fields[k]["sure"] for k in MONEY):
        rows = {p: [(r, [x[2] for x in r if len(x) == 3 and SUMS.search(x[0])]) for r in small.get(p, [])] for p in ("low", "top")}
        amount = {p: any(ys and re.search(r"[1-9]\d*\.\d\d", " ".join(x[0] for x in r)) for r, ys in rows[p]) for p in rows}
        part = "top" if amount["top"] and not amount["low"] else "low"  # on a page that is empty below, the sums stand in the upper half
        ys = [y for r, found in rows[part] for y in found if part == "low" or y[1] > 400 and re.search(r"\d\.\d\d", " ".join(x[0] for x in r))]
        if ys:  # the band of the sums, left and right half with a little overlap
            a, b = min(y[1] for y in ys) - 15, max(y[3] for y in ys) + 15
            out += [("sums", part, (0, a, 560, b)), ("sums", part, (440, a, 1000, b))]
    return out


def cut(img, box):
    w, h = img.size
    x0, y0, x1, y1 = max(0, int(box[0] * w / 1000)), max(0, int(box[1] * h / 1000)), min(w, int(box[2] * w / 1000)), min(h, int(box[3] * h / 1000))
    c = img.crop((x0, y0, max(x1, x0 + 8), max(y1, y0 + 8)))
    k = min(4.0, WIDE / c.width)
    return c.resize((max(1, round(c.width * k)), max(1, round(c.height * k))), Image.LANCZOS)


def twins(small, pictures, checked):
    """How much the small OCR leans to the letter where a 1 or 0 of the bill number was read: [{"kind": "letters", "value", "alike": [[digit, letter, probability]]}]."""
    f = checked["fields"]["invoice_no"]
    if not small or not f["value"] or not f["spot"]:
        return []
    v, half = bare(f["value"]), pictures[f["spot"]["part"]]
    x0, y0, x1, y1 = (b * s / 1000 for b, s in zip(f["spot"]["box"], (half.width, half.height) * 2))
    fold = lambda s: "".join(DIGIT.get(c, c) for c in s)
    for wide, high in ((0.6, 0.15), (0.3, 0.05), (1.5, 0.25), (0.0, 0.1)):  # a little more or less paper around it
        c = half.crop((max(0, x0 - wide * (y1 - y0)), max(0, y0 - high * (y1 - y0)), min(half.width, x1 + wide * (y1 - y0)), min(half.height, y1 + high * (y1 - y0))))
        read = [(bare(c), p) for c, p in small.letters(c) if bare(c)] if min(c.size) > 8 else []
        at = fold("".join(c for c, _ in read)).find(fold(v))
        if at >= 0:
            return [{"kind": "letters", "value": f["value"], "reply": "", "alike": [[c, max(TWIN[c], key=lambda x: p.get(x, 0)), round(max(p.get(x, 0) for x in TWIN[c]), 3)] for c, (_, p) in zip(v, read[at:]) if c in TWIN]}]
    return []


def look(reader, pictures, row, checked):
    """Both readers on the doubtful spots: [{"kind", "part", "box", "reply": Patram, "unsure", "small": the small OCR, "sec"}]."""
    out = []
    for kind, part, box in spots(row, checked):
        t = time.time()
        spot = cut(pictures[part], box)
        small = reader.side.submit(reader.small, spot) if reader.small else None
        reader.patram.look(reader.eyes(spot))
        _, a = reader.ask("copy" if kind == "sums" else "again", [], most=400 if kind == "sums" else 160)
        out.append({"kind": kind, "part": part, "box": [round(v) for v in box], "reply": a["reply"], "unsure": a["unsure"],
                    "small": "\n".join(" ".join(x[0] for x in r) for r in small.result()) if small else "", "sec": round(time.time() - t, 2)})
    return out + twins(reader.small, pictures, checked)


def main():
    from .checker import check
    from .private import blank
    from .reader import Reader
    from .second import Small
    from bench.score import readings
    from .views import halves, trim, upright
    a = argparse.ArgumentParser()
    a.add_argument("--pages", required=True)
    a.add_argument("--runs", required=True, help="the file that bahi.reader wrote for these pages")
    a = a.parse_args()
    runs, reader, small = pathlib.Path(a.runs), None, None
    out = runs.parent / "closer" / runs.name
    out.parent.mkdir(exist_ok=True)
    have = {json.loads(x)["id"] for x in out.open(encoding="utf-8")} if out.exists() else set()
    files = {p.stem: p for p in pathlib.Path(a.pages).iterdir()}
    for row in readings(runs):
        checked = check(row)
        doubt = spots(row, checked)
        if row["id"] in have or not doubt and not checked["fields"]["invoice_no"]["value"]:
            continue
        reader = reader or (Reader() if doubt else None)
        small = reader.small if reader else small or Small()  # without a doubt the card is not needed
        top, low = halves(upright(trim(ImageOps.exif_transpose(Image.open(files[row["id"]])).convert("RGB")), small))
        t = time.time()  # in the program the two halves are still at hand
        got = look(reader, {"top": top, "low": low}, row, checked) if doubt else twins(small, {"top": top, "low": low}, checked)
        with out.open("a", encoding="utf-8", newline="\n") as h:
            h.write(json.dumps({"id": row["id"], "closer": [dict(x, reply=blank(x["reply"])) | ({"small": blank(x["small"])} if "small" in x else {}) for x in got], "sec": round(time.time() - t, 2)}, ensure_ascii=False) + "\n")
        print(row["id"], [(x["kind"], x.get("sec", x.get("alike"))) for x in got], flush=True)


if __name__ == "__main__":
    main()
