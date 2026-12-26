"""Fills demo/shop with the first eight demo bills as Patram read them. Two more wait in demo/bills to be dropped in.

python tools/make_demo_shop.py      (after: python -m bahi.reader --pages demo/bills --out runs/demo.jsonl)
"""
import json
import pathlib
import shutil
import sys

ROOT = pathlib.Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
from bahi.live import SavedReader  # noqa: E402
from bahi.server import Shop  # noqa: E402

folder = ROOT / "demo" / "shop"
shutil.rmtree(folder, ignore_errors=True)
shop, reader = Shop(folder), SavedReader()
truth = json.loads((ROOT / "demo/truth.json").read_text(encoding="utf-8"))
shop.register.set_firm(truth["01-tulsi"]["buyer_gstin"], "Sanjivani Medical Stores")
for f in sorted((ROOT / "demo/bills").glob("*.jpg"))[:8]:
    bill, pictures = reader.read_file(f, shop.register.own, shop.register.suppliers(), shop.register.firm)
    bill.update(id=None, file=f.name)
    shop.keep_pictures(shop.register.add(bill)["id"], pictures)
    print(f.stem, {k: v["value"] for k, v in bill["fields"].items() if not v["sure"]}, [n["kind"] for n in bill["notes"]])
(folder / "files" / ".keep").write_text("")
