"""Keeps the bills of one firm in one folder."""

import io
import json
import os
import tempfile
import threading
from collections import Counter
from decimal import Decimal

from bahi.checker import renote
from bahi.match import plain
from bahi.rules import clean_id, gstin_problem, parse_date, parse_money
from bahi.sheet_out import write_csv, write_xlsx

FIELDS = ["supplier_gstin", "buyer_gstin", "invoice_no", "invoice_date",
          "taxable_value", "cgst", "sgst", "igst", "grand_total"]
GST_FIELDS = ["supplier_gstin", "buyer_gstin"]
AMOUNT_FIELDS = ["taxable_value", "cgst", "sgst", "igst", "grand_total"]


def _fmt(amount):
    return format(amount, ".2f")


def _dec(value):
    if isinstance(value, Decimal):
        return value
    if value is None:
        return Decimal("0")
    text = str(value).strip()
    if not text:
        return Decimal("0")
    amount = parse_money(text)
    return amount if amount is not None else Decimal("0")


def _value(bill, field):
    return bill.get("fields", {}).get(field, {}).get("value")


def _cell(bill, field):
    info = bill.get("fields", {}).get(field, {})
    value = info.get("value")
    if field in AMOUNT_FIELDS and value is not None:
        value = Decimal(value)  # a number in Excel, not a text
    if not info.get("sure"):
        return (value, "warn")
    return value


def _join_ids(ids):
    if len(ids) == 1:
        return ids[0]
    if len(ids) == 2:
        return ids[0] + " and " + ids[1]
    return ", ".join(ids[:-1]) + " and " + ids[-1]


def _notes_text(bill):
    return "; ".join(n.get("text", "") for n in bill.get("notes", []) if n.get("text"))


def _month(date):
    if not isinstance(date, str):
        return "unknown"
    parts = date.split("-")
    if len(parts) == 3 and len(parts[1]) == 2 and len(parts[2]) == 4:
        return parts[1] + "-" + parts[2]
    return "unknown"


def _month_key(month):
    parts = month.split("-")
    if len(parts) == 2:
        try:
            return (int(parts[1]), int(parts[0]))
        except ValueError:
            pass
    return (9999, 99)


def check_value(field, value):
    if field not in FIELDS:
        return None, "This is not a bill field."
    if value is None:
        return None, None
    if isinstance(value, Decimal):
        return _fmt(value), None
    if isinstance(value, str) and value.strip() == "":
        return None, None
    if field in GST_FIELDS:
        clean = clean_id(str(value))
        problem = gstin_problem(clean)
        if problem:
            return None, "Please check the number: " + problem + "."
        return clean, None
    if field == "invoice_date":
        date = parse_date(str(value).strip())
        if not date:
            return None, "This is not a date. Write it as DD-MM-YYYY."
        return date, None
    if field == "invoice_no":
        return str(value).strip(), None
    if field in AMOUNT_FIELDS:
        amount = parse_money(str(value).strip())
        if amount is None:
            return None, "This is not an amount."
        return _fmt(amount), None
    return None, "This is not a bill field."


class Register:
    def __init__(self, folder):
        self.folder = os.fspath(folder)
        self.path = os.path.join(self.folder, "register.json")
        self.lock = threading.RLock()
        os.makedirs(self.folder, exist_ok=True)
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as f:
                data = json.load(f)
        else:
            data = {"own": None, "firm": "", "bills": []}
        self.data = {
            "own": data.get("own"),
            "firm": data.get("firm", ""),
            "bills": data.get("bills", []),
            "removed": data.get("removed", []),
            "names": data.get("names", {}),
        }

    own = property(lambda self: self.data["own"])
    firm = property(lambda self: self.data["firm"])
    bills = property(lambda self: self.data["bills"])

    def set_firm(self, own, firm):
        """Reason in plain words when the number is wrong, else None."""
        own = clean_id(own)
        if own and gstin_problem(own):
            return "Please check the GST number: " + gstin_problem(own) + "."
        with self.lock:
            self.data["own"], self.data["firm"] = own, str(firm or "").strip()[:80]
            for bill in self.bills:
                bill["notes"] = renote(bill, own)
            self._save()

    def copies(self):
        """{id: id of the first one} for bills that are in the register a second time. They are shown, but never counted.
        Of two pages of one bill, the one with the total is the bill, whichever came first."""
        with self.lock:
            first, out = {}, {}
            for b in sorted(self.bills, key=lambda b: _value(b, "grand_total") is None):
                key = _value(b, "supplier_gstin"), plain(_value(b, "invoice_no")), _value(b, "invoice_date")
                if all(key):
                    if key in first:
                        out[b["id"]] = first[key]
                    first.setdefault(key, b["id"])
            return out

    def counted(self):
        """The bills that make up the register: every value is settled, and each bill once."""
        with self.lock:
            twice = self.copies()
            return [b for b in self.bills if b["id"] not in twice and self.state(b) == "ready"]

    def names(self):
        """{GST number: supplier's name}, as the portal writes it, else as printed on most of the bills."""
        with self.lock:
            seen = {}
            for b in self.bills:
                if b.get("name") and _value(b, "supplier_gstin"):
                    seen.setdefault(_value(b, "supplier_gstin"), Counter())[b["name"].upper()] += 1
            return {g: c.most_common(1)[0][0] for g, c in seen.items()} | self.data["names"]

    def learn_names(self, names):
        with self.lock:
            self.data["names"].update({g: n for g, n in names.items() if n})
            self._save()

    def suppliers(self):
        """GST numbers that were settled on earlier bills. They help to read a badly printed one."""
        with self.lock:
            return sorted({_value(b, "supplier_gstin") for b in self.bills if b["fields"]["supplier_gstin"]["sure"] and _value(b, "supplier_gstin")})

    def _save(self):
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=self.folder,
                                         suffix=".tmp", delete=False) as f:
            json.dump(self.data, f, ensure_ascii=False, indent=1)
            tmp = f.name
        os.replace(tmp, self.path)

    def _next_id(self):
        nums = []
        for bill in self.data.get("bills", []) + self.data.get("removed", []):
            bid = bill.get("id", "")
            if isinstance(bid, str) and bid.startswith("b") and bid[1:].isdigit():
                nums.append(int(bid[1:]))
        return "b%04d" % (max(nums, default=0) + 1)

    def add(self, bill):
        with self.lock:
            if not bill.get("id"):
                bill["id"] = self._next_id()
            supplier = bill["fields"]["supplier_gstin"]
            if not supplier["sure"]:  # somebody has to say it: offer the usual suppliers
                same = [g for g, n in self.names().items() if n == (bill.get("name") or "").upper() and g in self.suppliers()]
                supplier["why"] += [f"earlier bills of {bill['name']} carry {g}" for g in same[:1]]
                supplier["choices"] = [g for g in dict.fromkeys(same + supplier["choices"] + ([] if same else self.suppliers())) if g != supplier["value"]][:4]
            self.data["bills"].append(bill)
            self._save()
            return bill

    def get(self, id):
        with self.lock:
            for bill in self.data.get("bills", []):
                if bill.get("id") == id:
                    return bill
            return None

    def remove(self, id):
        with self.lock:
            bills = self.data.get("bills", [])
            for i, bill in enumerate(bills):
                if bill.get("id") == id:
                    bills.pop(i)
                    self.data.setdefault("removed", []).append(bill)
                    self._save()
                    return bill
            return None

    def set(self, id, field, value):
        with self.lock:
            bill = self.get(id)
            if bill is None:
                return None, "This bill is not in the register."
            clean, reason = check_value(field, value)
            if reason is not None:
                return None, reason
            info = bill.setdefault("fields", {}).setdefault(
                field, {"value": None, "sure": False, "by": "program",
                        "why": [], "choices": [], "spot": None})
            if "was" not in info:
                info["was"] = info.get("value")
            info["value"] = clean
            info["sure"] = True
            info["by"] = "person"
            bill["notes"] = renote(bill, self.own)
            self._save()
            return bill, None

    def confirm(self, id):
        with self.lock:
            bill = self.get(id)
            if bill is None:
                return None
            fields = bill.setdefault("fields", {})
            for field in FIELDS:
                info = fields.get(field)
                if info is None:
                    fields[field] = {"value": None, "sure": True, "by": "person",
                                     "why": [], "choices": [], "spot": None}
                else:
                    if not info.get("sure"):
                        info["by"] = "person"
                    info["sure"] = True
            bill["notes"] = renote(bill, self.own)
            self._save()
            return bill

    def state(self, bill):
        with self.lock:
            fields = bill.get("fields", {})
            for field in FIELDS:
                if not fields.get(field, {}).get("sure"):
                    return "check"
            return "ready"

    def word(self, bill):
        """The state in the words of the Excel file."""
        first = self.copies().get(bill["id"])
        return f"same bill as {first}, not counted" if first else "ready" if self.state(bill) == "ready" else "not checked yet"

    def problems(self):
        with self.lock:
            bills = self.data.get("bills", [])
            notes = []
            by_number = {}
            by_day = {}
            for bill in bills:
                supplier = _value(bill, "supplier_gstin")
                number = _value(bill, "invoice_no")
                date = _value(bill, "invoice_date")
                total = _value(bill, "grand_total")
                if supplier and number:
                    by_number.setdefault((supplier, number), []).append(bill)
                if supplier and number and date and total:
                    by_day.setdefault((supplier, date, total), []).append(bill)
            for group in by_number.values():
                if len(group) > 1:
                    ids = [b.get("id", "") for b in group]
                    notes.append({
                        "kind": "duplicate_bill",
                        "text": "This bill is in the register twice: " + _join_ids(ids),
                        "ids": ids,
                    })
            for group in by_day.values():
                numbers = {_value(b, "invoice_no") for b in group}
                if len(numbers) > 1:
                    ids = [b.get("id", "") for b in group]
                    notes.append({
                        "kind": "same_supplier_date_total",
                        "text": "These bills have the same supplier, date and total but different bill numbers: "
                                + _join_ids(ids) + ". Please check.",
                        "ids": ids,
                    })
            return notes

    def totals(self):
        with self.lock:
            bills = self.data.get("bills", [])
            ready, twice = self.counted(), self.copies()
            taxable = Decimal("0")
            cgst = Decimal("0")
            sgst = Decimal("0")
            igst = Decimal("0")
            at_risk = Decimal("0")
            for bill in ready:
                taxable += _dec(_value(bill, "taxable_value"))
                c = _dec(_value(bill, "cgst"))
                s = _dec(_value(bill, "sgst"))
                i = _dec(_value(bill, "igst"))
                cgst += c
                sgst += s
                igst += i
                tax = c + s + i
                for note in bill.get("notes", []):
                    if note.get("rupees") not in (None, ""):
                        at_risk += tax
                        break
            tax = cgst + sgst + igst
            return {
                "bills": len(bills),
                "ready": len(ready),
                "check": sum(self.state(b) != "ready" for b in bills),
                "twice": len(twice),
                "taxable": _fmt(taxable),
                "tax": _fmt(tax),
                "credit_safe": _fmt(tax - at_risk),
                "at_risk": _fmt(at_risk),
            }

    def months(self):
        with self.lock:
            groups = {}
            for bill in self.counted():
                month = _month(_value(bill, "invoice_date"))
                group = groups.setdefault(month, {
                    "bills": 0, "taxable": Decimal("0"), "cgst": Decimal("0"),
                    "sgst": Decimal("0"), "igst": Decimal("0"), "total": Decimal("0"),
                })
                group["bills"] += 1
                group["taxable"] += _dec(_value(bill, "taxable_value"))
                group["cgst"] += _dec(_value(bill, "cgst"))
                group["sgst"] += _dec(_value(bill, "sgst"))
                group["igst"] += _dec(_value(bill, "igst"))
                group["total"] += _dec(_value(bill, "grand_total"))
            out = []
            for month in sorted(groups, key=_month_key):
                group = groups[month]
                out.append({
                    "month": month,
                    "bills": group["bills"],
                    "taxable": _fmt(group["taxable"]),
                    "cgst": _fmt(group["cgst"]),
                    "sgst": _fmt(group["sgst"]),
                    "igst": _fmt(group["igst"]),
                    "total": _fmt(group["total"]),
                })
            return out

    def table(self):
        with self.lock:
            head = ["Date", "Supplier", "Supplier GST number", "Bill number", "Taxable value",
                    "CGST", "SGST", "IGST", "Total", "Rates", "State",
                    "To look at", "File", "Id"]
            rows, names = [], self.names()
            for bill in self.data.get("bills", []):
                rates = " + ".join(
                    str(s.get("rate", "")) + "%"
                    for s in bill.get("slabs", [])
                    if s.get("rate") not in (None, "")
                )
                state = self.word(bill)
                rows.append([
                    _cell(bill, "invoice_date"),
                    names.get(_value(bill, "supplier_gstin"), ""),
                    _cell(bill, "supplier_gstin"),
                    _cell(bill, "invoice_no"),
                    _cell(bill, "taxable_value"),
                    _cell(bill, "cgst"),
                    _cell(bill, "sgst"),
                    _cell(bill, "igst"),
                    _cell(bill, "grand_total"),
                    rates,
                    state,
                    _notes_text(bill),
                    bill.get("file", ""),
                    bill.get("id", ""),
                ])
            return head, rows

    def rate_table(self):
        with self.lock:
            head = ["Date", "Supplier GST number", "Bill number", "Rate",
                    "Taxable value", "Tax", "State", "File", "Id"]
            rows = []
            for bill in self.data.get("bills", []):
                state = self.word(bill)
                slabs = bill.get("slabs", [])
                if not slabs:
                    slabs = [{"rate": "", "taxable": "", "tax": ""}]
                for slab in slabs:
                    rows.append([
                        _cell(bill, "invoice_date"),
                        _cell(bill, "supplier_gstin"),
                        _cell(bill, "invoice_no"),
                        *(Decimal(slab[k]) if slab.get(k) else None for k in ("rate", "taxable", "tax")),
                        state,
                        bill.get("file", ""),
                        bill.get("id", ""),
                    ])
            return head, rows

    def export(self, kind):
        with self.lock:
            if kind == "xlsx":
                buf = io.BytesIO()
                head, rows = self.table()
                rhead, rrows = self.rate_table()
                lhead = ["Id", "File", "State", "To look at"]
                lrows = []
                for bill in self.data.get("bills", []):
                    state = self.word(bill)
                    text = _notes_text(bill)
                    if state != "ready" and not text:
                        text = "Some values are not checked yet."
                    if state != "ready" or text:
                        lrows.append([bill.get("id", ""), bill.get("file", ""), state, text])
                sheets = [
                    {"name": "Purchase register", "head": head, "rows": rows,
                     "widths": [12, 30, 20, 16, 14, 11, 11, 11, 13, 14, 30, 50, 20, 8]},
                    {"name": "By rate", "head": rhead, "rows": rrows,
                     "widths": [12, 20, 12, 8, 14, 12, 16, 16, 8]},
                    {"name": "To look at", "head": lhead, "rows": lrows,
                     "widths": [8, 16, 16, 60]},
                ]
                write_xlsx(buf, sheets)
                return ("purchase_register.xlsx",
                        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        buf.getvalue())
            if kind == "csv":
                buf = io.BytesIO()
                head, rows = self.table()
                write_csv(buf, head, rows)
                return "purchase_register.csv", "text/csv", buf.getvalue()
            raise ValueError("Export kind must be xlsx or csv.")
