"""The Act with its commentary, as Justice P. S. Narayana's book prints it (The Trade Unions Act, 1926, section by section):

    CHAPTER-I / Preliminary
    1. Short title, extent and commencement:- (the text of the section)
    SYNOPSIS (the list of the notes of the section, with their pages)
    1. Preamble :- (note 1) ... 2. Beneficial Statute :- (note 2) ...      each page ends with its footnotes (the cases) 1. K.P. Varghese vs. ...

The sections are found by their number, in the order of the Act, and by their title (the titles come from the Act's own text, read from the other PDF). The SYNOPSIS list of a section
gives the titles of its notes, so a note is found by its number (counting up from 1) and its title; the running head of a page and the SYNOPSIS list are left out (the tree is the
list); the footnotes of a page become the notes of the section or note that the page ends in. Nothing else is dropped: every other line of the pages is in a section, a note
or a footnote.
"""
import difflib
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import act_books as B  # noqa: E402
from act_parser_factories import tidy, to_html_text  # noqa: E402

NL = chr(10)
RUNNING_HEAD = re.compile(r"(?i)(trade unions act, 1926|\bsec\.?\s?\d|\bsyn\.?\s?\d|\(sec|\[sec)")
CHAPTER_LINE = re.compile(r"^\s*CHAPTER\s*[-–]?\s*([IVXLCDMlm1]{1,5})\b\s*(.*)$")
NUMBERED = re.compile(r"^\s*(?:\d{1,2}\s?\[|\[)?\s*(?P<num>[0-9lI|O]{1,3})\s*(?P<suf>-?\s?[A-Z](?![a-z]))?\s*[.,]\s*(?P<rest>\S.*)$")
FOOT_FIRST = re.compile(r"^\s*[1lI]\s*[.,]\s+\S")
WIDE_PAGE = re.compile(r"\s{3,}[0-9lIO]{1,3}\s*$")


def number_of(token):
    t = token.strip().replace("l", "1").replace("I", "1").replace("|", "1").replace("O", "0").replace("o", "0")
    return int(t) if t.isdigit() else None


def norm(text):
    return re.sub(r"[^a-z0-9]", "", text.lower().replace("l", "1").replace("i", "1").replace("0", "o"))


def similar(text, title):
    """How well the start of `text` is the title (0..1), letters and figures only (OCR mixes l, 1 and I)."""
    t = norm(title)
    a = norm(text)[:len(t) + 4]
    if not t or not a:
        return 0.0
    return difflib.SequenceMatcher(None, a, t).ratio()


def split_page(text):
    """-> (body lines [(indent, text)], footnotes [text]): the running head is dropped, the footnotes at the foot of the page are taken out."""
    lines = [l for l in text.split(NL) if l.strip()]
    if lines and len(lines[0].strip()) < 110 and RUNNING_HEAD.search(lines[0]):
        lines = lines[1:]
    idx = None
    half = len(lines) // 2
    for i in range(len(lines) - 1, half - 1, -1):
        l = lines[i]
        if FOOT_FIRST.match(l) and not WIDE_PAGE.search(l) and not re.match(r"^\s*[1lI]\s*[.,]\s+[A-Z][^:]{1,60}\s*[:;]\s*[-—–]", l):
            idx = i
            break
    body, notes = lines, []
    if idx is not None:
        body = lines[:idx]
        for l in lines[idx:]:
            m = re.match(r"^\s*([0-9lI]{1,2})\s*[.,]\s+(.*)$", l)
            if m and (not notes or number_of(m.group(1)) == len(notes) + 1):
                notes.append(m.group(2).strip())
            elif notes:
                notes[-1] += " " + l.strip()
            else:
                body.append(l)
    return [(len(l) - len(l.lstrip(" ")), l.strip()) for l in body], notes


def paragraph_html(lines):
    """[(indent relative to the margin of the page, text)] -> paragraphs: a line indented by three or more spaces starts one."""
    paras = []
    for rel, text in lines:
        if not paras or rel >= 3:
            paras.append(text)
        else:
            prev = paras[-1]
            paras[-1] = (prev[:-1] + text) if re.search(r"[a-z]-$", prev) and text[:1].islower() else prev + " " + text
    return "".join(f"<p>{to_html_text(tidy(t))}</p>" for t in paras if t.strip())


def build(texts, section_titles, first_page=1):
    """texts: page texts of the Act part of the book; section_titles: [(number label, title)] of the Act in order.
    -> (Section nodes with the notes as Sub Sections, counts)"""
    pages = [split_page(t) for t in texts]
    items = []
    for pno, (lines, _) in enumerate(pages):
        longish = sorted(ind for ind, t in lines if len(t) >= 30)
        base = longish[len(longish) // 5] if longish else 0
        items.extend((pno, ind - base, text) for ind, text in lines)

    def key_of(label):
        m = re.match(r"^(\d+)([A-Z]?)", label)
        return (int(m.group(1)), m.group(2)) if m else (0, "")

    wanted = [(key_of(lbl), lbl, ttl) for lbl, ttl in section_titles]
    header_sec = {}
    for pno, t in enumerate(texts):
        first = next((l for l in t.split(NL) if l.strip()), "")
        mh = re.search(r"(?i)" + chr(92) + "bsec" + chr(92) + ".?" + chr(92) + "s?(" + chr(92) + "d{1,2})", first) if len(first.strip()) < 110 else None
        if mh:
            header_sec[pno] = int(mh.group(1))
    seen_pages = set()
    sections, cur, note = [], None, None
    pending_chapter, expect_idx, mode = [], 0, "stat"
    synopsis = []
    last_target = {}
    counts = {"sections": 0, "notes": 0, "footnotes": sum(len(p[1]) for p in pages), "synopsis_lines": 0}

    for pno, rel, text in items:
        if pno not in seen_pages:
            seen_pages.add(pno)
            # the running head of the page names the section; a section whose heading line the scan lost starts with the first page that names it
            hs = header_sec.get(pno)
            if hs is not None and expect_idx < len(wanted) and wanted[expect_idx][0][0] == hs and not wanted[expect_idx][0][1] and cur is not None and key_of(cur["number"])[0] < hs:
                key, lbl, ttl = wanted[expect_idx]
                expect_idx += 1
                cur = {"number": lbl, "title": ttl, "stat": [], "notes": [], "chapter": pending_chapter, "amend": [], "heading_lost": True}
                pending_chapter = []
                sections.append(cur)
                note, mode, synopsis = None, "stat", []
                counts["sections"] += 1
        mc = CHAPTER_LINE.match(text)
        if mc and len(text) < 90:
            roman = mc.group(1).upper().replace("L", "I").replace("M", "II").replace("1", "I")
            pending_chapter = [("CHAPTER-" + roman + (" " + mc.group(2).strip() if mc.group(2).strip() else "")).strip()]
            mode = "chapter"
            continue
        if mode == "chapter":
            nm = NUMBERED.match(text)
            if len(text) < 80 and not (nm and number_of(nm.group("num"))):
                pending_chapter.append(text)
                continue
            mode = "stat"
        nm = NUMBERED.match(text)
        # the next section: its number and its title
        if nm and expect_idx < len(wanted):
            num = number_of(nm.group("num"))
            suf = re.sub(r"[^A-Z]", "", nm.group("suf") or "")
            rest = nm.group("rest")
            hit = None
            for k in range(expect_idx, min(expect_idx + 3, len(wanted))):
                key, lbl, ttl = wanted[k]
                if num == key[0] and (not suf or suf == key[1]) and similar(rest, ttl) >= 0.62 and (key[1] == suf):
                    hit = k
                    break
            if hit is not None:
                key, lbl, ttl = wanted[hit]
                expect_idx = hit + 1
                m2 = re.match(r"^(.{0,%d}?)\s*[:;]?\s*[-—–.]{1,3}\s*(.*)$" % (len(ttl) + 25), rest)
                title_text, after = (m2.group(1), m2.group(2)) if m2 and m2.group(1) else (rest[:len(ttl)], rest[len(ttl):].lstrip(" :;-—–."))
                cur = {"number": lbl, "title": re.sub(r"\s+", " ", title_text).strip(" .:-—") or ttl, "stat": [(0, after)] if after.strip() else [], "notes": [], "chapter": pending_chapter, "amend": []}
                pending_chapter = []
                sections.append(cur)
                note, mode, synopsis = None, "stat", []
                last_target[pno] = cur
                counts["sections"] += 1
                continue
        if cur is None:
            continue
        if re.fullmatch(r"\s*SYNOPSIS\s*", text):
            mode, synopsis = "synopsis", []
            continue
        if mode == "synopsis":
            # entries 1, 2, 3 ... with their pages; the first note is the line numbered 1 again (or the line that carries the title and then text)
            if nm and number_of(nm.group("num")) == 1 and synopsis:
                mode = "notes"
            elif nm or WIDE_PAGE.search(text) or len(text) < 60:
                if nm and number_of(nm.group("num")):
                    synopsis.append(re.sub(r"\s{2,}[0-9lIO]{1,3}\s*$", "", nm.group("rest")).strip())
                counts["synopsis_lines"] += 1
                continue
            else:
                mode = "notes"
        # a note: the number after the last one and the title the synopsis gives it
        if nm and cur is not None:
            last = cur["notes"][-1]["n"] if cur["notes"] else 0
            n = number_of(nm.group("num"))
            if n is not None and n in (last + 1, last + 2) and not nm.group("suf"):
                rest = nm.group("rest")
                title_syn = synopsis[n - 1] if 0 < n <= len(synopsis) else None
                strict = re.match(r"^(?P<t>[A-Z][^:;]{1,110}?)\s*[:;]\s*[-—–.]{1,3}\s*(?P<r>.*)$", rest)
                ok = (title_syn and similar(rest, title_syn) >= 0.6) or (not title_syn and strict)
                if ok:
                    t_text = title_syn
                    after = ""
                    if strict:
                        t_text = t_text or strict.group("t")
                        after = strict.group("r")
                    else:
                        after = rest[len(title_syn):].lstrip(" :;-—–.") if title_syn else rest
                    note = {"n": n, "title": re.sub(r"\s+", " ", t_text or rest[:60]).strip(" .:-—"), "lines": [(0, after)] if after.strip() else [], "amend": []}
                    cur["notes"].append(note)
                    mode = "notes"
                    last_target[pno] = note
                    counts["notes"] += 1
                    continue
        target = note if (mode == "notes" and note is not None) else cur
        (target["lines"] if target is note else target["stat"]).append((rel, text))
        last_target[pno] = target

    carry = None
    for pno in range(len(pages)):
        target = last_target.get(pno, carry)
        if target is not None:
            carry = target
            for n, text in enumerate(pages[pno][1], 1):
                target["amend"].append({"reference": str(n), "description": (f"(page {first_page + pno}) {text}")[:4000]})
        # a page without any text of the Act has its footnotes in the node before it (carry)

    nodes = []
    for s in sections:
        head = "".join(B.heading_html(c) for c in s["chapter"])
        subs = [B.node("Sub Section", str(n["n"]), n["title"], paragraph_html(n["lines"]), n["amend"]) for n in s["notes"]]
        nodes.append(B.node("Section", s["number"], s["title"], head + paragraph_html(s["stat"]), s["amend"], subs))
    return nodes, counts
