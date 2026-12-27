"""Fills the measured numbers into the README and the two-page write-up: python tools/texts.py

{{real.taken_pct|1}} in report/writeup.html becomes that number of runs/results.json with one decimal. No number is typed by hand.
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
from evaluate import REAL, SIZES  # noqa: E402

SETS = {"real": "Real bills A", "new": "Real bills B", "last": "Real bills C", "grocery": "Grocery bills", "grocery2": "Grocery bills 2", "gst": "GST benchmark", "scripts": "Hindi and Kannada"}
FOR = {"real": "1", "new": "2", "last": "3", "grocery": "3", "grocery2": "4", "gst": "4", "scripts": "4", "attacks": "4"}  # the version that each set was meant to test
BOLD = "**"
WHAT = {"taken": "values taken, at least", "wrong": "wrong among the taken, at most", "free": "bills without a question, at least"}


def tidy(x, digits=0):
    return f"{x:.{digits}f}" if isinstance(x, float) else f"{x:,}"


def lead(res, only=(*SETS, "attacks")):
    """One row for each test set, with the version that it was meant to test. This is the table that every text shows first."""
    rows = [["Test set", "Plain Patram: wrong", "Patram, if at least 95% certain: taken, wrong", "Version of Bahi", "Taken", "Wrong among the taken", "Bills without a question"]]
    for n in only:
        if s := res["sets"].get(n):
            v = FOR[n]
            x, c = s["versions"][v], s["certain"]
            missed = any(what == "wrong" and not ok for what, _, _, ok in x.get("marks", []))
            row = [f"{SETS.get(n, 'Trick bills')} ({s['bills']})", f"{100 - s['plain_pct']:.1f}%", f"{c['taken_pct']:.1f}%, {c['wrong_pct']:.2f}%", v + ("" if n in REAL else "+"),
                   f"{x['taken_pct']:.1f}%", f"{x['sure_wrong']} of {x['sure']} ({x['wrong_pct']:.2f}%)" + (", missed" if missed else ""), f"{x['free_pct']:.0f}%"]
            rows.append([BOLD + c + BOLD for c in row] if n in ("last", "grocery", "grocery2") else row)
    return rows


PLUS = "+ A repeat: version 4 was made after these pages had been scored with the versions before, but no rule comes from them."
NAMES = {"supplier_gstin": "Supplier's GST number", "buyer_gstin": "Buyer's GST number", "invoice_no": "Bill number", "invoice_date": "Date", "taxable_value": "Taxable value", "cgst": "CGST", "sgst": "SGST", "igst": "IGST", "grand_total": "Total"}


def by_value(res, name="grocery2"):
    """The nine values one by one."""
    f = res["sets"][name]["fields"]
    share = lambda a, b: f"{100 * a / b:.0f}%" if b else "-"
    return [[f"{SETS[name]}, version 4"] + list(NAMES.values()),
            ["Plain Patram: right"] + [share(f[k]["plain_right"], f[k]["values"]) for k in NAMES],
            ["Bahi: taken"] + [share(f[k]["sure"], f[k]["values"]) for k in NAMES],
            ["Bahi: wrong among the taken"] + [f"{f[k]['sure_wrong']}/{f[k]['sure']}" for k in NAMES]]


def others(res):
    """How version 3 did on the clean test of version 4."""
    if s := res["sets"].get("grocery2"):
        x = s["versions"]["3"]
        return f"On the same grocery bills 2, version 3 took {x['taken_pct']:.1f}% and got {x['sure_wrong']} of {x['sure']} wrong ({x['wrong_pct']:.2f}%)."
    return ""


def results(res, only=tuple(SETS), short=False):
    """One row for each test set, one column for each way to decide: how many values need no person, and how many of those are wrong."""
    head = ["Test set", "Plain Patram: wrong", "Patram, at least 95% certain"] + [f"Bahi, version {v}" for v in "1234"]
    rows = [head]
    for n in only:
        if s := res["sets"].get(n):
            def cell(x, mark=""):
                return f"{x['taken_pct']:.1f}% taken, {x['wrong_pct']:.2f}% wrong{mark}"
            row = [f"{SETS[n]} ({s['bills']})", f"{100 - s['plain_pct']:.1f}%", cell(s["certain"])]
            for v in "1234":
                x = s["versions"].get(v)
                text = "not run" if x is None else cell(x, "*" if not x["test"] else "+" if v in "34" and n in ("gst", "scripts") else "")
                row.append(BOLD + text + BOLD if (n, v) in (("last", "3"), ("grocery", "3"), ("grocery2", "4")) else text)
            rows.append(row)
    return rows


STAR = "* No test: this version was changed after its makers had seen the results of these bills. + A repeat: this version was made after these pages had been scored with the versions before, but no rule comes from them."


def marks(res):
    """Every pass mark for every version, except where that version has learned from the bills."""
    out, say = [], lambda ok: "passed" if ok else "MISSED"
    for n in (*REAL, "gst"):
        if s := res["sets"].get(n):
            for v, x in s["versions"].items():
                if x["test"]:
                    got = {what: (ok, limit, f"{y:.{2 if what == 'wrong' else 1}f}%") for what, limit, y, ok in x["marks"]}
                    out.append(f"{SETS[n]}, version {v}: {got['taken'][2]} taken ({say(got['taken'][0])}), {x['sure_wrong']} of {x['sure']} wrong = {got['wrong'][2]} ({say(got['wrong'][0])}), {got['free'][2]} of the bills without a question ({say(got['free'][0])})")
    if s := res["sets"].get("scripts"):
        out.append("Hindi and Kannada, at most 1% wrong: " + ", ".join(f"version {v} {x['wrong_pct']:.2f}% ({say(x['wrong_pct'] <= 1)})" for v, x in s["versions"].items()))
    if s := res["sets"].get("attacks"):
        out.append(f"Attacks that got a wrong value past Bahi, none of {s['bills']} allowed: " + ", ".join(f"version {v} {x['fooled']} ({say(not x['fooled'])})" for v, x in s["versions"].items()) + f"; plain Patram {s['plain_fooled']}")
    if s := res["sets"].get("real"):
        out.append(f"Half of the real bills A in 35 seconds or less: {s['seconds']['middle']:.0f} seconds ({say(s['seconds']['middle'] <= 35)})")
    return out


def sizes(res):
    rows = [["Patram's language part", "Values right", "Taken", "Wrong among the taken", "Seconds a page", "File", "Layers on the card"]]
    for n, title in SIZES.items():
        if s := res["sizes"].get(n):
            rows.append([title, f"{s['right_pct']:.1f}%", f"{s['taken_pct']:.1f}%", f"{s['sure_wrong']} of {s['sure']}", f"{s['seconds']['mean']:.0f}" if "seconds" in s else "-", f"{s['file_gb']:.1f} GB", str(s.get("layers_on_card", "does not fit"))])
    return rows if len(rows) > 1 else []


def parts(res):
    """What is lost when one part is taken away."""
    names = [n for n in ("grocery2", "gst") if n in res["parts"].get("All parts (version 4)", {})]
    rows = [[""] + [x for n in names for x in (f"{SETS[n]}: taken", "wrong among the taken")]]
    return rows + [[way] + [x for n in names for x in (f"{got[n]['taken_pct']:.1f}%", f"{got[n]['sure_wrong']} of {got[n]['sure']} ({got[n]['wrong_pct']:.2f}%)")] for way, got in res["parts"].items()]


def stress(res):
    """What happens when one digit of one amount is misread (tools/misread.py)."""
    m = res["misread"]
    rows = [["One digit of one amount is misread", "Version 3: a wrong amount passes", "Version 4: a wrong amount passes"]]
    for who, title in (("patram", "by Patram alone"), ("both", "by Patram and the small OCR in the same way")):
        rows.append([title] + [f"{m[f'{v} {who}']['bills_wrong']} of {m[f'{v} {who}']['bills']} bills" for v in "34"])
    return rows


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
    """The one sentence about real bills that every text has to say."""
    if s := res["sets"].get("grocery2"):
        c, g = (res["sets"][n]["versions"]["3"] for n in ("last", "grocery"))
        return (f"Version 4 has one clean test on real bills: {s['bills']} more bills of the grocery shop, labelled before Patram read them. It got {s['wrong_pct']:.2f}% of the taken values wrong; our mark is 0.5%. "
                f"Version 3 had two, and missed the mark on both: {c['wrong_pct']:.2f}% on {c['bills']} bills of the pharmacy (C), {g['wrong_pct']:.2f}% on its first {g['bills']} grocery bills.")
    return "Version 4 has no clean test on real bills: it learned from all that we have."


def lines(res):
    out = []
    for n in SETS:
        if s := res["sets"].get(n):
            v = max(v for v, x in s["versions"].items() if x["test"])
            x = s["versions"][v]
            out.append(f"- {SETS[n]} ({s['bills']}), version {v}{' (a repeat)' if n in ('gst', 'scripts') else ''}: {x['taken_pct']:.1f}% of the values taken without a question, {x['sure_wrong']} of {x['sure']} wrong ({x['wrong_pct']:.2f}%). Plain Patram, asked once: {100 - s['plain_pct']:.1f}% wrong.")
    if s := res["sets"].get("attacks"):
        out.append(f"- {s['bills']} bills that try to trick the reader: {s['versions']['4']['fooled']} got a wrong value past Bahi, {s['plain_fooled']} past plain Patram.")
    return "\n".join(out)


def main():
    res = json.loads((ROOT / "runs/results.json").read_text(encoding="utf-8"))
    speed = ROOT / "report/speed.md"
    path = ROOT / "README.md"
    text = path.read_text(encoding="utf-8")
    text = between(text, "results", as_markdown(lead(res)) + "\n\n\\" + PLUS + " " + others(res))
    text = between(text, "values", as_markdown(by_value(res)))
    text = between(text, "versions", re.sub(r"wrong\*(?!\*)", r"wrong\\*", as_markdown(results(res))) + "\n\n\\" + STAR + "\n\n" + "\n".join("- " + m for m in marks(res)))
    c = res["sets"]["real"]["copies"]
    text = between(text, "why", f"  On the real bills A its copy holds {c['copied_pct']:.0f}% of the printed values, its direct answer names {c['named_pct']:.0f}%. For the taxable value it is {c['by']['taxable_value']['copied_pct']:.0f}% against {c['by']['taxable_value']['named_pct']:.0f}%.")
    text = between(text, "parts", as_markdown(parts(res)))
    text = between(text, "stress", as_markdown(stress(res)))
    if speed.exists():
        text = between(text, "speed", fill(speed.read_text(encoding="utf-8").strip(), res).replace("SIZES", as_markdown(sizes(res))))
    path.write_text(between(text, "newbills", "  " + new_bills(res)), encoding="utf-8", newline="\n")
    form = (ROOT / "submission/form.template.md").read_text(encoding="utf-8").replace("RESULTLINES", lines(res)).replace("NEWBILLS", new_bills(res))
    (ROOT / "submission/form.md").write_text(fill(form, res), encoding="utf-8", newline="\n")
    page = (ROOT / "report/writeup.html").read_text(encoding="utf-8")
    page = page.replace("NEWBILLS", new_bills(res)).replace("RESULTS", as_html(lead(res)) + f"<p class=sub>{PLUS} {others(res)}</p>").replace("BYVALUE", as_html(by_value(res))).replace("SIZES", as_html(sizes(res))).replace("PARTS", as_html(parts(res)))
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
