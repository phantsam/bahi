"""Draws the ten made-up purchase bills of the demo and the GSTR-2B file that goes with them.

Every firm, address and number is invented. Each bill tells one story: a good one, one without the buyer's GST number, a duplicate, an old tax rate ...
python tools/make_demo.py      -> demo/bills/*.jpg and demo/gstr2b.json
"""
import json
import pathlib
import random
import sys
from decimal import ROUND_HALF_UP, Decimal as D

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = pathlib.Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
from bahi.rules import gstin_check_digit, number_to_words  # noqa: E402

CENT = D("0.01")
FONTS = "C:/Windows/Fonts/"


def gst(first14):
    return first14 + gstin_check_digit(first14)


OWN = {"name": "SANJIVANI MEDICAL STORES", "address": "Shop 4, Sample Market, Sitabuldi, Nagpur", "gst": gst("27ZZSPS4321K1Z")}
OTHER = gst("27ZZOPM8765L1Z")
SUPPLIERS = {
    "tulsi": ("TULSI PHARMA DISTRIBUTORS", "12 Demo Road, Gandhibagh, Nagpur 440099", gst("27ZZTFT1234A1Z")),
    "navjeevan": ("NAVJEEVAN AGENCIES", "Plot 7, Example Nagar, Wardha Road, Nagpur 440099", gst("27ZZNPN5678B1Z")),
    "rewa": ("REWA HEALTH CARE", "3rd Floor, Specimen Plaza, Ahmedabad 380099", gst("24ZZRCR2468C1Z")),
    "ashwini": ("ASHWINI SURGICALS", "Block B, Model Lane, Itwari, Nagpur 440099", gst("27ZZAFA1357D1Z")),
}
GOODS = {  # name: pack, HSN, price, tax rate since 22 September 2025
    "PARACIN 650 TAB": ("15's", "3004", "18.40", 5), "CETRIVA 10 TAB": ("10's", "3004", "11.25", 5), "AMOXIL-D 500 CAP": ("10's", "3004", "62.80", 5), "PANTOZEN 40 TAB": ("15's", "3004", "74.10", 5),
    "KUFLEEN SYRUP 100ML": ("1", "3004", "58.35", 5), "ORSOL POWDER": ("21G", "3004", "15.90", 5), "METFOR-G 500 TAB": ("20's", "3004", "21.65", 5), "DERMOSOFT CREAM 30G": ("1", "3304", "96.50", 18),
    "HANDSAFE SANITIZER 500ML": ("1", "3808", "112.00", 18), "SURGICAL GLOVES BOX": ("100", "4015", "265.00", 5), "COTTON ROLL 500G": ("1", "3005", "138.00", 5), "DIGI THERMOMETER": ("1", "9025", "124.00", 5),
}
BILLS = [  # file, supplier, number, date, look, goods with quantity, what is special
    ("01-tulsi", "tulsi", "TPD/2511/0412", "04-11-2025", "wide", [("PARACIN 650 TAB", 40), ("CETRIVA 10 TAB", 30), ("PANTOZEN 40 TAB", 20), ("DERMOSOFT CREAM 30G", 6)], ""),
    ("02-navjeevan", "navjeevan", "NA-7731", "06-11-2025", "tall", [("AMOXIL-D 500 CAP", 25), ("ORSOL POWDER", 60), ("KUFLEEN SYRUP 100ML", 24)], "unregistered"),
    ("03-rewa", "rewa", "RHC/25-26/1187", "08-11-2025", "tall", [("METFOR-G 500 TAB", 80), ("PANTOZEN 40 TAB", 40), ("HANDSAFE SANITIZER 500ML", 12)], ""),
    ("04-ashwini", "ashwini", "3356", "11-11-2025", "wide", [("SURGICAL GLOVES BOX", 8), ("COTTON ROLL 500G", 10), ("DIGI THERMOMETER", 6)], "old rate"),
    ("05-tulsi", "tulsi", "TPD/2511/0498", "13-11-2025", "wide", [("PARACIN 650 TAB", 60), ("KUFLEEN SYRUP 100ML", 12), ("HANDSAFE SANITIZER 500ML", 10)], "hole"),
    ("06-tulsi-again", "tulsi", "TPD/2511/0412", "04-11-2025", "wide", [("PARACIN 650 TAB", 40), ("CETRIVA 10 TAB", 30), ("PANTOZEN 40 TAB", 20), ("DERMOSOFT CREAM 30G", 6)], "photo"),
    ("07-navjeevan", "navjeevan", "NA-7815", "17-11-2025", "tall", [("CETRIVA 10 TAB", 50), ("METFOR-G 500 TAB", 45)], "other firm"),
    ("08-ashwini", "ashwini", "3402", "20-11-2025", "wide", [("COTTON ROLL 500G", 15), ("SURGICAL GLOVES BOX", 5)], "photo"),
    ("09-navjeevan", "navjeevan", "NA-7902", "24-11-2025", "tall", [("AMOXIL-D 500 CAP", 40), ("PANTOZEN 40 TAB", 15), ("DERMOSOFT CREAM 30G", 10)], "photo"),
    ("10-rewa", "rewa", "RHC/25-26/1254", "27-11-2025", "tall", [("KUFLEEN SYRUP 100ML", 36), ("ORSOL POWDER", 100)], "faint"),
]


def font(size, bold=False, face="arial"):
    return ImageFont.truetype(FONTS + face + (("b" if face == "calibri" else "bd") if bold else "") + ".ttf", size)


def cents(x):
    return D(x).quantize(CENT, ROUND_HALF_UP)


def work_out(goods, across, old):
    rows, slabs = [], {}
    for name, n in goods:
        pack, hsn, price, rate = GOODS[name]
        rate = 12 if old and rate == 5 else rate
        gross = D(price) * n
        less = cents(gross * D("0.03"))
        taxable = gross - less
        rows.append([name, pack, hsn, str(n), price, f"{less:.2f}", f"{taxable:.2f}", str(rate)])
        slabs[rate] = slabs.get(rate, D(0)) + taxable
    parts = []
    for rate, t in sorted(slabs.items()):
        half = D(0) if across else cents(t * rate / 200)
        parts.append((rate, t, half, cents(t * rate / 100) if across else D(0)))
    taxable, half, igst = (sum(p[i] for p in parts) for i in (1, 2, 3))
    exact = taxable + 2 * half + igst
    total = exact.quantize(D(1), ROUND_HALF_UP)
    return rows, parts, {"taxable": taxable, "half": half, "igst": igst, "exact": exact, "total": D(f"{total}.00")}


def draw(bill):
    name, sup, number, day, look, goods, special = bill
    title, address, s_gst = SUPPLIERS[sup]
    across = s_gst[:2] != OWN["gst"][:2]
    rows, parts, sums = work_out(goods, across, special == "old rate")
    w, h = (1500, 940) if look == "wide" else (1240, 1500)
    face = "arial" if look == "wide" else "calibri" if sup == "rewa" else "arial"
    ink = (30, 30, 34) if special != "faint" else (128, 128, 132)
    img = Image.new("RGB", (w, h), (253, 253, 250))
    d = ImageDraw.Draw(img)
    f, b, big, small = font(23, face=face), font(23, True, face), font(40, True, face), font(18, face=face)
    m = 45

    def text(x, y, s, ft=f, right=False, center=False):
        n = d.textlength(s, font=ft)
        d.text((x - n if right else x - n / 2 if center else x, y), s, font=ft, fill=ink)

    def rule(y, x0=m, x1=w - m, t=2):
        d.line((x0, y, x1, y), fill=ink, width=t)

    buyer = OWN["gst"] if special != "other firm" else OTHER
    if look == "wide":
        text(m, 30, title, big)
        text(m, 80, address)
        text(m, 108, f"GSTIN : {s_gst}", b)
        text(w - m, 34, "GST TAX INVOICE", b, right=True)
        text(w - m, 66, f"Invoice No. : {number}", b, right=True)
        text(w - m, 96, f"Date : {day}", right=True)
        rule(142)
        text(m, 152, f"To : {OWN['name']}", b)
        text(m, 180, OWN["address"])
        text(w - m, 152, "GSTIN : " + ("Unregistered" if special == "unregistered" else buyer), right=True)
        text(w - m, 180, "D.L. No. : DEMO-20B-000 / DEMO-21B-000", small, right=True)
        y = 218
    else:
        text(w / 2, 40, title, big, center=True)
        text(w / 2, 92, address, center=True)
        text(w / 2, 122, f"GSTIN: {s_gst}", b, center=True)
        rule(160)
        text(w / 2, 168, "TAX INVOICE", b, center=True)
        rule(202)
        text(m, 214, "Bill To", b)
        text(m, 244, OWN["name"], b)
        text(m, 274, OWN["address"])
        text(m, 304, "GSTIN: Unregistered" if special == "unregistered" else f"GSTIN: {buyer}")
        text(w - m, 214, f"Bill No: {number}", b, right=True)
        text(w - m, 244, f"Bill Date: {day}", right=True)
        text(w - m, 274, f"Place of Supply: {'27-Maharashtra'}", right=True)
        y = 350
    head = ["Sr", "Product", "Pack", "HSN", "Qty", "Rate", "Disc", "Taxable", "GST%"]
    share = [0, .05, .40, .47, .56, .66, .76, .89, 1.0] if look == "wide" else [0, .05, .42, .50, .60, .70, .80, .91, 1.0]
    xs = [m + s * (w - 2 * m) for s in share]
    rule(y)
    for i, t in enumerate(head):
        text(xs[i] if i < 4 else xs[i], y + 8, t, b, right=i >= 4)
    rule(y + 42)
    y += 54
    for n, r in enumerate(rows, 1):
        for i, t in enumerate([str(n), *r]):
            text(xs[i], y, t, right=i >= 4)
        y += 34
    y = max(y + 20, h - (355 if look == "wide" else 520))
    rule(y)
    y += 10
    cols = ["GST %", "Taxable", "CGST", "SGST", "IGST", "Total"]
    cx = [m + i * (w * 0.55) / 5 + (60 if i else 0) for i in range(6)]
    for i, t in enumerate(cols):
        text(cx[i], y, t, b, right=i > 0)
    y += 32
    top = y
    for rate, t, half, igst in parts:
        for i, v in enumerate([f"{rate}%", f"{t:.2f}", f"{half:.2f}", f"{half:.2f}", f"{igst:.2f}", f"{t + 2 * half + igst:.2f}"]):
            text(cx[i], y, v, right=i > 0)
        y += 32
    rx, ry = w - m, top - 32
    lines = [("Taxable Amount", sums["taxable"])] + ([("IGST", sums["igst"])] if across else [("CGST", sums["half"]), ("SGST", sums["half"])]) + [("Round Off", sums["total"] - sums["exact"])]
    for k, v in lines:
        text(w * 0.70, ry, k)
        text(rx, ry, f"{v:.2f}", right=True)
        ry += 31
    rule(ry, int(w * 0.70))
    text(w * 0.70, ry + 8, "Grand Total", font(28, True, face))
    text(rx, ry + 8, f"{sums['total']:.2f}", font(28, True, face), right=True)
    foot = max(y, ry + 50) + 12
    text(m, foot, f"Rupees {number_to_words(int(sums['total']))} Only", b)
    text(m, foot + 40, "Goods once sold will not be taken back. Made-up bill for a demonstration.", small)
    text(w - m, foot + 40, f"For {title}", small, right=True)
    if special == "hole":  # a punch hole through the GST number
        x = m + d.textlength("GSTIN : " + s_gst[:9], font=b)
        d.ellipse((x - 17, 100, x + 25, 142), fill=(70, 62, 54))
    truth = {"supplier_gstin": s_gst, "buyer_gstin": None if special == "unregistered" else buyer, "invoice_no": number, "invoice_date": day, "taxable_value": f"{sums['taxable']:.2f}",
             "cgst": f"{sums['half']:.2f}", "sgst": f"{sums['half']:.2f}", "igst": f"{sums['igst']:.2f}", "grand_total": f"{sums['total']:.2f}"}
    return img, truth


def photo(img, seed):
    """As if taken with a phone on a table: a little turned, uneven light, soft."""
    rng = random.Random(seed)
    w, h = img.size
    pad = 70
    table = Image.new("RGB", (w + 2 * pad, h + 2 * pad), (120, 96, 74))
    table.paste(img, (pad, pad))
    j = lambda: rng.uniform(-28, 28)
    W, H = table.size
    src = [(j(), j()), (W + j(), j()), (W + j(), H + j()), (j(), H + j())]
    a = []
    for (x, y), (u, v) in zip([(0, 0), (W, 0), (W, H), (0, H)], src):
        a += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
    k = np.linalg.solve(np.array(a, float), np.array([c for p in src for c in p], float))
    out = np.asarray(table.transform((W, H), Image.Transform.PERSPECTIVE, k, Image.Resampling.BICUBIC, fillcolor=(120, 96, 74)), float)
    yy, xx = np.mgrid[0:H, 0:W]
    light = 0.72 + 0.32 * (xx / W * rng.uniform(.4, 1) + yy / H * rng.uniform(0, .5))
    noise = np.random.default_rng(seed).normal(0, 4, out.shape)
    return Image.fromarray(np.clip(out * light[..., None] + noise, 0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(0.9))


def main():
    out = ROOT / "demo" / "bills"
    out.mkdir(parents=True, exist_ok=True)
    truths = {}
    for i, bill in enumerate(BILLS):
        img, truths[bill[0]] = draw(bill)
        if bill[6] == "photo":
            img = photo(img, i)
        img.save(out / f"{bill[0]}.jpg", quality=88)
    (ROOT / "demo" / "truth.json").write_text(json.dumps(truths, indent=1), encoding="utf-8")
    # what the suppliers reported: 09 is missing, 05 has another value, 07 went to the other firm, 02 was a sale to an unregistered buyer, 08 is blocked, one bill was never handed over
    b2b = {}

    def report(sup, t, **change):
        t = {**t, **change}
        n = lambda k: float(t[k])
        b2b.setdefault(sup, []).append({"inum": t["invoice_no"], "dt": t["invoice_date"], "val": n("grand_total"), "pos": "27", "rev": "N", "itcavl": change.get("itcavl", "Y"), "rsn": change.get("rsn", ""), "typ": "R",
                                        "items": [{"num": 1, "rt": 0, "txval": n("taxable_value"), "igst": n("igst"), "cgst": n("cgst"), "sgst": n("sgst"), "cess": 0}]})

    t = truths
    report("tulsi", t["01-tulsi"])
    report("rewa", t["03-rewa"])
    report("ashwini", t["04-ashwini"])
    v = t["05-tulsi"]
    report("tulsi", v, taxable_value=str(D(v["taxable_value"]) - 200), cgst=str(D(v["cgst"]) - 5), sgst=str(D(v["sgst"]) - 5), grand_total=str(D(v["grand_total"]) - 210))
    report("ashwini", t["08-ashwini"], itcavl="N", rsn="Reported after the last day for claiming")
    report("rewa", t["10-rewa"])
    report("navjeevan", {**t["09-navjeevan"], "invoice_no": "NA-7866", "invoice_date": "21-11-2025", "taxable_value": "1840.00", "cgst": "46.00", "sgst": "46.00", "igst": "0.00", "grand_total": "1932.00"})
    data = {"data": {"gstin": OWN["gst"], "rtnprd": "112025", "docdata": {"b2b": [{"ctin": SUPPLIERS[s][2], "trdnm": SUPPLIERS[s][0].title(), "supfildt": "10-12-2025", "supprd": "112025", "inv": l} for s, l in b2b.items()]}}}
    (ROOT / "demo" / "gstr2b.json").write_text(json.dumps(data, indent=1), encoding="utf-8")
    print(OWN["gst"], len(BILLS), "bills")


if __name__ == "__main__":
    main()
