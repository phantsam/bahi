"""The register, the comparison with the portal, the files it writes, and the local web page with a pretend reader."""
import io
import json
import threading
import time
import urllib.error
import urllib.request
from decimal import Decimal as D

import pytest
from PIL import Image

from bahi import portal
from bahi.checker import FIELDS, check
from bahi.match import match, plain
from bahi.register import Register
from bahi.server import Problem, Shop, serve
from bahi.sheet_in import read_xlsx
from bahi.sheet_out import write_csv, write_xlsx
from tests.test_checker import BUY, SUP, TOP, reading


def bill(number="TPD/412", **kw):
    b = check(reading(top=TOP.replace("TPD/412", number), invoice_no=number, **kw), BUY)
    return {**b, "id": None, "file": number.replace("/", "-") + ".jpg"}


def entry(**kw):
    return {"gstin": SUP, "name": "Tulsi", "number": "TPD/412", "date": "04-11-2025", "value": D("3266"), "taxable": D("3040.46"), "igst": D(0), "cgst": D("112.52"), "sgst": D("112.52"), "credit": True, "reason": "", "kind": "bill", "filed": None, **kw}


def test_register_keeps_answers(tmp_path):
    r = Register(tmp_path)
    a = r.add(bill())
    assert r.state(a) == "ready" and r.totals()["tax"] == "225.04"
    assert r.set(a["id"], "supplier_gstin", SUP[:-1] + "9")[0] is None and r.get(a["id"])["fields"]["supplier_gstin"]["value"] == SUP
    assert r.set(a["id"], "grand_total", "12,34")[1] and r.set(a["id"], "invoice_date", "31-02-2025")[1] and r.set(a["id"], "colour", "red")[1]
    b, _ = r.set(a["id"], "grand_total", "3,267")
    assert b["fields"]["grand_total"] | {"was": "3266.00", "value": "3267.00", "by": "person"} == b["fields"]["grand_total"]
    again = Register(tmp_path)
    assert again.get(a["id"])["fields"]["grand_total"]["value"] == "3267.00" and again.suppliers() == [SUP]
    again.remove(a["id"])
    assert again.bills == [] and again.add(bill())["id"] == "b0002"  # numbers are never used twice


def test_same_bill_twice(tmp_path):
    r = Register(tmp_path)
    r.add(bill()), r.add(bill()), r.add(bill("TPD/413"))
    assert [p["kind"] for p in r.problems()] == ["duplicate_bill", "same_supplier_date_total"]
    assert r.copies() == {"b0002": "b0001"} and r.totals()["ready"] == 2 and r.months()[0]["bills"] == 2
    assert [row[-4] for row in r.table()[1]] == ["ready", "same bill as b0001, not counted", "ready"]


def test_of_two_pages_the_one_with_the_total_counts(tmp_path):
    r, first = Register(tmp_path), bill()
    for k in ("taxable_value", "cgst", "sgst", "igst", "grand_total"):
        first["fields"][k] = {**first["fields"][k], "value": None, "sure": True}
    r.add(first), r.add(bill())
    assert r.copies() == {"b0001": "b0002"} and r.totals()["ready"] == 1 and r.counted()[0]["id"] == "b0002"


def test_unchecked_bills_are_not_counted(tmp_path):
    r = Register(tmp_path)
    b = bill()
    b["fields"]["grand_total"]["sure"] = False
    b = r.add(b)
    assert r.totals()["ready"] == 0 and r.totals()["tax"] == "0.00"
    r.confirm(b["id"])
    assert r.totals()["ready"] == 1


def test_usual_suppliers_are_offered(tmp_path):
    r = Register(tmp_path)
    r.add({**bill(), "name": "Tulsi Pharma"})
    b = check(reading(top="TULSI PHARMA\nInvoice No. : 9", supplier_gstin=None, invoice_no="9"), BUY)
    b = r.add({**b, "id": None, "file": "x.jpg", "name": "TULSI PHARMA"})
    assert b["fields"]["supplier_gstin"]["why"][-1] == f"earlier bills of TULSI PHARMA carry {SUP}"
    assert not b["fields"]["supplier_gstin"]["sure"] and b["fields"]["supplier_gstin"]["choices"] == [SUP]


def test_excel_and_csv(tmp_path):
    r = Register(tmp_path)
    r.add(bill())
    name, _, data = r.export("xlsx")
    sheets = read_xlsx(data)
    assert name.endswith(".xlsx") and list(sheets) == ["Purchase register", "By rate", "To look at"]
    head, row = sheets["Purchase register"][:2]
    assert dict(zip(head, row))["Date"] == "04-11-2025" and dict(zip(head, row))["Total"] == D("3266.00")
    f = io.BytesIO()
    write_csv(f, ["a"], [["=1+1"], ["-5"], [D("-5.00")], ["x,y"], [None]])
    assert f.getvalue().decode("utf-8-sig").split("\r\n")[1:6] == ["'=1+1", "-5", "-5.00", '"x,y"', ""]  # a cell must not become a formula
    f = io.BytesIO()
    write_xlsx(f, [{"name": "A/B", "head": ["Date", "n"], "rows": [["04-11-2025", D("1.50")], [("x<&", "warn"), None]], "widths": None}])
    assert read_xlsx(f.getvalue()) == {"A_B": [["Date", "n"], ["04-11-2025", D("1.50")], ["x<&", None]]}


@pytest.mark.parametrize("change,kind", [({}, "good"), ({"number": "TPD-0412"}, "good"), ({"value": D("3266.60")}, "good"), ({"taxable": D("2040.46")}, "differs"), ({"date": "05-11-2025"}, "differs"),
                                         ({"credit": False}, "blocked"), ({"number": "TPD/999"}, "missing"), ({"gstin": BUY}, "missing"), ({"kind": "credit note"}, "missing")])
def test_portal_comparison(change, kind):
    b = {**bill(), "id": "b0001"}
    out = match([b], [entry(**change)])
    assert len(out[kind]) == 1 and sum(len(out[k]) for k in ("good", "differs", "blocked", "missing")) == 1
    assert out["credit_ok"] + out["at_risk"] == D("225.04")
    assert plain("INV/0012-A") == plain("inv 12a") != plain("INV/12-B")


def test_portal_files():
    inv = {"inum": "TPD/412", "dt": "04-11-2025", "val": 3266, "typ": "R", "itcavl": "Y", "items": [{"num": 1, "txval": 2478.83, "igst": 0, "cgst": 61.97, "sgst": 61.97}, {"num": 2, "txval": 561.63, "igst": 0, "cgst": 50.55, "sgst": 50.55}]}
    data = {"data": {"docdata": {"b2b": [{"ctin": SUP, "trdnm": "Tulsi", "inv": [inv]}], "cdnr": [{"ctin": SUP, "nt": [{**inv, "ntnum": "C1", "typ": "C"}]}]}}}
    entries, problems = portal.load(json.dumps(data).encode(), "a.json")
    assert problems == [] and entries[0] == entry() and entries[1]["kind"] == "credit note"
    f = io.BytesIO()
    write_xlsx(f, [{"name": "B2B", "head": ["GSTIN of supplier", "Trade/Legal name", "Invoice number", "Invoice Date", "Invoice Value", "Taxable Value", "Integrated Tax", "Central Tax", "State/UT Tax", "ITC Availability", "Reason"],
                    "rows": [[SUP, "Tulsi", "TPD/412", "04/11/2025", D("3266"), D("3040.46"), D(0), D("112.52"), D("112.52"), "Yes", ""]], "widths": None}])
    assert portal.load(f.getvalue(), "a.xlsx")[0] == [entry()]
    for junk in (b"", b"{}", b"PK junk", b"[1,2]"):
        assert portal.load(junk, "x.json")[0] == []


class Pretend:
    def read_file(self, path, own=None, known=(), firm=""):
        with Image.open(path) as img:
            pics = {k: img.convert("RGB") for k in ("page", "top", "low")}
        return check(reading(taxable_value="1"), own, known), pics


@pytest.fixture
def web(tmp_path):
    s = serve(Shop(tmp_path, Pretend), 0)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{s.server_address[1]}"

    def call(path, data=None, method=None, **headers):
        req = urllib.request.Request(base + path, data if isinstance(data, (bytes, type(None))) else json.dumps(data).encode(), {"X-Bahi": "1", **headers}, method=method)
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                raw = r.read()
                return r.status, json.loads(raw) if "json" in r.headers["Content-Type"] else raw
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    yield call
    s.shutdown()
    s.server_close()


def test_web_page(web):
    f = io.BytesIO()
    Image.new("RGB", (300, 200), "white").save(f, "JPEG")
    assert web("/api/upload?name=../../a.jpg", f.getvalue())[0] == 200 and web("/api/upload?name=broken.jpg", b"no picture")[0] == 200
    for _ in range(100):
        s = web("/api/state")[1]
        if s["bills"] and s["failed"]:
            break
        time.sleep(0.05)
    assert [b["file"] for b in s["bills"]] == ["a.jpg"] and s["failed"][0]["file"] == "broken.jpg"
    i = s["bills"][0]["id"]
    assert web(f"/picture/{i}/top")[1][:2] == b"\xff\xd8" and web("/")[1].startswith(b"<!doctype html>") and web("/web/app.js")[0] == 200
    assert web(f"/api/bill/{i}", {"field": "supplier_gstin", "value": "27X"}) == (400, {"error": "Please check the number: a GSTIN has 15 characters, this has 3."})
    assert web(f"/api/bill/{i}", {"field": "invoice_no", "value": "77"})[1]["fields"]["invoice_no"]["value"] == "77"
    assert web("/api/firm", {"own": SUP, "firm": "Me"})[0] == 200 and web(f"/api/bill/{i}")[1]["notes"][0]["kind"] == "other_buyer"
    assert web("/export/csv")[1].startswith(b"\xef\xbb\xbf") and web("/export/xlsx")[1][:2] == b"PK"
    assert web("/api/upload?name=a.exe", b"x")[0] == 400 and web("/api/gstr2b?name=a.json", b"{}")[0] == 400
    assert web(f"/api/bill/{i}", method="DELETE")[0] == 200 and web(f"/api/bill/{i}")[0] == 404


def test_other_sites_are_refused(web):
    assert web("/api/state", Host="evil.example")[0] == 403
    assert web("/api/firm", {"own": ""}, **{"X-Bahi": "0"})[0] == 403
    for path in ("/web/../server.py", "/web/%2e%2e/server.py", "/picture/b0001/../../register.json", "/register.json"):
        assert web(path)[0] == 404


def test_every_reason_has_its_field_order():
    assert FIELDS == ("supplier_gstin", "buyer_gstin", "invoice_no", "invoice_date", "taxable_value", "cgst", "sgst", "igst", "grand_total")


def test_pdf_becomes_one_bill_per_page(tmp_path):
    pytest.importorskip("pypdfium2")
    shop = Shop(tmp_path, None)
    pages = [Image.new("RGB", (600, 800), c) for c in ("white", "ivory")]
    pages[0].save(tmp_path / "two.pdf", save_all=True, append_images=pages[1:], resolution=100)
    shop.take("two.pdf", (tmp_path / "two.pdf").read_bytes())
    waiting = [shop.waiting.get_nowait() for _ in range(shop.waiting.qsize())]
    assert [name for _, name in waiting] == ["two.pdf, page 1", "two.pdf, page 2"]
    assert all(Image.open(path).size == (1200, 1600) for path, _ in waiting)
    with pytest.raises(Problem, match="could not be opened"):
        shop.take("bad.pdf", b"this is no pdf")


def test_screen_hears_every_step(monkeypatch, tmp_path):
    """The live reader tells the screen which picture Patram looks at, and changes nothing else about the reader."""
    import json
    import pathlib
    import sys
    import types

    from PIL import Image

    from bahi.live import LiveReader
    row = json.loads((pathlib.Path(__file__).parents[1] / "runs/demo.jsonl").read_text(encoding="utf-8").splitlines()[0])
    eyes, got = object(), []

    class Reader:
        def __init__(self):
            self.eyes, self.patram = eyes, types.SimpleNamespace(look=got.append)

        def read(self, img, pictures):
            for x in ("page", "top", "low"):
                self.patram.look(x)
            return {k: v for k, v in row.items() if k != "small"}

    monkeypatch.setitem(sys.modules, "bahi.reader", types.SimpleNamespace(Reader=Reader))
    live, steps = LiveReader(), []
    live.tell = steps.append
    Image.new("RGB", (60, 80), "white").save(tmp_path / "a.png")
    for _ in range(2):
        live.read_file(tmp_path / "a.png")
    assert steps == [1, 2, 3] * 2 and got == ["page", "top", "low"] * 2 and live.reader.eyes is eyes
