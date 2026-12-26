"""Builds the online demo in docs/ from the same files as the program: python tools/make_docs.py"""
import pathlib
import shutil
import zipfile

ROOT = pathlib.Path(__file__).parents[1]
WEB, OUT = ROOT / "bahi" / "web", ROOT / "docs"
NEEDED = "__init__ books checker closer live match names portal register reply rules sheet_in sheet_out shop views".split()

for name in ("app.css", "app.js", "words.js", "online.js", "icon.svg"):
    shutil.copy(WEB / name, OUT / name)
page = (WEB / "index.html").read_text(encoding="utf-8").replace("/web/", "").replace('<script src="words.js">', '<script src="online.js"></script>\n<script src="words.js">')
(OUT / "index.html").write_text(page, encoding="utf-8", newline="\n")
(OUT / ".nojekyll").write_text("")
with zipfile.ZipFile(OUT / "bahi.zip", "w", zipfile.ZIP_DEFLATED) as z:
    files = [ROOT / "bahi" / f"{n}.py" for n in NEEDED] + [ROOT / "runs/demo.jsonl", ROOT / "demo/gstr2b.json"]
    files += [ROOT / "demo/bills" / n for n in ("09-navjeevan.jpg", "10-rewa.jpg")] + [f for f in (ROOT / "demo/shop").rglob("*") if f.is_file()]
    for f in files:
        z.write(f, f.relative_to(ROOT).as_posix())
print(round((OUT / "bahi.zip").stat().st_size / 1e6, 1), "MB")
