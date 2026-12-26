"""The local web page of Bahi. It answers only this computer, and one worker reads the bills one after the other.

python -m bahi.server --folder my-bills        python -m bahi.server --demo
"""
import argparse
import json
import pathlib
import shutil
import tempfile
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlsplit

from .shop import Problem, Shop, answer

BIGGEST = 40 * 1024 * 1024
POLICY = "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; frame-ancestors 'none'; form-action 'self'"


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
            got = answer(self.shop, method, unquote(url.path), parse_qs(url.query).get("name", ["file"])[0], self.rfile.read(size) if size else b"")
            self.reply(200, *got) if isinstance(got, tuple) else self.reply(404, {"error": "There is nothing here."}) if got is None else self.reply(200, got)
        except Problem as e:
            self.reply(400, {"error": str(e)})
        except ConnectionError:
            pass
        except Exception:
            traceback.print_exc()
            self.reply(500, {"error": "Something went wrong. The window of the program says what."})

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


def saved():
    from .live import SavedReader
    return SavedReader()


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
    server = serve(Shop(folder, saved if a.demo else live, a.demo), a.port)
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
