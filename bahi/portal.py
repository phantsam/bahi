"""Read a GSTR-2B statement from JSON or Excel and return its bills.
Returns a list of entries and a list of plain problems."""

import json
import re
from decimal import Decimal, InvalidOperation

from bahi.sheet_in import read_xlsx

GST_RE = re.compile(r"\d{2}[A-Z]{5}\d{4}[A-Z][0-9A-Z]{3}", re.I)


def _text(v):
    if v is None:
        return ""
    return str(v).replace("\u00a0", " ").strip()


def _first(d, names):
    for n in names:
        v = d.get(n)
        if v is not None:
            return v
    return None


def _date(v):
    if v is None:
        return None
    if hasattr(v, "strftime"):
        return v.strftime("%d-%m-%Y")
    s = _text(v)
    if not s:
        return None
    s = s.split("T")[0].split(" ")[0]
    s = s.replace("/", "-").replace(".", "-")
    parts = s.split("-")
    if len(parts) != 3 or not all(p.isdigit() for p in parts):
        return None
    if len(parts[0]) == 4:
        y, m, d = parts
    else:
        d, m, y = parts
    if len(y) != 4:
        return None
    d = int(d)
    m = int(m)
    if d < 1 or d > 31 or m < 1 or m > 12:
        return None
    return f"{d:02d}-{m:02d}-{y}"


def _credit(v):
    if v is None:
        return True
    if isinstance(v, bool):
        return v
    s = _text(v).lower()
    if not s:
        return True
    return s not in ("n", "no", "false", "0", "not available")


def _kind(typ, note=False):
    s = _text(typ).lower()
    if s in ("c", "cn", "cr", "credit", "credit note") or s.startswith("credit"):
        return "credit note"
    if s in ("d", "dn", "dr", "debit", "debit note") or s.startswith("debit"):
        return "debit note"
    if note:
        return "credit note"
    return "bill"


def _num(v, where, problems):
    if v is None:
        return Decimal("0")
    if isinstance(v, Decimal):
        return v
    if isinstance(v, bool):
        return Decimal("1") if v else Decimal("0")
    if isinstance(v, int):
        return Decimal(v)
    if isinstance(v, float):
        return Decimal(str(v))
    s = _text(v)
    if not s:
        return Decimal("0")
    if s in ("-", "–", "—", "nil", "NIL", "Nil"):
        return Decimal("0")
    s = s.replace(",", "").replace("₹", "")
    s = s.replace("Rs.", "").replace("Rs", "").replace("INR", "")
    s = s.replace(" ", "")
    try:
        return Decimal(s)
    except InvalidOperation:
        problems.append(f"{where}: the amount could not be read.")
        return None


def _amend_key(k):
    k = str(k).lower()
    return k in ("b2ba", "cdnra") or (k.startswith(("b2b", "cdnr")) and k.endswith("a"))


def _load_json(data):
    try:
        text = data.decode("utf-8-sig") if isinstance(data, (bytes, bytearray)) else str(data)
        root = json.loads(text, parse_float=Decimal, parse_int=Decimal)
    except Exception:
        return [], ["The file could not be read as JSON."]
    if not isinstance(root, (dict, list)):
        return [], ["The JSON file does not hold bills."]

    base = []
    amends = {}
    problems = []

    def add_bill(sup, listkey, doc, amend, sup_filed):
        gstin = _text(sup.get("ctin")).upper()
        if not gstin:
            problems.append("A bill has no supplier GST number; it was skipped.")
            return
        name = _text(_first(sup, ("trdnm", "lgnm")))
        num_raw = _first(doc, ("ntnum", "inum", "num") if listkey == "nt" else ("inum", "ntnum", "num"))
        if amend:
            number = _text(_first(doc, ("oinum",)) or num_raw)
        else:
            number = _text(num_raw)
        if not number:
            problems.append(f"A bill from {gstin} has no bill number; it was skipped.")
            return
        label = f"Bill {number} from {gstin}"

        date_raw = _first(doc, ("dt", "ntdt", "date"))
        date = _date(date_raw)
        if _text(date_raw) and date is None:
            problems.append(f"{label}: the date could not be read.")

        value = _num(_first(doc, ("val", "value")), label, problems)
        items = doc.get("items")
        bad = False
        if isinstance(items, list) and items:
            taxable = igst = cgst = sgst = Decimal("0")
            for it in items:
                if not isinstance(it, dict):
                    bad = True
                    continue
                tx = _num(_first(it, ("txval", "taxable_value", "taxable")), label, problems)
                ig = _num(_first(it, ("igst", "iamt")), label, problems)
                cg = _num(_first(it, ("cgst", "camt")), label, problems)
                sg = _num(_first(it, ("sgst", "samt")), label, problems)
                if tx is None or ig is None or cg is None or sg is None:
                    bad = True
                    continue
                taxable += tx
                igst += ig
                cgst += cg
                sgst += sg
        else:
            taxable = _num(_first(doc, ("txval", "taxable_value", "taxable")), label, problems)
            igst = _num(_first(doc, ("igst", "iamt")), label, problems)
            cgst = _num(_first(doc, ("cgst", "camt")), label, problems)
            sgst = _num(_first(doc, ("sgst", "samt")), label, problems)
            if taxable is None or igst is None or cgst is None or sgst is None:
                bad = True

        if bad or value is None:
            return

        filed = sup_filed
        fraw = _first(doc, ("supfildt", "fldt", "fildt", "filed"))
        if _text(fraw):
            filed = _date(fraw)

        entry = {
            "gstin": gstin,
            "name": name,
            "number": number,
            "date": date,
            "value": value,
            "taxable": taxable,
            "igst": igst,
            "cgst": cgst,
            "sgst": sgst,
            "credit": _credit(_first(doc, ("itcavl", "itc_avl"))),
            "reason": _text(_first(doc, ("rsn", "reason"))),
            "kind": _kind(doc.get("typ"), listkey == "nt"),
            "filed": filed,
        }
        key = (gstin, number, entry["kind"])
        if amend:
            amends[key] = entry
        else:
            base.append((key, entry))

    def walk(node, amend=False, key=""):
        if isinstance(node, dict):
            if node.get("ctin") is not None:
                for listkey in ("inv", "nt"):
                    docs = node.get(listkey)
                    if isinstance(docs, list):
                        sup_filed = _date(_first(node, ("supfildt", "fildt", "filed")))
                        for doc in docs:
                            if isinstance(doc, dict):
                                add_bill(node, listkey, doc, amend, sup_filed)
                            else:
                                problems.append(f"A bill from {_text(node.get('ctin'))} could not be read.")
            for k, v in node.items():
                walk(v, amend or _amend_key(k), k)
        elif isinstance(node, list):
            for item in node:
                walk(item, amend, key)

    walk(root)

    final = {}
    order = []
    for key, entry in base:
        if key in final:
            problems.append(f"Bill {entry['number']} from {entry['gstin']} appears more than once; the later one was used.")
        else:
            order.append(key)
        final[key] = entry
    for key, entry in amends.items():
        if key not in final:
            order.append(key)
        final[key] = entry
    return [final[k] for k in order], problems


def _cell_text(v):
    if v is None:
        return ""
    if isinstance(v, Decimal):
        return str(v)
    return str(v).strip()


def _cell(row, idx):
    if idx is None or idx < 0 or idx >= len(row):
        return None
    return row[idx]


def _find_head(rows):
    start = None
    for r, row in enumerate(rows[:80]):
        joined = " ".join(_cell_text(c) for c in (row or [])).lower()
        if "gstin" in joined and ("supplier" in joined or "trade" in joined or "legal" in joined or "invoice" in joined):
            start = r
            break
    if start is None:
        return None

    head_rows = []
    for rr in range(start, min(start + 3, len(rows))):
        row = rows[rr] or []
        has_gst = any(GST_RE.search(re.sub(r"\s+", "", _cell_text(c)).upper()) for c in row)
        if has_gst and head_rows:
            break
        if has_gst and rr > start:
            break
        head_rows.append(row)

    width = max((len(r) for r in head_rows), default=0)
    if width == 0:
        return None
    labels = []
    for c in range(width):
        parts = []
        for rr in head_rows:
            if c < len(rr):
                t = _cell_text(rr[c])
                if t:
                    parts.append(t)
        labels.append(" ".join(parts).lower())

    def pick(pred):
        for i, l in enumerate(labels):
            if pred(l):
                return i
        return None

    cols = {}
    cols["gstin"] = pick(lambda l: "gstin" in l and "supplier" in l)
    if cols["gstin"] is None:
        cols["gstin"] = pick(lambda l: "gstin" in l and "recipient" not in l and "buyer" not in l)

    cols["name"] = pick(lambda l: "trade" in l or "legal name" in l)
    if cols["name"] is None:
        cols["name"] = pick(lambda l: "name" in l and "gstin" not in l and "invoice" not in l)

    cols["number"] = pick(
        lambda l: ("invoice" in l or "note" in l or "bill" in l or "document" in l)
        and ("number" in l or "num" in l or "no." in l or l.strip().endswith("no") or " no " in l)
        and "date" not in l and "value" not in l and "type" not in l
    )

    def is_date(l):
        return "date" in l and not any(w in l for w in ("filing", "filed", "due", "generated", "upload", "supply"))

    cols["date"] = pick(lambda l: is_date(l) and ("invoice" in l or "bill" in l or "note" in l or "document" in l))
    if cols["date"] is None:
        cols["date"] = pick(is_date)

    cols["value"] = pick(
        lambda l: "value" in l and "taxable" not in l
        and ("invoice" in l or "bill" in l or "note" in l or "document" in l)
    )
    if cols["value"] is None:
        cols["value"] = pick(lambda l: "value" in l and "taxable" not in l)
    cols["taxable"] = pick(lambda l: "taxable" in l)
    cols["igst"] = pick(lambda l: "integrated" in l or "igst" in l)
    cols["cgst"] = pick(lambda l: "central" in l or "cgst" in l)
    cols["sgst"] = pick(lambda l: "state/ut" in l or "state tax" in l or "sgst" in l or ("state" in l and "tax" in l))
    cols["itc"] = pick(lambda l: "itc" in l and ("avail" in l or "eligib" in l))
    if cols["itc"] is None:
        cols["itc"] = pick(lambda l: "itc" in l)
    cols["reason"] = pick(lambda l: "reason" in l)
    cols["type"] = pick(
        lambda l: "type" in l and ("invoice" in l or "note" in l or "document" in l)
    )
    if cols["type"] is None:
        cols["type"] = pick(lambda l: "type" in l and "supply" not in l)
    cols["filed"] = pick(lambda l: "filing" in l or "filed" in l)

    if cols["gstin"] is None or cols["number"] is None:
        return None
    return start, cols


def _load_excel(source):
    try:
        sheets = read_xlsx(source)
    except Exception:
        return [], ["The Excel file could not be read."]
    if not isinstance(sheets, dict):
        return [], ["The Excel file does not hold sheets."]

    problems = []
    found_sheet = False
    entries_map = {}
    order = []

    for sname, rows in sheets.items():
        low = str(sname).lower()
        if "b2b" not in low or "summary" in low:
            continue
        found_sheet = True
        head = _find_head(rows or [])
        if head is None:
            problems.append(f"Sheet '{sname}': no table head was found.")
            continue
        start, cols = head

        def get(row, key):
            idx = cols.get(key)
            return _cell(row, idx) if idx is not None else None

        for r in range(start, len(rows or [])):
            row = rows[r] or []
            compact = re.sub(r"\s+", "", _cell_text(get(row, "gstin"))).upper()
            m = GST_RE.search(compact)
            if not m:
                continue
            gstin = m.group(0).upper()
            where = f"Row {r + 1} in '{sname}'"
            number = _cell_text(get(row, "number"))
            if not number:
                problems.append(f"{where}: the bill number is missing; the row was skipped.")
                continue

            date_raw = get(row, "date")
            date = _date(date_raw)
            if _cell_text(date_raw) and date is None:
                problems.append(f"{where}: the date could not be read.")

            value = _num(get(row, "value"), where, problems)
            taxable = _num(get(row, "taxable"), where, problems)
            igst = _num(get(row, "igst"), where, problems)
            cgst = _num(get(row, "cgst"), where, problems)
            sgst = _num(get(row, "sgst"), where, problems)
            if value is None or taxable is None or igst is None or cgst is None or sgst is None:
                continue

            name = _cell_text(get(row, "name"))
            credit = _credit(get(row, "itc"))
            reason = _cell_text(get(row, "reason"))
            kind = _kind(get(row, "type"), False)
            filed = _date(get(row, "filed"))

            key = (gstin, number)
            if key not in entries_map:
                entries_map[key] = {
                    "gstin": gstin,
                    "name": name,
                    "number": number,
                    "date": date,
                    "value": value,
                    "taxable": taxable,
                    "igst": igst,
                    "cgst": cgst,
                    "sgst": sgst,
                    "credit": credit,
                    "reason": reason,
                    "kind": kind,
                    "filed": filed,
                }
                order.append(key)
            else:
                e = entries_map[key]
                e["value"] += value
                e["taxable"] += taxable
                e["igst"] += igst
                e["cgst"] += cgst
                e["sgst"] += sgst
                e["credit"] = e["credit"] and credit
                if not e["name"] and name:
                    e["name"] = name
                if e["date"] is None and date:
                    e["date"] = date
                if not e["reason"] and reason:
                    e["reason"] = reason
                if not e["filed"] and filed:
                    e["filed"] = filed
                if e["kind"] == "bill" and kind != "bill":
                    e["kind"] = kind

    if not found_sheet:
        problems.append("No B2B sheet was found.")
    return [entries_map[k] for k in order], problems


def load(path_or_bytes, name=None):
    if isinstance(path_or_bytes, (bytes, bytearray)):
        data = bytes(path_or_bytes)
        source = data
        fname = name or ""
    else:
        try:
            with open(path_or_bytes, "rb") as f:
                data = f.read()
        except OSError as e:
            return [], [f"The file could not be opened: {e}"]
        source = path_or_bytes
        fname = name or str(path_or_bytes)

    low = fname.lower()
    is_xlsx = low.endswith((".xlsx", ".xlsm", ".xltx")) or data[:2] == b"PK"
    if is_xlsx:
        return _load_excel(source)
    return _load_json(data)
