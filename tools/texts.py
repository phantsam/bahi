"""Fills the measured numbers into the README and the two-page write-up: python tools/texts.py

{{real.taken_pct|1}} in report/writeup.html becomes that number of runs/results.json with one decimal. No number is typed by hand.
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).parents[1]
SETS = {"new": "New real bills", "real": "Real bills", "gst": "Public GST benchmark", "scripts": "Hindi and Kannada"}
BOLD = "**"
SIZES = {"Q3_K_M": "3 bits", "Q4_K_M": "4 bits (used)", "Q5_K_M": "5 bits", "Q6_K": "6 bits", "Q8_0": "8 bits"}
WHAT = {"taken": "values taken, at least", "wrong": "wrong among the taken, at most", "free": "bills without a question, at least"}


def tidy(x, digits=0):
    return f"{x:.{digits}f}" if isinstance(x, float) else f"{x:,}"


def results(res, only=("new", "real", "gst", "scripts")):
    """Four ways to decide, side by side: how many values need no person, and how many of those are wrong."""
    sets = [n for n in only if n in res["sets"]]
    head = [""] + [x for n in sets for x in (f"{SETS[n]} ({res['sets'][n]['bills']}): taken", "wrong among the taken")]

    def row(title, get):
        cells = []
        for n in sets:
            got = get(n, res["sets"][n])
            star = "*" if got and n == "real" and "version 2" in title else ""
            cells += [f"{got[0]:.1f}%{star}", f"{got[1]} of {got[2]} ({100 * got[1] / max(got[2], 1):.2f}%){star}"] if got else ["", ""]
        return [title, *cells]

    took = lambda s: (s["taken_pct"], s["sure_wrong"], s["sure"])
    return [head, row("Patram asked once, everything believed", lambda n, s: (100.0, s["values"] - s["plain_right"], s["values"])),
            row("Patram asked once, believed where it is at least 95% certain", lambda n, s: took(s["certain"])),
            row("Bahi, first version", lambda n, s: took(s["first"])),
            row(BOLD + "Bahi, version 2" + BOLD, lambda n, s: took(s)),
            row("Bahi, version 2, in one shop: knows its own number and earlier suppliers", lambda n, s: took(s["shop"]) if "shop" in s else None),
            ["Bills where version 2 asks nothing"] + [x for n in sets for x in (f"{res['sets'][n]['free_pct']:.0f}%" + "*" * (n == "real"), "")]]


STAR = "* Version 2 was changed after the first test on these 101 bills, so its numbers there are no test."


def marks(res):
    """Every pass mark for every version, except where that version has learned from the bills."""
    out, say = [], lambda ok: "Passed" if ok else "MISSED"
    for version, pick in (("first version", lambda s: s["first"]), ("version 2", lambda s: s)):
        for n in ("real", "new", "gst"):
            if n in res["sets"] and not (n == "real" and version == "version 2"):
                parts = [(ok, f"{WHAT[what]} {limit}%: {got:.{2 if what == 'wrong' else 1}f}%") for what, limit, got, ok in pick(res["sets"][n])["marks"]]
                out.append(f"{SETS[n]}, {version}. " + ". ".join(f"{say(ok)}: {x}" for ok, x in parts))
    for n, what in (("scripts", lambda s: (s["wrong_pct"] <= 1, f"{s['wrong_pct']:.2f}%")), ("attacks", lambda s: (not s["fooled"], str(s["fooled"])))):
        if s := res["sets"].get(n):
            title = "Hindi and Kannada, wrong among the taken, at most 1%" if n == "scripts" else f"Attacks that got a wrong value past Bahi, none of {s['bills']} allowed (plain Patram: {s['plain_fooled']})"
            (ok1, a), (ok2, b) = what(s["first"]), what(s)
            out.append(f"{title}. First version {a}, {say(ok1).lower() if ok1 else say(ok1)}. Version 2 {b}, {say(ok2).lower() if ok2 else say(ok2)}")
    if s := res["sets"].get("real"):
        out.append(f"{say(s['seconds']['middle'] <= 35)}: half of the real bills in 35 seconds or less: {s['seconds']['middle']:.0f} seconds")
    return out


def sizes(res):
    rows = [["Patram's language part", "Values right", "Taken", "Wrong among the taken", "Seconds a page", "File", "Layers on the card"]]
    for n, title in SIZES.items():
        if s := res["sizes"].get(n):
            rows.append([title, f"{s['right_pct']:.1f}%", f"{s['taken_pct']:.1f}%", f"{s['sure_wrong']} of {s['sure']}", f"{s['seconds']['mean']:.0f}", f"{s['file_gb']:.1f} GB", str(s["layers_on_card"])])
    return rows if len(rows) > 1 else []


def parts(res):
    """What is lost when one part is taken away."""
    names = [n for n in ("new", "gst") if n in res["sets"]]
    rows = [[""] + [x for n in names for x in (f"{SETS[n]}: taken", "wrong among the taken")]]
    return rows + [[way] + [x for n in names for x in (f"{got[n]['taken_pct']:.1f}%", f"{got[n]['sure_wrong']} of {got[n]['sure']} ({got[n]['wrong_pct']:.2f}%)")] for way, got in res["parts"].items()]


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


def new_bills(res):
    """The one sentence about real bills that every text has to say, depending on whether new ones were read."""
    if s := res["sets"].get("new"):
        return f"Version 2 has one clean test on real bills: {s['bills']} new ones from the same public collection, chosen by chance and labelled before Patram read them."
    return "Version 2 has no clean test on real bills yet: it learned from the 101 that we have. Its tests are the public benchmark, the Indian scripts and the attacks."


def lines(res):
    out = []
    for n in ("new", "real", "gst", "scripts"):
        if s := res["sets"].get(n):
            v, name = (s["first"], "first version") if n == "real" else (s, "version 2")
            out.append(f"- {SETS[n]} ({s['bills']}), {name}: {v['taken_pct']:.1f}% of the values taken without a question, {v['sure_wrong']} of {v['sure']} wrong ({v['wrong_pct']:.2f}%). Plain Patram, asked once: {100 - s['plain_pct']:.1f}% wrong.")
    if s := res["sets"].get("attacks"):
        out.append(f"- {s['bills']} bills that try to trick the reader: {s['fooled']} got a wrong value past Bahi, {s['plain_fooled']} past plain Patram.")
    return "\n".join(out)


def main():
    res = json.loads((ROOT / "runs/results.json").read_text(encoding="utf-8"))
    speed = ROOT / "report/speed.md"
    path = ROOT / "README.md"
    text = path.read_text(encoding="utf-8")
    text = between(text, "results", as_markdown(results(res)).replace("%*", "%\\*").replace(")*", ")\\*") + "\n\n\\" + STAR + "\n\nPass marks, written down before the first page was read:\n\n" + "\n".join("- " + m for m in marks(res)))
    c = res["sets"]["real"]["copies"]
    text = between(text, "why", f"  On the real bills its copy holds {c['copied_pct']:.0f}% of the printed values, its direct answer names {c['named_pct']:.0f}%. For the taxable value it is {c['by']['taxable_value']['copied_pct']:.0f}% against {c['by']['taxable_value']['named_pct']:.0f}%.")
    text = between(text, "parts", as_markdown(parts(res)))
    if speed.exists():
        text = between(text, "speed", fill(speed.read_text(encoding="utf-8").strip(), res).replace("SIZES", as_markdown(sizes(res))))
    path.write_text(between(text, "newbills", "  " + new_bills(res)), encoding="utf-8", newline="\n")
    form = (ROOT / "submission/form.template.md").read_text(encoding="utf-8").replace("RESULTLINES", lines(res)).replace("NEWBILLS", new_bills(res))
    (ROOT / "submission/form.md").write_text(fill(form, res), encoding="utf-8", newline="\n")
    page = (ROOT / "report/writeup.html").read_text(encoding="utf-8")
    page = page.replace("NEWBILLS", new_bills(res)).replace("RESULTS", as_html(results(res)) + f"<p class=sub>{STAR}</p>").replace("SIZES", as_html(sizes(res))).replace("PARTS", as_html(parts(res))).replace("MARKS", "<ul>" + "".join(f"<li>{m}</li>" for m in marks(res)) + "</ul>")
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
