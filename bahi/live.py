"""Connects the web page with Patram: one picture in, one checked bill and its pictures out."""
import hashlib
import json
import pathlib
import re
import time

from PIL import Image, ImageOps

from .checker import check
from .closer import look
from .names import bare, gap


BUSINESS = re.compile(r"(?i)agenc(?:y|ies)|traders?|distribut\w*|pharma\w*|medical|stores?|enterprises?|corporation|industries|marketing|suppliers?|solutions?|surgicals?|health|chem|drug|mart|house|centre|center|brother|bros|& ?sons|p?vt|ltd|limited|llp|company|\bco\b|works|electric|steel|textile|foods|care")
NO_NAME = re.compile(r"(?i)invoice|original|duplicate|gstin|\bgst\b|cash|credit|memo|\bbill|phone|mob|copy|quotation|supply|order|s\.? ?man|\bto\b|m/s|\d{3}|:")


def name_of(row, own_name=""):
    """The supplier's name as printed: the largest print in the upper part of the bill that looks like a firm, in Patram's spelling.
    A label for people, not a checked value; None when nothing looks like a name."""
    lines = {}
    for text in re.sub(r"<[^<>]*>", "\n", row["asks"]["top_copy"]["reply"]).splitlines():
        for part in [text, *text.split("|"), *re.split(r"\s{2,}|\t", text)]:
            lines.setdefault(bare(part), re.sub(r"[*#_]+", "", part).strip(" |"))
    best = None
    for r in (row.get("small") or {}).get("top", []):
        for text, _, (x0, y0, x1, y1) in r:
            key = bare(text)
            if y0 > 420 or len(key) < 5 or not lines:
                continue
            near = min(lines, key=lambda k: gap(k, key))
            name = lines[near] if gap(near, key) <= len(key) // 4 else text
            if len(bare(BUSINESS.sub("", name))) < 3 or not BUSINESS.search(name) or NO_NAME.search(name) or own_name and gap(bare(name)[:12], bare(own_name)[:12]) <= 4:
                continue
            size = (y1 - y0) * (1 - y0 / 1500)
            if best is None or size > best[0]:
                best = size, name
    return best and best[1].split("|")[0].strip()[:60]


class LiveReader:
    def __init__(self, **kw):
        from .reader import Reader
        self.reader, self.tell, self.seen = Reader(**kw), lambda step: None, 0
        see = self.reader.patram.look

        def told(picture):
            """Every picture that Patram gets is one step for the screen: page, upper half, lower half, then the closer looks."""
            self.seen += 1
            self.tell(min(self.seen, 4))
            return see(picture)
        self.reader.patram.look = told

    def read_file(self, path, own=None, known=(), firm=""):
        pictures, self.seen = {}, 0
        with Image.open(path) as img:
            img.load()
            row = self.reader.read(img, pictures=pictures)
        checked = check(row, own, known)
        if row.get("small"):
            start = time.time()
            row["closer"] = look(self.reader, pictures, row, checked)  # only where something is in doubt
            row["sec"]["all"] = round(row["sec"]["all"] + time.time() - start, 2)
            checked = check(row, own, known)
        return {**checked, "name": name_of(row, firm)}, pictures


class SavedReader:
    """For the demo without a graphics card: gives back what Patram read before in exactly this picture. It knows no other pictures."""

    def __init__(self, readings=pathlib.Path(__file__).parents[1] / "runs" / "demo.jsonl"):
        self.rows = {r["sha"]: r for r in map(json.loads, open(readings, encoding="utf-8"))}

    def read_file(self, path, own=None, known=(), firm=""):
        from .shop import Problem
        from .views import halves, trim
        data = pathlib.Path(path).read_bytes()
        row = self.rows.get(hashlib.sha256(data).hexdigest()[:16])
        if row is None:
            raise Problem("The demo runs without Patram, so it only knows the pictures in the folder demo/bills. Start Bahi without --demo to read your own bills.")
        with Image.open(path) as img:
            page = trim(ImageOps.exif_transpose(img).convert("RGB"))
        top, low = halves(page)
        return {**check(row, own, known), "name": name_of(row, firm)}, {"top": top, "low": low}
