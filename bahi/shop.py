"""One firm's folder and everything the page can ask of it. No web server here, so the same code also runs inside a browser (docs/)."""
import io
import json
import pathlib
import queue
import re
import threading
import time
import traceback
from decimal import Decimal

from . import portal
from .match import match, tax_of
from .register import Register

WEB = pathlib.Path(__file__).parent / "web"
TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".svg": "image/svg+xml", ".jpg": "image/jpeg"}
DEMO = pathlib.Path(__file__).parents[1] / "demo"
PICTURES = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".bmp"}


class Problem(Exception):
    """A reason that the person can read."""


class Shop:
    """One firm's folder: the register, the pictures and the files that wait to be read."""

    def __init__(self, folder, make_reader=None, demo=False):
        self.folder = pathlib.Path(folder)
        for name in ("files", "pictures"):
            (self.folder / name).mkdir(parents=True, exist_ok=True)
        self.register, self.make_reader, self.demo = Register(self.folder), make_reader, demo
        self.waiting, self.failed, self.now, self.path = queue.Queue(), [], None, None
        self.step, self.began = 0, 0  # for the screen while Patram reads: 1 whole page, 2 upper half, 3 lower half, 4 closer look
        self.status = "off" if make_reader is None else "loading"
        self.entries, self.problems = None, []
        saved = self.folder / "gstr2b.json"
        if saved.exists():
            data = json.loads(saved.read_text(encoding="utf-8"))
            self.problems = data["problems"]
            self.entries = [{k: Decimal(v) if k in ("value", "taxable", "cgst", "sgst", "igst") else v for k, v in e.items()} for e in data["entries"]]
        if make_reader:
            threading.Thread(target=self.work, daemon=True).start()

    def work(self):
        try:
            reader = self.make_reader()
            reader.tell = self.tell
            self.status = "demo" if self.demo else "ready"
        except Exception:
            traceback.print_exc()
            self.status = "failed"
            return
        while True:
            self.read_next(reader)

    def tell(self, step):
        self.step = step

    def read_next(self, reader):
        path, name = self.waiting.get()
        self.step, self.began, self.path, self.now = 0, int(time.time() * 1000), path, name
        try:
            bill, pictures = reader.read_file(path, self.register.own, self.register.suppliers(), self.register.firm)
            bill.update(id=None, file=name)
            bill = self.register.add(bill)
            self.keep_pictures(bill["id"], pictures)
        except Problem as e:
            self.failed.append({"file": name, "text": str(e)})
        except Exception:
            traceback.print_exc()
            self.failed.append({"file": name, "text": "This file could not be read. Is it a picture of a bill?"})
        self.now = None

    def keep_pictures(self, bill_id, pictures):
        for part, img in pictures.items():
            img = img.convert("RGB")
            img.thumbnail((2000, 2000))
            img.save(self.folder / "pictures" / f"{bill_id}-{part}.jpg", quality=85)

    def take(self, name, data):
        """Puts an uploaded file into the queue. A PDF becomes one bill per page."""
        name = re.sub(r"[^\w .()-]", "_", pathlib.PurePath(name.replace("\\", "/")).name)[-80:] or "bill"
        kind = pathlib.PurePath(name).suffix.lower()
        if kind not in PICTURES | {".pdf"}:
            raise Problem("Bahi reads photos, scans and PDF files.")
        n = len(list((self.folder / "files").iterdir())) + 1
        path = self.folder / "files" / f"{n:04d}{kind}"
        path.write_bytes(data)
        if kind != ".pdf":
            return self.waiting.put((path, name))
        try:
            import pypdfium2
        except ImportError:
            raise Problem("PDF files need one more package: pip install pypdfium2") from None
        try:
            pdf = pypdfium2.PdfDocument(data)
            for i in range(len(pdf)):
                page = path.with_name(f"{path.stem}-{i + 1}.png")
                pdf[i].render(scale=200 / 72).to_pil().save(page)
                self.waiting.put((page, f"{name}, page {i + 1}" if len(pdf) > 1 else name))
        except pypdfium2.PdfiumError:
            raise Problem("This PDF could not be opened. Is it locked with a password?") from None

    def state(self):
        r = self.register
        with r.lock:
            names, twice = r.names(), r.copies()
            bills = [{"id": b["id"], "file": b["file"], "state": r.state(b), "copy_of": twice.get(b["id"]), "name": names.get(b["fields"]["supplier_gstin"]["value"]) or b.get("name") or "", "open": sum(not f["sure"] for f in b["fields"].values()), "tax": f"{tax_of(b):.2f}",
                      "risk": next((n["kind"] for n in b["notes"] if n["rupees"]), None),
                      **{k: b["fields"][k]["value"] for k in ("supplier_gstin", "invoice_no", "invoice_date", "grand_total")}} for b in r.bills]
            totals = r.totals()
            totals["total"] = f"{sum(Decimal(b['grand_total'] or 0) for b in bills if b['state'] == 'ready' and not b['copy_of']):.2f}"
            return {"own": r.own, "firm": r.firm, "reader": {"state": self.status, "queue": self.waiting.qsize(), "now": self.now, "step": self.step, "began": self.began},
                    "totals": totals, "problems": r.problems(), "months": r.months(), "failed": self.failed[-5:], "bills": bills}

    def load_portal(self, name, data):
        entries, problems = portal.load(data, name)
        if not entries:
            raise Problem("No bills were found in this file. " + " ".join(problems[:2]))
        self.entries, self.problems = entries, problems
        self.register.learn_names({e["gstin"]: e["name"].upper() for e in entries})
        (self.folder / "gstr2b.json").write_text(json.dumps({"entries": entries, "problems": problems}, default=str, ensure_ascii=False), encoding="utf-8")

    def compare(self):
        if self.entries is None:
            return {"loaded": False, "problems": [], "result": None}
        r = self.register
        with r.lock:
            return {"loaded": True, "problems": self.problems[:20], "result": match(r.counted(), self.entries, r.own)}


def answer(shop, method, path, name, body):
    """What the page gets: data, or (bytes, type[, file name]), or None when there is nothing at this address."""
    r = shop.register
    if method == "GET":
        if path == "/":
            return (WEB / "index.html").read_bytes(), TYPES[".html"]
        if m := re.fullmatch(r"/web/([a-z]+\.(?:css|js|svg))", path):
            f = WEB / m[1]
            return (f.read_bytes(), TYPES[f.suffix]) if f.is_file() else None
        if m := re.fullmatch(r"/picture/(b\d+)/(page|top|low)", path):
            f = shop.folder / "pictures" / f"{m[1]}-{m[2]}.jpg"
            return (f.read_bytes(), TYPES[".jpg"]) if f.is_file() else None
        if path == "/picture/now" and shop.path:  # the page that Patram is reading
            from PIL import Image, ImageOps
            with Image.open(shop.path) as img:
                img = ImageOps.exif_transpose(img).convert("RGB")
            img.thumbnail((1400, 1400))
            img.save(out := io.BytesIO(), "JPEG", quality=85)
            return out.getvalue(), TYPES[".jpg"]
        if shop.demo and (m := re.fullmatch(r"/demo/(\d\d-[a-z-]+\.jpg|gstr2b\.json)", path)):  # things to try in the demo
            f = DEMO / ("bills" if m[1].endswith(".jpg") else ".") / m[1]
            return (f.read_bytes(), "application/octet-stream", m[1]) if f.is_file() else None
        if path == "/api/state":
            return shop.state()
        if path == "/api/gstr2b":
            return shop.compare()
        if m := re.fullmatch(r"/export/(xlsx|csv)", path):
            file, kind, data = r.export(m[1])
            return data, kind, file
    if m := re.fullmatch(r"/api/bill/(b\d+)", path):
        if r.get(m[1]) is None:
            return None
        if method == "DELETE":
            r.remove(m[1])
            return {"ok": True}
        if method == "POST":
            ask = json.loads(body)
            if ask.get("confirm"):
                r.confirm(m[1])
            else:
                _, reason = r.set(m[1], ask.get("field"), ask.get("value"))
                if reason:
                    raise Problem(reason)
        return r.get(m[1])
    if method == "POST" and path == "/api/firm":
        ask = json.loads(body)
        if reason := r.set_firm(ask.get("own"), ask.get("firm")):
            raise Problem(reason)
        return {"ok": True}
    if method == "POST" and path == "/api/upload":
        shop.take(name, body)
        return {"ok": True}
    if method == "POST" and path == "/api/gstr2b":
        shop.load_portal(name, body)
        return {"ok": True}
