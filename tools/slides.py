"""Makes report/slides.pdf and one picture per slide from report/slides.html: python tools/slides.py"""
import base64
import io
import json
import pathlib
import re
import sys

from PIL import Image

ROOT = pathlib.Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from texts import as_html, fill, new_bills, others, sizes  # noqa: E402


def picture(path, width=1500):
    im = Image.open(path).convert("RGB")
    im.thumbnail((width, 1400), Image.LANCZOS)
    f = io.BytesIO()
    im.save(f, "JPEG", quality=90)
    return f'<img alt="" src="data:image/jpeg;base64,{base64.b64encode(f.getvalue()).decode()}">'


def part(name):
    f = ROOT / "report" / f"slide_{name}.html"
    return f.read_text(encoding="utf-8").strip() if f.exists() else "NOT WRITTEN YET"


def html():
    f = ROOT / "runs/results.json"
    res = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"sets": {}, "sizes": {}}
    text = (ROOT / "report/slides.html").read_text(encoding="utf-8")
    for key, name in (("SPEEDTITLE", "speed_title"), ("SPEED", "speed"), ("LIMITS", "limits"), ("TITLE", "title"), ("RESULTS", "results")):
        text = text.replace(key, part(name))
    s = res["sets"]["grocery2"]  # the three parts of the bars: right, asked, wrong
    for key, n in (("PLAINWRONG", s["values"] - s["plain_right"]), ("SURERIGHT", s["sure"] - s["sure_wrong"]), ("ASKED", s["values"] - s["sure"])):
        text = text.replace(key, str(n))
    text = fill(text.replace("NEWBILLS", new_bills(res)).replace("OTHERS", others(res)).replace("SIZES", as_html(sizes(res)) if sizes(res) else "NOT YET"), res)
    text = re.sub(r"IMG\((\w+)\)", lambda m: picture(ROOT / "report/img" / f"{m[1]}.png"), text)
    return re.sub(r"BILL\(([\w-]+)\)", lambda m: picture(ROOT / "demo/bills" / f"{m[1]}.jpg"), text)


def main():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="msedge")
        p = b.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=1.5)
        p.set_content(html())
        over = p.evaluate("[...document.querySelectorAll('section')].map((s, i) => [i + 1, s.scrollHeight, s.scrollWidth]).filter(x => x[1] > 720 || x[2] > 1280)")
        p.pdf(path=str(ROOT / "report/slides.pdf"), width="1280px", height="720px", print_background=True)
        for i, s in enumerate(p.query_selector_all("section"), 1):
            s.screenshot(path=str(ROOT / f"report/img/slide{i}.png"))
        b.close()
    print("slides.pdf", f"TOO FULL: {over}" if over else "")


if __name__ == "__main__":
    main()
