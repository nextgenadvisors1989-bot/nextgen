"""Helpers for the books of the client's library: a printed book that carries many instruments (a commentary on the Trade Unions Act with the Central and State Trade Union
Regulations, the CPCB's Pollution Control Law Series, ...) is read into one Act of the Act builder whose chapters are the instruments in the order of the book, each chapter with
the sections, the rules and the forms of the instrument (scripts/build-act-books.py has the books).

What the builder takes (src: scripts/act_parser_generic.py):  Chapter -> Section -> Sub Section, and Schedule; a Section sits under a Chapter or a Schedule.
So an instrument of the book is a Chapter; its own chapters become a bold heading at the head of their first section; its schedules, forms and annexures become sections of it.
"""
import html as html_lib
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import act_parser_generic as P  # noqa: E402
from act_parser_factories import tidy, to_html_text  # noqa: E402

NL = chr(10)
BODY_LIMIT = 600_000          # the Act builder takes at most 900 KB for one text; a longer one is cut into parts at a page break


def esc(text):
    return html_lib.escape(text, quote=False)


def node(kind, number, title, body_html=None, amendments=None, children=None, status="active"):
    title = re.sub(r"\s+", " ", title or "").strip()
    if len(title) < 2:
        title = (title + " -")[:3] if title else "Untitled"
    return {"kind": kind, "number": (number or None) and str(number)[:40], "title": title[:500], "status": status, "body_html": body_html or None,
            "amendments": amendments or [], "children": children or []}


def heading_html(text, align="center"):
    return f'<p data-align="{align}"><strong>{esc(text)}</strong></p>'


def plain_of(html_text):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html_text or "")).strip()


# ───────────────────────── page texts -> lines ─────────────────────────

def lines_of(texts, keep_notes=True):
    """(lines [(indent, text, raw)], pages [page index of each line], dropped [text]) with the running headers, page numbers and the Gazette's registration lines taken out."""
    pages, dropped = P.prepare(texts)
    lines, where = [], []
    for pno, page in enumerate(pages):
        for ind, txt, raw in page:
            lines.append((ind, txt, raw))
            where.append(pno)
    return lines, where, dropped


def layout_html(texts, split_right=True, flow=True):
    """Form-like text (lists, notifications, indexes): every line keeps its line, its indent and its centring; a table is a table. -> (html, plain text)."""
    lines, where, _ = lines_of(texts)
    if not lines:
        return "", ""
    units = P.to_units(lines, where, layout=True, split_right=split_right)
    body = "".join(P.unit_html(u) for u in units)
    return body, " ".join(u["text"] for u in units)


def chunks_by_pages(texts, builder, limit=BODY_LIMIT):
    """[(first page index, last page index, html)] - the pages are taken in turn until the text of one part would be longer than the limit."""
    out, start = [], 0
    while start < len(texts):
        end = start + 1
        body, _ = builder(texts[start:end])
        while end < len(texts):
            more, _ = builder(texts[start:end + 1])
            if len(more) > limit:
                break
            body, end = more, end + 1
        out.append((start, end - 1, body))
        start = end
    return out


# ───────────────────────── an instrument with sections -> a chapter ─────────────────────────

def split_big(n, limit=120_000):
    """A section whose text is very long (a schedule of standards of a hundred pages) keeps its first part as its text and carries the rest as sub sections 'continued (2)', ... cut between two paragraphs or tables."""
    body = n.get("body_html") or ""
    if len(body) <= limit or n["kind"] == "Sub Section":
        return n
    pieces = re.split(r"(?<=</p>)|(?<=</table>)", body)
    parts, cur = [], ""
    for piece in pieces:
        if cur and len(cur) + len(piece) > limit:
            parts.append(cur)
            cur = ""
        cur += piece
    if cur:
        parts.append(cur)
    n["body_html"] = parts[0]
    extra = [node("Sub Section", f"({k})", f"{n['title'][:80]} - continued ({k})", p) for k, p in enumerate(parts[1:], 2)]
    n["children"] = (n.get("children") or []) + extra
    return n


def flatten(result, number_prefix=""):
    """The nodes of parse_document -> the sections of one chapter of the book (the instrument's own chapters become headings, its schedules and forms become sections)."""
    out = []
    for n in result["nodes"]:
        kind = n["kind"]
        if kind == "Chapter":
            is_preamble = n["title"] == "Preamble"
            label = " ".join(x for x in [(n.get("number") or "").upper() if not is_preamble else "", n["title"].upper() if not is_preamble else ""] if x)
            head = heading_html(label) if label else ""
            body = (n.get("body_html") or "")
            if n.get("children"):
                first = n["children"][0]
                first["body_html"] = head + body + (first.get("body_html") or "")
                first["amendments"] = (n.get("amendments") or []) + (first.get("amendments") or [])
                out.extend(n["children"])
            elif body or head:
                out.append(node("Section", None if is_preamble else n.get("number"), "Preamble and notification" if is_preamble else n["title"], head + body, n.get("amendments")))
        elif kind == "Schedule":
            out.append(node("Section", n.get("number"), n["title"] if n["title"] != n.get("number") else n["title"], n.get("body_html"), n.get("amendments"), n.get("children")))
        else:
            out.append(n)
    return [split_big(n) for n in out]


def act_chapter(texts, number, title, unit_name="Section", meta=None, side_titles=None):
    """Reads the pages of one instrument and returns (chapter node, qa)."""
    m = dict(meta or {})
    m.update({"unit_name": unit_name})
    res = P.parse_document(texts, m, [], side_titles=side_titles)
    sections = flatten(res)
    qa = res["qa"]
    return node("Chapter", number, title, None, None, sections), qa, res


def text_chapter(texts, number, title, split=False):
    """An instrument without sections (a notification, a scheme, a list): its text as the body of the chapter, cut at the page breaks when it is long;
    split=True first cuts it at every notification (a heading line NOTIFICATION / ORDER with the title above it)."""
    parts = notification_parts(texts) if split else None
    children = []
    if parts and len(parts) >= 2:
        for k, (first_page, last_page, head, body_texts) in enumerate(parts, 1):
            children.extend(_pages_to_sections(body_texts, f"{k}", head, first_page))
        return node("Chapter", number, title, None, None, children)
    children = _pages_to_sections(texts, None, "Text", 0)
    if len(children) == 1:
        c = children[0]
        return node("Chapter", number, title, c["body_html"], None, [])
    return node("Chapter", number, title, None, None, children)


def _pages_to_sections(texts, number, title, first_page):
    chunks = chunks_by_pages(texts, lambda part: layout_html(part))
    out = []
    for k, (a, b, body) in enumerate(chunks, 1):
        label = title if len(chunks) == 1 else f"{title} (part {k} of {len(chunks)})"
        out.append(node("Section", number if len(chunks) == 1 else (f"{number}.{k}" if number else str(k)), label, body))
    return out


NOTIFY = re.compile(r"^(?:NOTIFICATIONS?|ORDER|ORDERS|OFFICE MEMORANDUM|RESOLUTION|CIRCULAR|GAZETTE NOTIFICATION)$")


def notification_parts(texts):
    """[(page index, last page index, heading, [page texts])]: the pages cut at the heading line NOTIFICATION of each notification (the Ministry and the title printed above it
    belong to it). Nothing is dropped: the text before the first notification goes with the first one."""
    marks = []   # (page index, line index)
    page_lines = [t.split(NL) for t in texts]
    for pi, ls in enumerate(page_lines):
        for li, line in enumerate(ls):
            if NOTIFY.match(line.strip()):
                marks.append((pi, li))
    if len(marks) < 2:
        return None
    starts = []
    for pi, li in marks:
        ls = page_lines[pi]
        j = li
        # the lines above: the Ministry, the department, then the title of the notification, as long as they are capitals or in brackets and not too many
        while j > 0 and li - j < 7 and ls[j - 1].strip() and (ls[j - 1].strip().isupper() or ls[j - 1].strip().startswith("(")):
            j -= 1
        starts.append((pi, j))
    parts = []
    for k, (pi, li) in enumerate(starts):
        nxt = starts[k + 1] if k + 1 < len(starts) else (len(texts), 0)
        chunk = []
        for p in range(pi, min(nxt[0] + (1 if nxt[1] else 0), len(texts))):
            ls = page_lines[p]
            a = li if p == pi else 0
            b = nxt[1] if p == nxt[0] else len(ls)
            chunk.append(NL.join(ls[a:b]))
        if k == 0 and (pi, li) > (0, 0):
            head_text = NL.join(NL.join(page_lines[p]) for p in range(0, pi)) + (NL if pi else "") + NL.join(page_lines[pi][:li])
            chunk[0] = head_text + NL + chunk[0]
        title = notification_title(chunk[0])
        parts.append((pi, min(nxt[0], len(texts) - 1), title, chunk))
    return parts


def notification_title(first_page_text):
    lines = [l.strip() for l in first_page_text.split(NL) if l.strip()]
    ups = []
    for l in lines[:10]:
        if NOTIFY.match(l) or re.match(r"^(MINISTRY|GOVERNMENT|CENTRAL POLLUTION|DEPARTMENT|\()", l, re.I):
            continue
        if l.isupper():
            ups.append(l)
        elif ups:
            break
    date = next((re.search(r"(?:New Delhi|Delhi|dated)[^0-9]{0,12}([0-9]{1,2}(?:st|nd|rd|th)?\s+\w+,?\s+\d{4})", l) for l in lines[:14] if re.search(r"New Delhi|dated", l)), None)
    so = re.search(r"\b((?:S\.O\.|G\.S\.R\.|S\.R\.O\.)\s*\d+\s*\(?[A-Z]?\)?)", " ".join(lines[:16]))
    head = " ".join(ups)[:200] or "Notification"
    extra = ", ".join(x for x in [so.group(1) if so else "", date.group(1) if date and date.group(1) else ""] if x)
    return (head + (f" ({extra})" if extra else ""))[:300]
