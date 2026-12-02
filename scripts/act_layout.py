"""Keeps the look of a form, a schedule or a table of a printed instrument: what is centred stays centred, what is indented stays indented, a form's lines stay on their lines
and a table keeps its columns and rows (a cell that runs over several printed lines is still one cell).

scripts/act_parser_generic.py calls `table_blocks` for every body of text (a table is cut out of the lines) and `layout_paragraphs` for the schedules and forms.
Everything works on lines of the form (indent, text, raw, page): `raw` is the line as the text layer printed it, with the spaces between the columns still in it.
"""
import html as html_lib
import re
from collections import defaultdict

NL = chr(10)
SERIAL = re.compile(r"^(?:\(?\d{1,3}[A-Za-z]?[.)]?|\(?[ivxIVX]{1,5}[.)]|\(?[a-zA-Z][.)]|\d{1,2}\.\d{1,2}(?:\.\d{1,2})?)$")
GAP = re.compile(r"\S+(?: {1,2}\S+)*")
DOTS = re.compile(r"(?:\s*\.){4,}|…{2,}|_{4,}")
MARKER = re.compile(r"^\s*(?:\x01\d+\x02\[\s*)*(?:\(?[0-9]{1,3}[A-Za-z]{0,2}[.)]|\([0-9a-zA-Z]{1,4}\)|[ivxIVX]{1,4}[.)]|[A-Z][.)])\s")
TOLERANCE = 2


def segments(indent, raw):
    """The runs of text of a line (two spaces at most inside a run) and the column each starts in: [(start, text)]."""
    return [(indent + m.start(), m.group(0).strip()) for m in GAP.finditer(raw) if m.group(0).strip()]


def _cluster(starts, support):
    """Column starts: positions that several lines share (within TOLERANCE)."""
    starts = sorted(starts)
    groups = []
    for s in starts:
        if groups and s - groups[-1][-1] <= TOLERANCE:
            groups[-1].append(s)
        else:
            groups.append([s])
    cols = []
    for g in groups:
        if len(g) >= support:
            cols.append(min(g))
    return cols


def _column_of(start, cols):
    best = 0
    for k, c in enumerate(cols):
        if start >= c - TOLERANCE:
            best = k
    return best


def table_blocks(lines, to_html_text, tidy, forms=False):
    """lines: [(indent, text, raw)] -> [("table", html, plain_text, first_line, last_line)] for each table found (indexes into `lines`)."""
    blocks = []
    prev_end = 0
    i, n = 0, len(lines)
    while i < n:
        ind, txt, raw = lines[i][:3]
        segs = segments(ind, raw)
        if len(segs) < 3:
            i += 1
            continue
        # extend the table over the lines that go with it
        j = i
        rows = []
        known = {s for s, _ in segs}
        while j < n:
            ind2, txt2, raw2 = lines[j][:3]
            sg = segments(ind2, raw2)
            if len(sg) >= 2:
                rows.append(sg)
                known.update(s for s, _ in sg)
                j += 1
                continue
            # one run only: part of a cell that runs over more than one printed line, when it sits under a column of the table
            if len(sg) == 1 and j > i and len(sg[0][1]) <= 70 and any(abs(sg[0][0] - k) <= TOLERANCE for k in known) and not MARKER.match(raw2):
                rows.append(sg)
                j += 1
                continue
            break
        multi = [r for r in rows if len(r) >= 2]
        header_only = forms and len(multi) == 1 and len(multi[0]) >= 4 and len(rows) == 1     # a form's column headings with nothing under them: the ruled empty table of the printed form
        if len(multi) < 2 and not header_only:
            i += 1
            continue
        support = 1 if header_only else max(2, int(0.2 * len(multi) + 0.5))
        cols = _cluster([s for r in multi for s, _ in r], support)
        if len(cols) < 2:
            i += 1
            continue
        grid = []
        for r in rows:
            cells = [""] * len(cols)
            for s, t in r:
                k = _column_of(s, cols)
                cells[k] = (cells[k] + " " + t).strip() if cells[k] else t
            grid.append(cells)
        # a register of a form (its columns are numbered 1 2 3 ... under headings that run over several printed lines, or it has five columns or more): cells cannot be put
        # together safely from the lines, so the block keeps the lines exactly as printed, in a preformatted block (the heading lines above it go with it)
        numbered_header = any(sum(1 for c in g if c and re.fullmatch(r"\d{1,2}(?:\s+\d{1,2})*", c.strip())) >= 2 for g in grid[:6])
        if forms and not header_only and (numbered_header or len(cols) >= 5):
            s = i
            # the heading lines of the columns are above it: up to the title of the form (capitals, "[See rule ...]")
            while s > prev_end and i - s < 14 and not (lines[s - 1][2].isupper() and len(lines[s - 1][2]) > 6) and not re.match(r"^[\[(]\s*(?:See|Vide|Refer)", lines[s - 1][2], flags=re.I):
                s -= 1
            block = lines[s:j]
            floor = min(b[0] for b in block)
            raw_lines = [" " * (b[0] - floor) + re.sub(r"\x01\d+\x02", "", b[2]) for b in block]
            blocks.append((s, j, "<pre>" + html_lib.escape(NL.join(raw_lines), quote=False) + "</pre>", " ".join(b[1] for b in block)))
            prev_end = i = j
            continue
        # rows: a line that has something in the first column starts a row, the lines under it go on with its cells
        serial_rows = sum(1 for g in grid if g[0] and SERIAL.match(g[0]))
        numbered = serial_rows >= 2 and serial_rows >= 0.4 * len(grid)
        built, header = [], []
        for g in grid:
            first = g[0]
            starts_row = bool(first) and (SERIAL.match(first) is not None if numbered else True)
            if numbered and not built and not (first and SERIAL.match(first)):
                header.append(g)         # the lines above the first numbered row are the heading of the columns
                continue
            if not built or starts_row:
                if built and not numbered and not any(g[1:]) and (first[:1].islower() or built[-1][0].endswith((",", "and", "of", "the", "to", "for", "or", "in", "with"))):
                    built[-1][0] = (built[-1][0] + " " + first).strip()      # the first column runs over two lines
                else:
                    built.append(list(g))
            else:
                for k, cell in enumerate(g):
                    if cell:
                        built[-1][k] = (built[-1][k] + " " + cell).strip() if built[-1][k] else cell
        if header:
            head = [""] * len(cols)
            for g in header:
                for k, cell in enumerate(g):
                    if cell:
                        head[k] = (head[k] + " " + cell).strip() if head[k] else cell
            built.insert(0, head)
            has_head = True
        else:
            has_head = len(built) >= 3 and not any(re.search(r"\d", c) and re.fullmatch(r"[\d.,\s]+", c) for c in built[0] if c)
        if header_only:
            built = [built[0], [""] * len(cols)]
            has_head = True
        if len(built) < 2:
            i += 1
            continue
        def cell_html(c, tag):
            return f"<{tag}>{to_html_text(tidy(c))}</{tag}>"
        parts = []
        for r_no, r in enumerate(built):
            tag = "th" if (has_head and r_no == 0) else "td"
            parts.append("<tr>" + "".join(cell_html(c, tag) for c in r) + "</tr>")
        if has_head:
            html = f"<table><thead>{parts[0]}</thead><tbody>{''.join(parts[1:])}</tbody></table>"
        else:
            html = f"<table><tbody>{''.join(parts)}</tbody></table>"
        plain = " ".join(" ".join(c for c in r if c) for r in built)
        blocks.append((i, j, html, plain))
        prev_end = i = j
    return blocks


GAP_MARK = "\x03"      # a wide gap inside a line of a form (the reader shows it as a run of spaces): "Dated      day of      19"


def _gapped(segs):
    text, last_end = "", None
    for k, (start, part) in enumerate(segs):
        if k:
            text += GAP_MARK * min(max((start - last_end) // 2, 2), 10)
        text += part
        last_end = start + len(part)
    return text


def layout_paragraphs(lines, pages=None, split_right=True, context=None):
    """Form and schedule text -> paragraph dicts with an alignment and an indent: [{"text", "marker", "level", "align"}]
    lines: [(indent, text, raw)], pages: the page of each line (the width of a page is worked out page by page)."""
    pages = pages or [0] * len(lines)
    by_page = defaultdict(list)
    ctx_lines, ctx_pages = context if context else (lines, pages)      # the width of a page is that of all its lines, also those that are a table
    for (ind, txt, raw), pg in zip(ctx_lines, ctx_pages):
        by_page[pg].append((ind, len(raw)))
    extent = {}
    for pg, items in by_page.items():
        longish = [(ind, ln) for ind, ln in items if ln >= 30] or items
        extent[pg] = (min(ind for ind, _ in longish), max(ind + ln for ind, ln in longish))
    out = []
    prev = None
    for (ind, txt, raw), pg in zip(lines, pages):
        left, right = extent[pg]
        right = max(right, ind + len(raw)) if len(raw) >= 30 else right
        width = max(right - left, 1)
        rel = ind - left
        end = ind + len(raw)
        gap = right - end
        mid = (ind + end) / 2.0
        centred = split_right and width >= 36 and rel >= 6 and len(raw) <= 0.72 * width and abs(mid - (left + right) / 2.0) <= 0.08 * width + 2
        at_right = split_right and width >= 36 and not centred and rel >= 0.45 * width and gap <= 3 and len(raw) < 0.5 * width
        align = "center" if centred else ("right" if at_right else None)
        level = 0
        if not align and rel >= 3 and width >= 36:
            level = min(6, max(1, int(round(rel / 5.0))))
        full = len(raw) >= 0.8 * width and width >= 50
        marker = MARKER.match(raw) is not None
        segs = segments(ind, raw)
        # a line of two runs with the second one against the right edge ("(Seal)            Registrar") is two paragraphs: the first at the left, the second at the right
        if split_right and len(segs) == 2 and not align and (segs[1][0] + len(segs[1][1])) >= right - 3 and segs[1][0] >= left + 0.5 * width and segs[1][0] - (segs[0][0] + len(segs[0][1])) >= 4:
            first = {"text": segs[0][1], "marker": None, "level": level, "align": None, "full": False}
            second = {"text": segs[1][1], "marker": None, "level": 0, "align": "right", "full": False}
            out.extend([first, second])
            prev = second
            continue
        text = _gapped(segs) if len(segs) >= 2 else txt.strip()
        mergeable = (prev is not None and prev["full"] and not align and not prev["align"] and not marker and abs(level - prev["level"]) <= 2
                     and not re.search(r"[:;]$", prev["text"]) and not DOTS.search(text[-6:]) and not text.isupper() and GAP_MARK not in text and GAP_MARK not in prev["text"])
        if mergeable:
            joiner = "" if re.search(r"[A-Za-z]-$", prev["text"]) and text[:1].islower() else " "
            prev["text"] = (prev["text"][:-1] if joiner == "" else prev["text"]) + joiner + text
            prev["full"] = full
            continue
        item = {"text": text, "marker": None, "level": level, "align": align, "full": full}
        out.append(item)
        prev = item
    return out
