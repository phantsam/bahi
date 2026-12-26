"""Read an .xlsx workbook into a mapping of sheet names to rows of cells."""

import io
import posixpath
import zipfile
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation, ROUND_FLOOR


MAX_UNPACKED = 200 * 1024 * 1024
BUILTIN_DATE = set(range(14, 23)) | set(range(45, 48))


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def _read_xml(zf, name, required=True):
    try:
        data = zf.read(name)
    except KeyError:
        if required:
            raise
        return None
    if b"<!doctype" in data.lower():
        raise ValueError("XML with DOCTYPE is not allowed")
    return ET.fromstring(data)


def _resolve(base, target):
    if target.startswith("/"):
        return posixpath.normpath(target.lstrip("/"))
    return posixpath.normpath(posixpath.join(posixpath.dirname(base), target))


def _read_rels(zf, part):
    name = posixpath.join(posixpath.dirname(part), "_rels", posixpath.basename(part) + ".rels")
    root = _read_xml(zf, name, required=False)
    out = {}
    if root is None:
        return out
    for rel in root:
        if _local(rel.tag) == "Relationship":
            rid = rel.get("Id")
            target = rel.get("Target")
            typ = rel.get("Type") or ""
            if rid and target:
                out[rid] = (target, typ)
    return out


def _text_of(elem):
    parts = []
    for child in elem:
        tag = _local(child.tag)
        if tag == "t":
            parts.append(child.text or "")
        elif tag == "r":
            for sub in child:
                if _local(sub.tag) == "t":
                    parts.append(sub.text or "")
    return "".join(parts)


def _read_shared(zf, path):
    root = _read_xml(zf, path, required=False)
    if root is None:
        return []
    return [_text_of(si) for si in root if _local(si.tag) == "si"]


def _is_date_format(code):
    out = []
    i = 0
    n = len(code)
    while i < n:
        ch = code[i]
        if ch == '"':
            i += 1
            while i < n and code[i] != '"':
                i += 1
            i += 1
        elif ch == "\\":
            i += 2
        elif ch == "[":
            i += 1
            while i < n and code[i] != "]":
                i += 1
            i += 1
        elif ch in "_*":
            i += 2
        else:
            out.append(ch.lower())
            i += 1
    text = "".join(out)
    return "y" in text or ("d" in text and "m" in text)


def _read_date_styles(zf, path):
    root = _read_xml(zf, path, required=False)
    if root is None:
        return set()
    num_fmts = {}
    cell_xfs = []
    for child in root:
        tag = _local(child.tag)
        if tag == "numFmts":
            for nf in child:
                if _local(nf.tag) == "numFmt":
                    try:
                        fid = int(nf.get("numFmtId", ""))
                    except ValueError:
                        continue
                    num_fmts[fid] = nf.get("formatCode") or ""
        elif tag == "cellXfs":
            for xf in child:
                if _local(xf.tag) == "xf":
                    cell_xfs.append(xf)
    out = set()
    for i, xf in enumerate(cell_xfs):
        try:
            fid = int(xf.get("numFmtId", "0"))
        except ValueError:
            fid = 0
        if fid in BUILTIN_DATE or (fid in num_fmts and _is_date_format(num_fmts[fid])):
            out.add(i)
    return out


def _excel_date(value):
    n = int(value.to_integral_value(rounding=ROUND_FLOOR))
    if n == 60:
        return "29-02-1900"
    if n < 60:
        d = date(1899, 12, 31) + timedelta(days=n)
    else:
        d = date(1899, 12, 30) + timedelta(days=n)
    return f"{d.day:02d}-{d.month:02d}-{d.year:04d}"


def _cell_value(cell, shared, date_styles):
    t = cell.get("t")
    s = cell.get("s")
    v = None
    inline = None
    for child in cell:
        tag = _local(child.tag)
        if tag == "v":
            v = child
        elif tag == "is":
            inline = child

    if t == "inlineStr":
        if inline is not None:
            return _text_of(inline)
        if v is not None:
            return v.text or ""
        return None
    if t == "s":
        if v is None:
            return None
        try:
            idx = int((v.text or "").strip())
            if idx < 0:
                return None
            return shared[idx]
        except (ValueError, IndexError):
            return None
    if t == "b":
        if v is None:
            return None
        text = (v.text or "").strip().upper()
        if not text:
            return None
        return "TRUE" if text in ("1", "TRUE") else "FALSE"
    if t in ("str", "e", "d"):
        if v is None:
            return None
        return v.text or ""
    if v is None:
        return None
    text = (v.text or "").strip()
    if not text:
        return None
    try:
        num = Decimal(text)
    except InvalidOperation:
        return text
    if s is not None and date_styles:
        try:
            idx = int(s)
        except ValueError:
            idx = None
        if idx in date_styles:
            return _excel_date(num)
    return num


def _col(ref):
    n = 0
    for ch in ref:
        if "A" <= ch <= "Z":
            n = n * 26 + ord(ch) - 64
        elif "a" <= ch <= "z":
            n = n * 26 + ord(ch) - 96
        else:
            break
    return n - 1


def _read_sheet(root, shared, date_styles):
    data = None
    for child in root:
        if _local(child.tag) == "sheetData":
            data = child
            break
    if data is None:
        return []

    rows = {}
    max_col = -1
    last_r = 0
    for row in data:
        if _local(row.tag) != "row":
            continue
        try:
            r = int(row.get("r", ""))
        except (TypeError, ValueError):
            r = last_r + 1
        if not 0 < r <= 1048576:  # Excel has no more rows
            continue
        last_r = r
        last_c = -1
        for cell in row:
            if _local(cell.tag) != "c":
                continue
            ref = cell.get("r")
            col = _col(ref) if ref else last_c + 1
            if not 0 <= col < 16384:
                continue
            last_c = col
            value = _cell_value(cell, shared, date_styles)
            if value is not None:
                rows.setdefault(r, {})[col] = value
                if col > max_col:
                    max_col = col

    if not rows:
        return []
    max_row = max(rows)
    width = max_col + 1
    out = []
    for r in range(1, max_row + 1):
        line = [None] * width
        for c, value in rows.get(r, {}).items():
            line[c] = value
        out.append(line)
    return out


def read_xlsx(path_or_bytes):
    source = io.BytesIO(path_or_bytes) if isinstance(path_or_bytes, (bytes, bytearray)) else path_or_bytes
    with zipfile.ZipFile(source) as zf:
        if sum(info.file_size for info in zf.infolist()) > MAX_UNPACKED:
            raise ValueError("xlsx file unpacks to more than 200 MB")

        wb_path = "xl/workbook.xml"
        workbook = _read_xml(zf, wb_path)
        rels = _read_rels(zf, wb_path)

        shared_path = "xl/sharedStrings.xml"
        styles_path = "xl/styles.xml"
        for target, typ in rels.values():
            kind = typ.rsplit("/", 1)[-1]
            if kind == "sharedStrings":
                shared_path = _resolve(wb_path, target)
            elif kind == "styles":
                styles_path = _resolve(wb_path, target)

        shared = _read_shared(zf, shared_path)
        date_styles = _read_date_styles(zf, styles_path)

        result = {}
        for sheet in workbook.iter():
            if _local(sheet.tag) != "sheet":
                continue
            name = sheet.get("name")
            rid = None
            for key, value in sheet.attrib.items():
                if _local(key) == "id":
                    rid = value
                    break
            if name is None or rid not in rels:
                continue
            path = _resolve(wb_path, rels[rid][0])
            root = _read_xml(zf, path)
            result[name] = _read_sheet(root, shared, date_styles)
        return result
