"""Ruled tables of a PDF that has a text layer, read from the lines and rectangles the PDF draws (pdfplumber, MIT licence), so that a table of the printed page is a table of the Act:
the same rows, the same columns, merged cells (colspan / rowspan) and the text of every cell, instead of lines of text put together by their spaces.

For a page with a table the text of the page is read in bands (xpdf's pdftotext cuts a page by its top and bottom margin): the band above the table, a line that stands for the table, the
band under it. The line is  \\x04TBL<letters>\\x04  (letters, not digits: a line of the same shape on every page would be taken for a running head); the HTML of the table is in REGISTRY under that
text and scripts/act_parser_generic.py puts it where the line is. The result of a document is kept in the OCR cache folder (tables.json) so the next run does not read the PDF again.
Pages that are scans have no lines to read: they keep the table detection from the spacing of the text (scripts/act_layout.py).
"""
import html as html_lib
import json
import os
import re
import subprocess
import sys

SENT = "\x04"
SENT_RE = re.compile(SENT + "TBL([a-j]+)" + SENT)
REGISTRY = {}        # sentinel text -> {"html": ..., "plain": ...}
_NEXT = [0]


def _letters(n):
    return "".join("abcdefghij"[int(d)] for d in str(n))


def sentinel(html, plain):
    _NEXT[0] += 1
    key = f"{SENT}TBL{_letters(_NEXT[0])}{SENT}"
    REGISTRY[key] = {"html": html, "plain": plain}
    return key


def expand(text):
    """The words of a table in place of its line (for the word counts of the checks)."""
    return SENT_RE.sub(lambda m: " " + REGISTRY.get(m.group(0), {}).get("plain", "") + " ", text) if SENT in text else text


def is_table_line(text):
    return bool(SENT_RE.fullmatch(text.strip()))


def _cell_text(page, bbox):
    try:
        text = page.crop(bbox, strict=False).extract_text(x_tolerance=1.5, y_tolerance=2) or ""
    except Exception:  # noqa: BLE001
        text = ""
    return re.sub(r"\s+", " ", text).strip()


def _grid(table, page):
    """-> (rows of cells [(text, colspan, rowspan)] with None where a merged cell covers the place, number of columns) from the cell boxes of a pdfplumber table."""
    cells = [c for c in table.cells if c]
    xs = sorted({round(c[0]) for c in cells} | {round(c[2]) for c in cells})
    ys = sorted({round(c[1]) for c in cells} | {round(c[3]) for c in cells})

    def snap(values, v):
        v = round(v)
        return min(range(len(values)), key=lambda i: abs(values[i] - v))

    # near-equal coordinates are one line of the grid
    def merge(vals):
        out = []
        for v in vals:
            if out and v - out[-1] <= 2:
                continue
            out.append(v)
        return out

    xs, ys = merge(xs), merge(ys)
    grid = [[None] * (len(xs) - 1) for _ in range(len(ys) - 1)]
    for c in cells:
        i0, i1, j0, j1 = snap(xs, c[0]), snap(xs, c[2]), snap(ys, c[1]), snap(ys, c[3])
        if i1 <= i0 or j1 <= j0:
            continue
        grid[j0][i0] = (_cell_text(page, c), i1 - i0, j1 - j0)
        for jj in range(j0, j1):
            for ii in range(i0, i1):
                if (jj, ii) != (j0, i0) and grid[jj][ii] is None:
                    grid[jj][ii] = ""
    return grid, len(xs) - 1


SERIAL = re.compile(r"^(?:\(?\d{1,3}[A-Za-z]?[.)]?|\(?[ivxIVX]{1,5}[.)]|\(?[a-zA-Z][.)])$")


def table_html(page, table):
    grid, ncols = _grid(table, page)
    if len(grid) < 2 or ncols < 2:
        return None
    filled = sum(1 for row in grid for c in row if c and c[0])
    if filled < 4:
        return None
    # heading rows: the rows above the first one that starts with a serial number (at most three; the first row when nothing else tells)
    head = 0
    for r, row in enumerate(grid[:4]):
        first = next((c for c in row if c), None)
        if first and first[0] and SERIAL.match(first[0]) and r > 0 and not re.fullmatch(r"\(?\d{1,2}\)?", first[0]):
            break
        head = r + 1
    head = min(head, 3) if len(grid) > 2 else 0
    rows_html = []
    plain = []
    for r, row in enumerate(grid):
        tag = "th" if r < head else "td"
        parts = []
        for c in row:
            if c is None or c == "":
                continue
            text, cs, rs = c
            plain.append(text)
            attrs = (f' colspan="{cs}"' if cs > 1 else "") + (f' rowspan="{rs}"' if rs > 1 else "")
            parts.append(f"<{tag}{attrs}>{html_lib.escape(text, quote=False)}</{tag}>")
        rows_html.append("<tr>" + "".join(parts) + "</tr>")
    body = ""
    if head:
        body = f"<thead>{''.join(rows_html[:head])}</thead><tbody>{''.join(rows_html[head:])}</tbody>"
    else:
        body = f"<tbody>{''.join(rows_html)}</tbody>"
    return f"<table>{body}</table>", " ".join(plain)


def candidate_pages(texts):
    """Pages whose text looks as if it carries a table (lines with columns): only these are looked at with pdfplumber (it is slow)."""
    out = []
    for i, text in enumerate(texts):
        lines = [l for l in text.split(chr(10)) if l.strip()]
        columned = sum(1 for l in lines if len(re.findall(r"\S(?: {3,}|\t)\S", l.strip())) >= 1)
        if columned >= 3:
            out.append(i + 1)
    return out


def read_tables(pdf_path, pages, cache_file):
    """{page: [{"bbox": (x0, top, x1, bottom), "html": ..., "plain": ...}]} for the given pages (kept in cache_file for the next run)."""
    cache = {}
    if cache_file and os.path.exists(cache_file):
        cache = json.load(open(cache_file, encoding="utf-8"))
    todo = [p for p in pages if str(p) not in cache]
    if todo:
        import pdfplumber
        pdf = pdfplumber.open(str(pdf_path))
        for p in todo:
            found = []
            try:
                page = pdf.pages[p - 1]
                for t in page.find_tables():
                    built = table_html(page, t)
                    if built:
                        found.append({"bbox": [round(v, 1) for v in t.bbox], "html": built[0], "plain": built[1], "height": float(page.height)})
            except Exception as error:  # noqa: BLE001
                print(f"   (tables of page {p}: {str(error)[:60]})", file=sys.stderr)
            cache[str(p)] = found
        pdf.close()
        if cache_file:
            os.makedirs(os.path.dirname(cache_file), exist_ok=True)
            json.dump(cache, open(cache_file, "w", encoding="utf-8"))
    return {int(p): v for p, v in cache.items() if p in {str(x) for x in pages}}


def _tokens(text):
    return re.findall(r"[A-Za-z]{2,}|\d+", text.lower())


def agrees(table_plain, region_text):
    """The words of the table cells must be the words pdftotext reads in the same region (97% either way): cells cut in pieces or letters that came out apart are not a safe table."""
    import collections
    a, b = collections.Counter(_tokens(table_plain)), collections.Counter(_tokens(region_text))
    if not b or not a:
        return False
    common = sum((a & b).values())
    return common >= 0.97 * sum(b.values()) and common >= 0.97 * sum(a.values())


def compose_page(exe, pdf_path, page_no, tables, flags, normalize):
    """The text of a page with its tables: the bands between the tables are read by pdftotext (-margint / -marginb), a table is the line of its sentinel. A table whose words are not the
    words of its region is not used (its region stays text)."""
    tables = sorted(tables, key=lambda t: t["bbox"][1])
    height = tables[0]["height"]
    good = []
    for t in tables:
        region = _band(exe, pdf_path, page_no, t["bbox"][1], t["bbox"][3], height, flags)
        if agrees(t["plain"], region):
            good.append(t)
    if not good:
        return None
    pieces, cursor = [], 0.0
    for t in good:
        top, bottom = t["bbox"][1], t["bbox"][3]
        if top - cursor > 4:
            pieces.append(_band(exe, pdf_path, page_no, cursor, top, height, flags))
        pieces.append(sentinel(t["html"], t["plain"]))
        cursor = bottom
    if height - cursor > 4:
        pieces.append(_band(exe, pdf_path, page_no, cursor, height, height, flags))
    return normalize(chr(10).join(p for p in pieces if p.strip()))


def _band(exe, pdf_path, page_no, top, bottom, height, flags):
    out = subprocess.run([exe, *flags, "-nodiag", "-enc", "UTF-8", "-eol", "unix", "-f", str(page_no), "-l", str(page_no), "-margint", str(int(max(0, top - 1))), "-marginb", str(int(max(0, height - bottom - 1))),
                          str(pdf_path), "-"], capture_output=True).stdout.decode("utf-8", "replace")
    return out.replace("\f", "").rstrip(chr(10))
