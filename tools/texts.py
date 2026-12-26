"""Fills the measured numbers into the README and the two-page write-up: python tools/texts.py

{{real.taken_pct|1}} in report/writeup.html becomes that number of runs/results.json with one decimal. No number is typed by hand.
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).parents[1]
SETS = {"real": "Real bills", "gst": "Public GST benchmark", "scripts": "Hindi and Kannada"}
BOLD = "**"
SIZES = {"Q3_K_M": "3 bits", "Q4_K_M": "4 bits (used)", "Q5_K_M": "5 bits", "Q6_K": "6 bits", "Q8_0": "8 bits, partly on the processor"}
WHAT = {"taken": "values taken, at least", "wrong": "wrong among the taken, at most", "free": "bills without a question, at least"}


def tidy(x, digits=0):
    return f"{x:.{digits}f}" if isinstance(x, float) else f"{x:,}"


def results(res):
    """Three ways to decide, side by side: how many values need no person, and how many of those are wrong."""
    sets = [n for n in ("real", "gst", "scripts") if n in res["sets"]]
    head = [""] + [x for n in sets for x in (f"{SETS[n]} ({res['sets'][n]['bills']}): taken", "wrong among the taken")]

    def row(title, get):
        cells = []
        for n in sets:
            got = get(n, res["sets"][n])
            cells += [f"{got[0]:.1f}%", f"{got[1]} of {got[2]} ({100 * got[1] / max(got[2], 1):.2f}%)"] if got else ["", ""]
        return [title, *cells]

    rows = [head, row("Patram asked once, everything believed", lambda n, s: (100.0, s["values"] - s["plain_right"], s["values"])),
            row("Patram asked once, believed where it is at least 95% certain", lambda n, s: (s["certain"]["taken_pct"], s["certain"]["sure_wrong"], s["certain"]["sure"])),
            row(BOLD + "Bahi" + BOLD, lambda n, s: (s["taken_pct"], s["sure_wrong"], s["sure"]))]
    if "shop" in res:
        rows.append(row("Bahi in one shop: knows its own number and earlier suppliers", lambda n, s: (res["shop"]["taken_pct"], res["shop"]["sure_wrong"], res["shop"]["sure"]) if n == "real" else None))
    return rows + [["Bills where Bahi asks nothing"] + [x for n in sets for x in (f"{res['sets'][n]['free_pct']:.0f}%", "")]]


def marks(res):
    out = []
    for n in ("real", "gst"):
        for what, limit, got, ok in res["sets"].get(n, {}).get("marks", []):
            out.append(f"{'Passed' if ok else 'MISSED'}: {'real bills' if n == 'real' else 'GST benchmark'}, {WHAT[what]} {limit}%: {got:.{2 if what == 'wrong' else 1}f}%")
    if s := res["sets"].get("scripts"):
        out.append(f"{'Passed' if s['wrong_pct'] <= 1 else 'MISSED'}: Indian scripts, wrong among the taken, at most 1%: {s['wrong_pct']:.2f}%")
    if s := res["sets"].get("attacks"):
        out.append(f"{'Passed' if not s['fooled'] else 'MISSED'}: attacks that got a wrong value past Bahi, none allowed: {s['fooled']} of {s['bills']} (plain Patram: {s['plain_fooled']})")
    if s := res["sets"].get("real"):
        out.append(f"{'Passed' if s['seconds']['middle'] <= 35 else 'MISSED'}: half of the real bills in 35 seconds or less: {s['seconds']['middle']:.0f} seconds")
    return out


def sizes(res):
    rows = [["Patram's language part", "Right", "Taken", "Wrong", "Seconds a page", "File"]]
    for n, title in SIZES.items():
        if s := res["sizes"].get(n):
            rows.append([title, f"{s['right_pct']:.1f}%", f"{s['taken_pct']:.1f}%", str(s["sure_wrong"]), f"{s['seconds']['mean']:.0f}", s.get("file", "")])
    return rows if len(rows) > 1 else []


def as_markdown(rows):
    return "\n".join("| " + " | ".join(r) + " |" + ("\n|" + "---|" * len(r) if i == 0 else "") for i, r in enumerate(rows))


def as_html(rows):
    rows = [[re.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", c) for c in r] for r in rows]
    return "<table>" + "".join("<tr>" + "".join(f"<{t}>{c}</{t}>" for c in r) + "</tr>" for i, r in enumerate(rows) for t in ["th" if i == 0 else "td"]) + "</table>"


def fill(text, res):
    def one(m):
        x = res
        for k in m[1].split("."):
            x = x[k] if k in x else x["sets"][k]
        return tidy(x, int(m[2] or 0))
    return re.sub(r"\{\{([\w.]+)(?:\|(\d))?\}\}", one, text)


def between(text, name, new):
    a, b = text.index(f"<!-- {name} -->") + len(f"<!-- {name} -->"), text.index(f"<!-- end of {name} -->")
    return text[:a] + "\n" + new + "\n" + text[b:]


def main():
    res = json.loads((ROOT / "runs/results.json").read_text(encoding="utf-8"))
    speed = ROOT / "report/speed.md"
    path = ROOT / "README.md"
    text = path.read_text(encoding="utf-8")
    text = between(text, "results", as_markdown(results(res)) + "\n\nPass marks, written down before the first page was read:\n\n" + "\n".join("- " + m for m in marks(res)))
    if speed.exists():
        text = between(text, "speed", fill(speed.read_text(encoding="utf-8").strip(), res).replace("SIZES", as_markdown(sizes(res))))
    path.write_text(text, encoding="utf-8", newline="\n")
    page = (ROOT / "report/writeup.html").read_text(encoding="utf-8")
    page = page.replace("RESULTS", as_html(results(res))).replace("SIZES", as_html(sizes(res))).replace("MARKS", "<ul>" + "".join(f"<li>{m}</li>" for m in marks(res)) + "</ul>")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="msedge")
        p = b.new_page()
        p.set_content(fill(page, res))
        out = ROOT / "report/writeup.pdf"
        p.pdf(path=str(out), prefer_css_page_size=True, print_background=True)
        b.close()
    print("write-up:", len(re.findall(rb"/Type\s*/Page\b", out.read_bytes())), "pages")


if __name__ == "__main__":
    main()
