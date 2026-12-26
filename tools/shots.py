"""Pictures of the program for the README and the slides, from the demo: python tools/shots.py"""
import pathlib
import sys
import tempfile
import threading

ROOT = pathlib.Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "report/img"


def main():
    import shutil

    from bahi.live import SavedReader
    from bahi.server import Shop, serve
    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        shutil.copytree(ROOT / "demo/shop", tmp, dirs_exist_ok=True)
        server = serve(Shop(pathlib.Path(tmp), SavedReader, True), 0)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        b = pw.chromium.launch(channel="msedge")
        p = b.new_page(viewport={"width": 1360, "height": 720}, device_scale_factor=1.5)
        p.add_init_script("addEventListener('DOMContentLoaded', () => document.head.insertAdjacentHTML('beforeend', '<style>#try{display:none!important}</style>'))")
        p.goto(f"http://127.0.0.1:{server.server_address[1]}/")
        p.wait_for_selector("#list button")
        p.wait_for_timeout(600)
        p.screenshot(path=str(OUT / "question.png"))
        for name, number in (("ready", "RHC/25-26/1187"), ("other", "NA-7815"), ("copy", "Second copy")):
            p.locator("#list button", has_text=number).first.click()
            p.wait_for_timeout(500)
            p.screenshot(path=str(OUT / f"{name}.png"))
        p.click("[data-view=register]")
        p.wait_for_timeout(400)
        p.screenshot(path=str(OUT / "register.png"))
        p.evaluate("async () => { const f = new File([await (await fetch('/demo/gstr2b.json')).blob()], 'gstr2b.json'); await sendPortal(f); await go('credit'); }")
        p.wait_for_timeout(500)
        p.screenshot(path=str(OUT / "credit.png"))
        p.click("text=हिन्दी")
        p.click("[data-view=check]")
        p.wait_for_timeout(600)
        p.screenshot(path=str(OUT / "hindi.png"))
        b.close()
        server.shutdown()
    from PIL import Image
    Image.open(OUT / "question.png").convert("RGB").resize((1360, 720), Image.LANCZOS).save(ROOT / "docs/shot.jpg", quality=88)


if __name__ == "__main__":
    main()
