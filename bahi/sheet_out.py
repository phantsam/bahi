"""Write purchase register sheets as Excel or CSV files."""

import re
import zipfile
from datetime import date
from decimal import Decimal

_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
_DATE_RE = re.compile(r"^(\d{2})-(\d{2})-(\d{4})$")
_NUMBER_RE = re.compile(r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)$")
_BAD_SHEET = re.compile(r"[\[\]:*?/\\]")

_STYLES = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
<numFmts count="2">
<numFmt numFmtId="164" formatCode="#,##0.00"/>
<numFmt numFmtId="165" formatCode="dd-mm-yyyy"/>
</numFmts>
<fonts count="2">
<font><sz val="11"/><name val="Calibri"/><family val="2"/></font>
<font><b/><sz val="11"/><name val="Calibri"/><family val="2"/></font>
</fonts>
<fills count="5">
<fill><patternFill patternType="none"/></fill>
<fill><patternFill patternType="gray125"/></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FFE7E6E6"/><bgColor indexed="64"/></patternFill></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FFFFF2CC"/><bgColor indexed="64"/></patternFill></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FFFFC7CE"/><bgColor indexed="64"/></patternFill></fill>
</fills>
<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>
<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
<cellXfs count="10">
<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
<xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"/>
<xf numFmtId="164" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>
<xf numFmtId="165" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>
<xf numFmtId="0" fontId="0" fillId="3" borderId="0" xfId="0" applyFill="1"/>
<xf numFmtId="0" fontId="0" fillId="4" borderId="0" xfId="0" applyFill="1"/>
<xf numFmtId="164" fontId="0" fillId="3" borderId="0" xfId="0" applyNumberFormat="1" applyFill="1"/>
<xf numFmtId="165" fontId="0" fillId="3" borderId="0" xfId="0" applyNumberFormat="1" applyFill="1"/>
<xf numFmtId="164" fontId="0" fillId="4" borderId="0" xfId="0" applyNumberFormat="1" applyFill="1"/>
<xf numFmtId="165" fontId="0" fillId="4" borderId="0" xfId="0" applyNumberFormat="1" applyFill="1"/>
</cellXfs>
<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>
</styleSheet>'''


def _col_letter(num):
    out = ""
    while num:
        num, rem = divmod(num - 1, 26)
        out = chr(65 + rem) + out
    return out


def _esc(text):
    text = str(text)
    text = "".join(ch for ch in text if ch in "\t\n\r" or 32 <= ord(ch) < 0xD800 or 0xDFFF < ord(ch) < 0xFFFE or ord(ch) > 0xFFFF)
    return (text.replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def _date_serial(text, head):
    if "date" not in head.lower():
        return None
    match = _DATE_RE.match(text)
    if not match:
        return None
    try:
        d = date(int(match.group(3)), int(match.group(2)), int(match.group(1)))
    except ValueError:
        return None
    if d < date(1900, 1, 1):
        return None
    base = date(1899, 12, 31) if d < date(1900, 3, 1) else date(1899, 12, 30)
    return (d - base).days


def _cell(ref, value, head):
    mark = None
    if isinstance(value, tuple) and len(value) == 2 and value[1] in ("warn", "bad"):
        value, mark = value
    if value is None:
        style = 4 if mark == "warn" else 5 if mark == "bad" else 0
        return '<c r="%s" s="%d"/>' % (ref, style)
    if isinstance(value, Decimal):
        style = 6 if mark == "warn" else 8 if mark == "bad" else 2
        return '<c r="%s" s="%d"><v>%s</v></c>' % (ref, style, format(value, "f"))
    if isinstance(value, int) and not isinstance(value, bool):
        style = 4 if mark == "warn" else 5 if mark == "bad" else 0
        return '<c r="%s" s="%d"><v>%d</v></c>' % (ref, style, value)
    text = str(value)
    serial = _date_serial(text, head) if isinstance(value, str) else None
    if serial is not None:
        style = 7 if mark == "warn" else 9 if mark == "bad" else 3
        return '<c r="%s" s="%d"><v>%d</v></c>' % (ref, style, serial)
    style = 4 if mark == "warn" else 5 if mark == "bad" else 0
    return ('<c r="%s" s="%d" t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>'
            % (ref, style, _esc(text)))


def _sheet_names(sheets):
    seen = set()
    names = []
    for i, sheet in enumerate(sheets, start=1):
        raw = sheet.get("name")
        name = _BAD_SHEET.sub("_", "" if raw is None else str(raw))[:31]
        if not name:
            name = "Sheet%d" % i
        base = name
        k = 2
        while name.lower() in seen:
            suffix = "_%d" % k
            name = base[:31 - len(suffix)] + suffix
            k += 1
        seen.add(name.lower())
        names.append(name)
    return names


def _sheet_xml(sheet):
    head = sheet.get("head") or []
    head = ["" if h is None else str(h) for h in head]
    rows = sheet.get("rows") or []
    max_cols = max([len(head)] + [len(row) for row in rows] + [1])
    out = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<worksheet xmlns="' + _NS + '">',
        '<sheetViews><sheetView workbookViewId="0">'
        '<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
        '<selection pane="bottomLeft" activeCell="A2" sqref="A2"/>'
        '</sheetView></sheetViews>',
        '<sheetFormatPr defaultRowHeight="15"/>',
    ]
    widths = sheet.get("widths")
    if widths:
        cols = []
        for i, width in enumerate(widths, start=1):
            if width is not None:
                cols.append('<col min="%d" max="%d" width="%s" customWidth="1"/>' % (i, i, width))
        if cols:
            out.append("<cols>" + "".join(cols) + "</cols>")
    out.append("<sheetData>")
    hcells = []
    for c in range(max_cols):
        text = head[c] if c < len(head) else ""
        hcells.append('<c r="%s1" s="1" t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>'
                      % (_col_letter(c + 1), _esc(text)))
    out.append('<row r="1">' + "".join(hcells) + "</row>")
    for r_idx, row in enumerate(rows, start=2):
        cells = []
        for c, value in enumerate(row):
            h = head[c] if c < len(head) else ""
            cells.append(_cell(_col_letter(c + 1) + str(r_idx), value, h))
        out.append('<row r="%d">%s</row>' % (r_idx, "".join(cells)))
    out.append("</sheetData>")
    out.append('<autoFilter ref="A1:%s%d"/>' % (_col_letter(max_cols), 1 + len(rows)))
    out.append("</worksheet>")
    return "".join(out)


def write_xlsx(path_or_file, sheets):
    if not sheets:
        sheets = [{"name": "Sheet1", "head": [], "rows": [], "widths": None}]
    names = _sheet_names(sheets)
    n = len(sheets)
    sheet_roles = "".join(
        '<Override PartName="/xl/worksheets/sheet%d.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' % i
        for i in range(1, n + 1)
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/styles.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
        + sheet_roles + '</Types>'
    )
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="xl/workbook.xml"/>'
        '</Relationships>'
    )
    wb_sheets = "".join(
        '<sheet name="%s" sheetId="%d" r:id="rId%d"/>' % (_esc(name), i, i)
        for i, name in enumerate(names, start=1)
    )
    workbook = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<sheets>' + wb_sheets + '</sheets></workbook>'
    )
    wb_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        + "".join(
            '<Relationship Id="rId%d" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
            'Target="worksheets/sheet%d.xml"/>' % (i, i)
            for i in range(1, n + 1)
        )
        + '<Relationship Id="rId%d" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" '
        'Target="styles.xml"/>' % (n + 1)
        + '</Relationships>'
    )
    with zipfile.ZipFile(path_or_file, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("xl/workbook.xml", workbook)
        zf.writestr("xl/_rels/workbook.xml.rels", wb_rels)
        zf.writestr("xl/styles.xml", _STYLES)
        for i, name in enumerate(names, start=1):
            zf.writestr("xl/worksheets/sheet%d.xml" % i, _sheet_xml(sheets[i - 1]))


def _csv_text(value):
    if isinstance(value, tuple) and len(value) == 2 and value[1] in ("warn", "bad"):
        value = value[0]
    if value is None:
        text = ""
    elif isinstance(value, Decimal):
        text = format(value, "f")
    else:
        text = str(value)
    if text and text[0] in "=+-@\t" and not _NUMBER_RE.match(text):
        text = "'" + text
    if any(ch in text for ch in ',"\r\n'):
        text = '"' + text.replace('"', '""') + '"'
    return text


def _csv_line(values):
    return ",".join(_csv_text(value) for value in values) + "\r\n"


def write_csv(path_or_file, head, rows):
    text = "\ufeff" + _csv_line(head) + "".join(_csv_line(row) for row in rows)
    if hasattr(path_or_file, "write"):
        try:
            path_or_file.write(text)
        except TypeError:
            path_or_file.write(text.encode("utf-8"))
    else:
        with open(path_or_file, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
