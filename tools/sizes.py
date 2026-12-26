"""How much does compression cost? Reads the same 40 locked pages with Patram's language part stored in different sizes.

python tools/sizes.py Q4_K_M Q3_K_M Q5_K_M Q6_K Q8_0        needs patram-bf16.gguf from tools/setup_model.py; about 15 minutes a size
The pages are fixed in PLAN.md: the first 15 real bills and the first 25 benchmark pages, sorted by the SHA-256 of their id.
Writes runs/sizes/<size>.jsonl and runs/sizes/<size>.json (file size, memory, layers on the card, power).
"""
import hashlib
import json
import pathlib
import statistics
import subprocess
import sys
import threading
import time

ROOT = pathlib.Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
LAYERS, ROOM = 33, 5.0e9  # what fits on a card with 8 GB next to the vision part and the working memory


def pages():
    def first(name, n):
        return sorted((ROOT / "data/test" / name).iterdir(), key=lambda p: hashlib.sha256(p.stem.encode()).hexdigest())[:n]
    return first("real", 15) + first("gst", 25)


class Card(threading.Thread):
    """Notes power and memory of the card once a second."""

    def __init__(self):
        super().__init__(daemon=True)
        self.seen, self.go = [], True
        self.start()

    def run(self):
        while self.go:
            try:
                got = subprocess.run(["nvidia-smi", "--query-gpu=power.draw,memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout
                self.seen.append([float(x) for x in got.split("\n")[0].split(",")])
            except (ValueError, OSError):
                pass
            time.sleep(1)


def main():
    from PIL import Image

    from bahi.checker import check
    from bahi.closer import look
    from bahi.private import blank, clean
    from bahi.reader import HOME, Reader
    from setup_model import QUANTIZE
    size = sys.argv[1]
    big, small = HOME / "gguf/patram-bf16.gguf", HOME / f"gguf/patram-{size}.gguf"
    if not small.exists():
        subprocess.run([str(HOME / "llama/cuda" / QUANTIZE), str(big), str(small), size], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    gb = small.stat().st_size
    on_card = 99 if gb <= ROOM else int(LAYERS * ROOM / gb)
    out = ROOT / "runs/sizes" / f"{size}.jsonl"
    out.parent.mkdir(exist_ok=True)
    have = {json.loads(x)["id"] for x in out.open(encoding="utf-8")} if out.exists() else set()
    reader, card = Reader(small, gpu=on_card), Card()
    for f in pages():
        if f.stem in have:
            continue
        pictures = {}
        row = {"id": f.stem, "model": small.name, **reader.read(Image.open(f), pictures=pictures)}
        t = time.time()
        row["closer"] = [dict(x, reply=blank(x["reply"]), small=blank(x["small"])) for x in look(reader, pictures, row, check(row))]
        row["closer_sec"] = round(time.time() - t, 2)
        with out.open("a", encoding="utf-8", newline="\n") as h:
            h.write(json.dumps(clean(row), ensure_ascii=False) + "\n")
        print(size, f.stem, row["sec"]["all"], row["closer_sec"], flush=True)
    card.go = False
    note = {"file_gb": round(gb / 1e9, 2), "layers_on_card": "all" if on_card == 99 else f"{on_card} of {LAYERS}", "watt": round(statistics.fmean(x[0] for x in card.seen)), "memory_mb": max(x[1] for x in card.seen)}
    out.with_suffix(".json").write_text(json.dumps(note), encoding="utf-8")
    print(size, note)


if __name__ == "__main__":
    if len(sys.argv) > 2:  # every size in its own process, so that the card is empty again
        for s in sys.argv[1:]:
            subprocess.run([sys.executable, __file__, s], check=True)
    else:
        main()
