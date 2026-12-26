"""The local web page of Bahi. It answers only this computer, and one worker reads the bills one after the other.

python -m bahi.server --folder my-bills        python -m bahi.server --demo
"""
import argparse
import json
import pathlib
import queue
import re
import shutil
import tempfile
import threading
import traceback
import webbrowser
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlsplit

from . import portal
from .match import match, tax_of
from .register import Register

WEB = pathlib.Path(__file__).parent / "web"
TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".svg": "image/svg+xml", ".jpg": "image/jpeg"}
PICTURES = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".bmp"}
BIGGEST = 40 * 1024 * 1024
POLICY = "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; frame-ancestors 'none'; form-action 'self'"
NO_READER = "This is the demo without a graphics card, so it cannot read new bills. Start Bahi without --demo to read your own."


class Problem(Exception):
    """A reason that the person can read."""


class Shop:
    """One firm's folder: the register, the pictures and the files that wait to be read."""

    def __init__(self, folder, make_reader=None):
        self.folder = pathlib.Path(folder)
        for name in ("files", "pictures"):
            (self.folder / name).mkdir(parents=True, exist_ok=True)
        self.register, self.make_reader = Register(self.folder), make_reader
        self.waiting, self.failed, self.now = queue.Queue(), [], None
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
            self.status = "ready"
        except Exception:
            traceback.print_exc()
            self.status = "failed"
            return
        while True:
            path, name = self.waiting.get()
            self.now = name
            try:
                bill, pictures = reader.read_file(path, self.register.own, self.register.suppliers())
                bill.update(id=None, file=name)
                bill = self.register.add(bill)
                self.keep_pictures(bill["id"], pictures)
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
        if self.make_reader is None:
            raise Problem(NO_READER)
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
        text = {"off": "Demo with made-up bills", "loading": "Patram is starting, about a minute", "failed": "Patram could not start. The window of the program says why.",
                "ready": f"Patram is reading {self.now}" if self.now else "Patram is ready"}[self.status]
        r = self.register
        with r.lock:
            bills = [{"id": b["id"], "file": b["file"], "state": r.state(b), "open": sum(not f["sure"] for f in b["fields"].values()), "tax": f"{tax_of(b):.2f}",
                      "risk": next((n["text"] for n in b["notes"] if n["rupees"]), None),
                      **{k: b["fields"][k]["value"] for k in ("supplier_gstin", "invoice_no", "invoice_date", "grand_total")}} for b in r.bills]
            totals = r.totals()
            totals["total"] = f"{sum(Decimal(b['grand_total'] or 0) for b in bills if b['state'] == 'ready'):.2f}"
            return {"own": r.own, "firm": r.firm, "reader": {"state": self.status, "text": text, "queue": self.waiting.qsize(), "now": self.now},
                    "totals": totals, "problems": r.problems(), "months": r.months(), "failed": self.failed[-5:], "bills": bills}

    def load_portal(self, name, data):
        entries, problems = portal.load(data, name)
        if not entries:
            raise Problem("No bills were found in this file. " + " ".join(problems[:2]))
        self.entries, self.problems = entries, problems
        (self.folder / "gstr2b.json").write_text(json.dumps({"entries": entries, "problems": problems}, default=str, ensure_ascii=False), encoding="utf-8")

    def compare(self):
        if self.entries is None:
            return {"loaded": False, "problems": [], "result": None}
        r = self.register
        with r.lock:
            return {"loaded": True, "problems": self.problems[:20], "result": match([b for b in r.bills if r.state(b) == "ready"], self.entries, r.own)}


class Handler(BaseHTTPRequestHandler):
    shop = None
    protocol_version = "HTTP/1.1"

    def log_message(self, *_):
        pass

    def reply(self, code, data, kind="application/json; charset=utf-8", name=None):
        if not isinstance(data, bytes):
            data = json.dumps(data, default=str, ensure_ascii=False).encode()
        self.send_response(code)
        for k, v in (("Content-Type", kind), ("Content-Length", len(data)), ("Cache-Control", "no-store"), ("Content-Security-Policy", POLICY), ("X-Content-Type-Options", "nosniff")):
            self.send_header(k, str(v))
        if name:
            self.send_header("Content-Disposition", f'attachment; filename="{name}"')
        self.end_headers()
        self.wfile.write(data)

    def handle_one(self, method):
        self.close_connection = method != "GET"  # an unread body must not be taken for the next request
        port = self.server.server_address[1]
        url = urlsplit(self.path)
        if self.headers.get("Host") not in (f"127.0.0.1:{port}", f"localhost:{port}"):  # another site that points its name here
            return self.reply(403, {"error": "Wrong address."})
        if method != "GET" and self.headers.get("X-Bahi") != "1":  # another site that posts to this one
            return self.reply(403, {"error": "Not allowed."})
        try:
            size = int(self.headers.get("Content-Length") or 0)
            if size > BIGGEST:
                raise Problem("The file is larger than 40 MB.")
            answer = self.answer(method, unquote(url.path), parse_qs(url.query).get("name", ["file"])[0], self.rfile.read(size) if size else b"")
            self.reply(200, *answer) if isinstance(answer, tuple) else self.reply(404, {"error": "There is nothing here."}) if answer is None else self.reply(200, answer)
        except Problem as e:
            self.reply(400, {"error": str(e)})
        except ConnectionError:
            pass
        except Exception:
            traceback.print_exc()
            self.reply(500, {"error": "Something went wrong. The window of the program says what."})

    def answer(self, method, path, name, body):
        shop, r = self.shop, self.shop.register
        if method == "GET":
            if path == "/":
                return (WEB / "index.html").read_bytes(), TYPES[".html"]
            if m := re.fullmatch(r"/web/([a-z]+\.(?:css|js|svg))", path):
                f = WEB / m[1]
                return (f.read_bytes(), TYPES[f.suffix]) if f.is_file() else None
            if m := re.fullmatch(r"/picture/(b\d+)/(page|top|low)", path):
                f = shop.folder / "pictures" / f"{m[1]}-{m[2]}.jpg"
                return (f.read_bytes(), TYPES[".jpg"]) if f.is_file() else None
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

    def do_GET(self):
        self.handle_one("GET")

    def do_POST(self):
        self.handle_one("POST")

    def do_DELETE(self):
        self.handle_one("DELETE")


def serve(shop, port=8400):
    return ThreadingHTTPServer(("127.0.0.1", port), type("ShopHandler", (Handler,), {"shop": shop}))


def live():
    from .live import LiveReader
    return LiveReader()


def main():
    a = argparse.ArgumentParser(description="Bahi reads purchase bills and keeps the purchase register.")
    a.add_argument("--folder", default="my-bills", help="where the register and the pictures are kept")
    a.add_argument("--port", type=int, default=8400)
    a.add_argument("--demo", action="store_true", help="made-up bills that were read before; needs no graphics card and no model")
    a.add_argument("--quiet", action="store_true", help="do not open the browser")
    a = a.parse_args()
    folder = a.folder
    if a.demo:  # a fresh copy each time, so that everybody starts with the same bills
        folder = pathlib.Path(tempfile.mkdtemp(prefix="bahi-demo-")) / "shop"
        shutil.copytree(pathlib.Path(__file__).parents[1] / "demo" / "shop", folder)
    server = serve(Shop(folder, None if a.demo else live), a.port)
    address = f"http://127.0.0.1:{server.server_address[1]}"
    print(f"Bahi is open at {address}  (stop it with Ctrl+C)", flush=True)
    if not a.quiet:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
