"""Records the video: python tools/film.py [--live] [--out media/bahi.mp4]

The program itself is on the screen, driven by this script; bills are made up. With --live the scene "live" shows Patram reading a bill in real time
(needs the graphics card), otherwise that scene shows saved readings and says nothing about speed. Text: report/film.txt, one line per sentence, "[scene]" starts a scene.
"""
import argparse
import base64
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import wave

import imageio_ffmpeg

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from texts import fill  # noqa: E402
from video import SAY, seconds  # noqa: E402

W, H, BAR, PAUSE = 1536, 760, 104, 0.4  # shown 1.25 times as large: 1920 x 950 and a bar of 130 below
POINTER = """addEventListener('DOMContentLoaded', () => { const d = document.createElement('div'); d.id = 'pointer';
d.style.cssText = 'position:fixed;z-index:99;width:26px;height:26px;margin:-13px;border-radius:50%;background:#1f5fd077;border:2px solid #1f5fd0;left:60%;top:70%;transition:left .55s,top .55s,transform .15s;pointer-events:none';
document.body.append(d); document.head.insertAdjacentHTML('beforeend', '<style>#try{display:none!important}</style>'); });"""
BARPAGE = "<!DOCTYPE html><meta charset=utf-8><style>body{{margin:0;width:1536px;height:104px;background:#1d1b16;color:#fff;font:27px/1.3 'Segoe UI',Arial;display:flex;align-items:center;justify-content:center;text-align:center;padding:0 90px;box-sizing:border-box}}</style>{}"


def spoken(text):
    for a, b in ((r"GSTIN", "G S T number"), (r"GSTR-2B", "G S T R two B"), (r"\bGST\b", "G S T"), (r"\bPDF\b", "P D F"), (r"\bGB\b", "gigabytes"), (r"\bBahi\b", "Buhhee"), (r"Patram 1\.5", "Paatrum one point five"), (r"Patram", "Paatrum"), (r"₹\s?", "rupees ")):
        text = re.sub(a, b, text)
    return text


class Camera:
    """Keeps every changed picture of the page with its time."""

    def __init__(self, page, folder):
        self.folder, self.frames = folder, []
        self.cdp = page.context.new_cdp_session(page)
        self.cdp.on("Page.screencastFrame", self.keep)
        self.cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 93, "maxWidth": 1920, "maxHeight": 950})

    def keep(self, e):
        f = self.folder / f"f{len(self.frames):05d}.jpg"
        f.write_bytes(base64.b64decode(e["data"]))
        self.frames.append((e["metadata"]["timestamp"], f))
        self.cdp.send("Page.screencastFrameAck", {"sessionId": e["sessionId"]})


def click(p, what, **kw):
    spot = p.locator(what, **kw).first
    spot.scroll_into_view_if_needed()
    b = spot.bounding_box()
    p.evaluate("([x, y]) => { const s = document.getElementById('pointer').style; s.left = x + 'px'; s.top = y + 'px'; }", [b["x"] + b["width"] / 2, b["y"] + b["height"] / 2])
    p.wait_for_timeout(650)
    p.evaluate("document.getElementById('pointer').style.transform = 'scale(.6)'")
    spot.click()
    p.evaluate("setTimeout(() => document.getElementById('pointer').style.transform = '', 160)")


def bill(p, name):
    click(p, "#list button", has_text=name)


def slide(p, n):
    p.goto((ROOT / "report/img/show.html").as_uri() + f"?{n}")
    p.evaluate("document.getElementById('pointer').hidden = true, document.getElementById('pointer').style.display = 'none'")


def drop(p, *names):
    p.evaluate("""async files => { const all = files.map(([n, b]) => new File([Uint8Array.from(atob(b), c => c.charCodeAt(0))], n)); await upload(all); }""",
               [[n, base64.b64encode((ROOT / "demo/bills" / n).read_bytes()).decode()] for n in names])


def portal(p):
    p.evaluate("async b => { await sendPortal(new File([b], 'gstr2b.json')); await go('credit'); }", (ROOT / "demo/gstr2b.json").read_text(encoding="utf-8"))


def scenes(p, demo, live):
    """What happens during each sentence: scene -> one action per line of the text."""
    def home(url):
        p.goto(url)
        p.wait_for_selector("header")

    def whole(name):
        def show():
            bill(p, name)
        return show

    return {
        "why": [lambda: slide(p, 2), None, None],
        "live": [lambda: home(live), lambda: drop(p, "04-ashwini.jpg"), None, "wait"] if live else [lambda: home(demo), None, None, None],
        "proof": [lambda: home(demo), whole("RHC/25-26/1187"), None],
        "ask": [whole("TPD/2511/0498"), None, lambda: click(p, ".choices button")],
        "other": [whole("NA-7815"), lambda: click(p, ".answer button")],
        "books": [lambda: click(p, "[data-view=register]"), None],
        "credit": [lambda: portal(p), None, lambda: p.mouse.wheel(0, 420)],
        "hindi": [lambda: (p.mouse.wheel(0, -900), click(p, "text=हिन्दी"), click(p, "[data-view=check]"))],
        "results": [lambda: slide(p, 7), None, None],
        "speed": [lambda: slide(p, 8), None],
        "limits": [lambda: slide(p, 9), None],
        "end": [lambda: slide(p, 10), None],
    }


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--live", action="store_true")
    a.add_argument("--out", default="media/bahi.mp4")
    a = a.parse_args()
    from bahi.live import SavedReader
    from bahi.server import Shop, serve
    from playwright.sync_api import sync_playwright
    res = json.loads((ROOT / "runs/results.json").read_text(encoding="utf-8"))
    script, scene = [], None
    for x in fill((ROOT / "report/film.txt").read_text(encoding="utf-8"), res).splitlines():
        if m := re.fullmatch(r"\[(\w+)\]", x.strip()):
            scene, n = m[1], 0
        elif x.strip():
            script.append((scene, n, x.strip()))
            n += 1
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    (ROOT / "report/img/show.html").write_text("<!DOCTYPE html><style>body{margin:0;background:#fff;height:100vh;display:flex;justify-content:center}img{height:100%}</style><img><script>document.querySelector('img').src = 'slide' + location.search.slice(1) + '.png'</script>", encoding="utf-8")
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        tmp = pathlib.Path(tmp)
        (tmp / "say").mkdir()
        for i, (_, _, text) in enumerate(script):
            (tmp / f"say/{i:03d}.txt").write_text(spoken(text), encoding="utf-8")
        subprocess.run(["powershell", "-NoProfile", "-Command", SAY.format(tmp / "say")], check=True)
        length = [seconds(tmp / f"say/{i:03d}.txt.wav") + PAUSE for i in range(len(script))]
        shops, ports = [], []
        shutil.copytree(ROOT / "demo/shop", tmp / "demo")
        shops.append(Shop(tmp / "demo", SavedReader, True))
        if a.live:
            from bahi.server import live
            (tmp / "live").mkdir()
            shops.append(Shop(tmp / "live", live))
            shops[1].register.set_firm(shops[0].register.own, shops[0].register.firm)
            while shops[1].status != "ready":
                assert shops[1].status != "failed", "Patram could not start"
                time.sleep(1)
        for s in shops:
            server = serve(s, 0)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            ports.append(f"http://127.0.0.1:{server.server_address[1]}/")
        b = pw.chromium.launch(channel="msedge")
        bars = b.new_page(viewport={"width": W, "height": BAR}, device_scale_factor=1.25)
        for i, (_, _, text) in enumerate(script):
            bars.set_content(BARPAGE.format(text))
            bars.screenshot(path=str(tmp / f"bar{i:03d}.png"))
        p = b.new_context(viewport={"width": W, "height": H}, device_scale_factor=1.25).new_page()
        p.add_init_script(POINTER)
        plan = scenes(p, ports[0], ports[1] if a.live else None)
        plan["why"][0]()
        p.wait_for_timeout(800)
        cam, starts = Camera(p, tmp), []
        for i, (scene, n, _) in enumerate(script):
            do = plan[scene][n] if n < len(plan[scene]) else None
            if do == "wait":  # until Patram has read the bill, in real time; the sentence comes after that
                p.wait_for_selector("#list button", timeout=90000)
            begin = time.time()
            starts.append(begin)
            if callable(do):
                do()
            p.wait_for_timeout(max(0, 1000 * (length[i] - (time.time() - begin))))
        end = time.time()
        p.wait_for_timeout(200)
        b.close()
        shown = [(max(t, starts[0]), f) for t, f in cam.frames if t < end]
        lines = [f"file '{f.as_posix()}'\nduration {max(0.001, (shown[k + 1][0] if k + 1 < len(shown) else end) - t):.4f}" for k, (t, f) in enumerate(shown)]
        (tmp / "screen.txt").write_text("\n".join(lines + [f"file '{shown[-1][1].as_posix()}'"]), encoding="utf-8")
        spans = [(starts[i + 1] if i + 1 < len(starts) else end) - s for i, s in enumerate(starts)]
        (tmp / "bars.txt").write_text("\n".join([f"file '{(tmp / f'bar{i:03d}.png').as_posix()}'\nduration {s:.4f}" for i, s in enumerate(spans)] + [f"file '{(tmp / f'bar{len(spans) - 1:03d}.png').as_posix()}'"]), encoding="utf-8")
        sound = []
        for i, s in enumerate(spans):
            with wave.open(str(tmp / f"say/{i:03d}.txt.wav")) as w:
                par, data = w.getparams(), w.readframes(w.getnframes())
            size = par.sampwidth * par.nchannels
            want = int(s * par.framerate) * size
            sound.append((data + b"\0" * want)[:max(want, 0)])
        with wave.open(str(tmp / "voice.wav"), "wb") as w:
            w.setparams(par)
            w.writeframes(b"".join(sound))
        out = ROOT / a.out
        out.parent.mkdir(exist_ok=True)
        subprocess.run([ff, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(tmp / "screen.txt"), "-f", "concat", "-safe", "0", "-i", str(tmp / "bars.txt"), "-i", str(tmp / "voice.wav"),
                        "-filter_complex", "[0:v]fps=25,scale=1920:950:force_original_aspect_ratio=decrease,pad=1920:950:(ow-iw)/2:0:white[a];[1:v]fps=25,scale=1920:130[b];[a][b]vstack,format=yuv420p[v]",
                        "-map", "[v]", "-map", "2:a", "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(out)], check=True)
        (ROOT / "report/film_times.txt").write_text("\n".join(f"{s - starts[0]:6.1f}  {x[0]:8} {x[2]}" for s, x in zip(starts, script)), encoding="utf-8")
        print(f"{out.name}: {end - starts[0]:.0f} seconds, {len(cam.frames)} pictures")


if __name__ == "__main__":
    main()
