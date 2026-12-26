"""Reads bills with Patram 1.5 and keeps every raw reply, so results can be scored again without a graphics card.

python -m bahi.reader --pages data/bills/dev --out runs/dev.jsonl
"""
import argparse
import concurrent.futures as cf
import hashlib
import json
import os
import pathlib
import re
import time

from PIL import Image, ImageOps

from .private import clean
from .views import halves, trim, upright

FIELDS = ["supplier_gstin", "buyer_gstin", "invoice_no", "invoice_date", "taxable_value", "cgst", "sgst", "igst", "grand_total"]
ONE_QUESTION = ("Extract the GSTIN of the supplier, GSTIN of the buyer, invoice number, invoice date, total taxable value before tax, CGST amount, SGST amount, "
                "IGST amount and grand total as JSON with the keys " + ", ".join(FIELDS) + ". Copy each value exactly as printed. "
                "Use null for anything that is not printed or cannot be read. Do not calculate or correct anything.")
COPY = "OCR this page. Plain text only. Keep every table row on one line with its values separated by |."
AGAIN = "Read all printed text on this picture line by line."  # when the first copy came back nearly empty
FORM = '```json\n{\n' + ",\n".join(f'    "{f}": "1"' for f in FIELDS) + "\n}\n```"  # what an answer looks like; only used to guess ahead

HOME = pathlib.Path(os.environ.get("BAHI_HOME") or pathlib.Path(__file__).parents[1] / "models")


class Reader:
    def __init__(self, gguf=None, folder=None, src=None, helper=True, **kw):
        from .engine import Patram, Words
        from .eyes import Eyes
        self.src = str(src or os.environ.get("PATRAM_MODEL", HOME / "model"))
        self.words = Words(self.src + "/tokenizer.json")
        self.gguf = str(gguf or HOME / "gguf/patram-Q4_K_M.gguf")
        self.patram = Patram(str(folder or HOME / "llama/cuda"), self.gguf, **kw)
        self.eyes = Eyes(self.src, str(HOME / "gguf/eyes.safetensors"))
        self.form = self.eyes.proc.tokenizer(FORM)["input_ids"]
        self.encode = lambda s: self.eyes.proc.tokenizer(s)["input_ids"]
        self.small, self.side = None, cf.ThreadPoolExecutor(1)
        if helper:
            from .second import Small
            self.small = Small()
        self.q = {k: self.eyes.question(v) for k, v in (("copy", COPY), ("again", AGAIN), ("fields", ONE_QUESTION))}

    def ask(self, name, pool, rows=None, most=1600):
        t, helper = time.time(), None
        if rows:
            from .second import Guesser
            helper = Guesser(rows, self.words, self.encode, pool)
        ids, probs, steps, done = self.patram.ask(self.q[name], max_new=most, pool=pool, guesser=helper)
        text, unsure = b"", []
        for i, p in zip(ids, probs):
            raw = b"" if i in self.words.special else self.words.raw(i)
            if p < 0.95:
                unsure.append([len(text.decode("utf-8", "ignore")), len((text + raw).decode("utf-8", "ignore")), round(p, 3)])
            text += raw
        return ids, {"reply": text.decode("utf-8", "replace"), "unsure": unsure, "tokens": len(ids), "steps": steps, "sec": round(time.time() - t, 2), "whole": done}

    def read(self, img, plan=(("page", ("fields",)), ("top", ("copy", "fields")), ("low", ("copy", "fields"))), pictures=None):
        """plan: which picture gets which questions. The small OCR reads the halves on the processor meanwhile.
        pictures: a dictionary that receives the page and its two halves as they were read."""
        start = time.time()
        img = upright(trim(ImageOps.exif_transpose(img).convert("RGB")), self.small)
        top, low = halves(img)
        pics, row, pool = {"top": top, "low": low, "page": img}, {"asks": {}, "sec": {"cut": round(time.time() - start, 2)}}, [self.form]
        if pictures is not None:
            pictures.update(pics)
        second = {k: self.side.submit(self.small, pics[k]) for k in ("top", "low")} if self.small else {}
        for name, questions in plan:
            t = time.time()
            e = self.eyes(pics[name])
            row["sec"][name + "_eyes"] = round(time.time() - t, 2)
            self.patram.look(e)
            t = time.time()
            rows = second[name].result() if name in second else None
            row["sec"][name + "_wait"] = round(time.time() - t, 2)
            for q in questions:
                ids, row["asks"][f"{name}_{q}"] = self.ask(q, pool, rows if q == "copy" else None)
                if q == "copy" and len(re.findall(r"\w", re.sub(r"<[^<>]*>", "", row["asks"][f"{name}_{q}"]["reply"]))) < 60:
                    ids, more = self.ask("again", pool, rows)
                    if len(more["reply"]) > 60:
                        row["asks"][f"{name}_{q}"] = dict(more, again=True)
                pool.append(ids)
        row["small"] = {k: v.result() for k, v in second.items()}
        row["sec"]["all"] = round(time.time() - start, 2)
        return row


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--pages", required=True)
    a.add_argument("--out", required=True)
    a.add_argument("--gguf")
    a.add_argument("--plain", action="store_true", help="without the small OCR: slower, and no second reader")
    a.add_argument("--limit", type=int)
    a.add_argument("--minutes", type=float, default=1e9)
    a = a.parse_args()
    files = sorted(p for p in pathlib.Path(a.pages).iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg"))[:a.limit]
    out = pathlib.Path(a.out)
    have = {json.loads(x)["id"] for x in out.open(encoding="utf-8")} if out.exists() else set()
    todo = [f for f in files if f.stem not in have]
    if not todo:
        return print("nothing to read")
    begin = time.time()
    r = Reader(a.gguf, helper=not a.plain)
    print(f"ready in {time.time() - begin:.0f} s, {len(todo)} pages to read", flush=True)
    for n, f in enumerate(todo):
        if time.time() - begin > 60 * a.minutes:
            break
        row = {"id": f.stem, "sha": hashlib.sha256(f.read_bytes()).hexdigest()[:16], "model": os.path.basename(r.gguf), **r.read(Image.open(f))}
        with out.open("a", encoding="utf-8", newline="\n") as h:
            h.write(json.dumps(clean(row), ensure_ascii=False) + "\n")
        print(n + 1, f.stem, row["sec"]["all"], "s", {k: (v["tokens"], v["steps"], v["sec"]) for k, v in row["asks"].items()}, flush=True)


if __name__ == "__main__":
    main()
