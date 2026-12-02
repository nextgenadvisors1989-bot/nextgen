"""Reads an Act, Rules, Regulations, Code or Notification (page texts from scripts/act_pages.py) into the JSON the Act builder imports (scripts/import-act.py):

    Chapter -> Section (a section, a rule or a regulation) -> Sub Section, and Schedule (a schedule, a form, an annexure, an appendix), each with its text as HTML and
    its amendment notes.

How the structure is found (no list of headings is needed, only the numbers run in order):
  * every line that looks like a heading ("12. Fixing of wages.-", "5A. ...", "Rule 7 ...") is a candidate; the chain of candidates 1, 2, 3 ... (2A after 2, a gap of one or
    two for a repealed number) that has the best total score is the list of sections. A numbered line inside a schedule or the contents (which has its own 1, 2, 3) cannot
    join the chain because the numbers must keep rising and a heading with its title and dash ("1. Short title.-") scores more than a bare number;
  * a line "CHAPTER IV" (or PART) with its title under it opens a chapter; the text above the first section (the long title, the preamble, the notification words) is the
    text of the first chapter (or of a "Preamble" when the document has no chapters); the contents ("Arrangement of Sections") is not repeated, the tree is it;
  * a page ends with its footnotes ("1. Subs. by Act 94 of 1976, s. 2 ..."): they become the amendment notes of the section that carries the mark (1[ ... ] or 3***),
    renumbered 1, 2, 3 inside the section; a note without a mark in the text goes to the section the page started in, so no note is lost;
  * a section that starts with (1) and goes on with (2) ... is split into sub sections; clauses stay in the text, indented;
  * after the last section, a line "THE FIRST SCHEDULE", "FORM 3", "ANNEXURE II", "APPENDIX A" starts a Schedule (forms inside the Rules, between two rules, stay in the
    text of the rule); a block of lines with columns becomes a table.
Nothing is thrown away silently: the lines taken out (running headers, page numbers, the Gazette's registration lines) are listed in the JSON ("qa"), and every word of the
pages is looked for in the result ("coverage").
"""
import collections
import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import act_layout  # noqa: E402
import act_tables  # noqa: E402
from act_parser_factories import ROMAN, clause_level, sub_split, tidy, to_html_text  # noqa: E402

NL = "\n"
MARK = re.compile(r"(?<![\w.,)(\-–/%])(\d{1,2})(?=\s?\[|\*\*\*)")
FOOT_WORDS = (r"(?:Ins\b|Subs\b|Omitted|Added|Rep\b|Repealed|Substituted|Inserted|Amended|Re-?numbered|Re-?lettered|Words|Figures|Letters|Brackets|Clause|Sub-clause|"
              r"Sub-section|Sub-rule|Proviso|Explanation|Paragraph|Item|Entry|Vide\b|Came\b|Now\b|Original|As published|Published|Ibid|The words|The figures|The expression|"
              r"For the|Cl\.|S\.O\.|G\.S\.R\.|Notified|Deleted|Inserted)")
FOOT_START = re.compile(rf"^\s{{0,8}}\*?\s?(1|\*)\s{{0,3}}[.)]?\s*{FOOT_WORDS}")
FOOT_LINE = re.compile(rf"^\s{{0,8}}\d{{1,3}}\s{{0,3}}[.)]?\s*{FOOT_WORDS}")
TOC_LINE = re.compile(r"(?:\.{3,}|…{2,}|(?:\s\.){3,})\s*\d*\s*$|\s\d{1,3}\s*$")
CHAPTER = re.compile(r"^(?:\x01\d+\x02\[?\s*|\[\s*)?(?P<kind>CHAPTER|Chapter|PART|Part)\s*[-–]?\s*(?P<num>[IVXLC]+(?:\s?[-–]?\s?[A-Z](?![A-Za-z]))?|\d{1,2}[A-Z]?|[A-Z])\b\.?\s*(?:[-–—:.]\s*)?(?P<rest>.*)$")
SCHEDULE = re.compile(r"^(?:\x01\d+\x02\[?\s*|\[\s*)?(?:THE\s+)?(?:(?:FIRST|SECOND|THIRD|FOURTH|FIFTH|SIXTH|SEVENTH|EIGHTH|NINTH|TENTH|ELEVENTH|TWELFTH|THIRTEENTH|FOURTEENTH|FIFTEENTH)\s+)?"
                      r"(?P<word>SCHEDULE|SCHEDULES|ANNEXURE|ANNEXURES|ANNEX|APPENDIX|APPENDICES|FORM|FORMS|PERFORMA)\b(?P<rest>.*)$")
SCHEDULE_LEAD = re.compile(r"^(?:\[\s*)?(?:THE\s+)?(?:(?:FIRST|SECOND|THIRD|FOURTH|FIFTH|SIXTH|SEVENTH|EIGHTH|NINTH|TENTH|ELEVENTH|TWELFTH|THIRTEENTH)\s+)?(?P<word>SCHEDULE|ANNEXURE|APPENDIX)\s*[-–—]?\s*(?:No\.?\s*)?(?P<id>[IVXLC]{1,6}|\d{1,2}[A-Z]?)(?![A-Za-z])(?:\s*[-–—:.]\s*|\s+)(?:\(.{0,60}\)\s*)?(?-i:[A-Z]).{0,110}$", re.I)
SCHEDULE_SHORT = re.compile(r"^(?:\[\s*)?(?:the\s+)?(?:(?:first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth)\s+)?(?P<word>schedule|schedules|annexure|annex|appendix|form|forms|performa)\s*[-–—:.]?\s*(?:no\.?\s*)?(?:[IVXLCivxlc]{1,6}|\d{1,2}[A-Za-z]?|[A-Za-z]|['’][A-Za-z0-9]{1,3}['’]|[A-Z]{1,3}-?\d{0,2})?\s*(?:\[?\(.{0,60}\)\]?)?\s*(?:[-–—]\s*[A-Z][A-Za-z ,&'’/()-]{2,50})?$", re.I)
PARA_START = re.compile(r"^\s*(?:\x01\d+\x02\[\s*)*(?:\(([0-9]{1,3}[A-Z]{0,2}|[a-zA-Z]{1,4})\)\]?(?:\s|$)|(Provided|Explanation|Illustration|Note)\b)")
BOILERPLATE = [
    re.compile(r"^\s*x*GID[HE]x*\s*$"), re.compile(r"^\s*CG-?\s?DL-?[A-Za-z0-9x-]*\d{6,}"), re.compile(r"REGD\. ?No\. ?D\. ?L\.?-?\s?33004/99", re.I),
    re.compile(r"^\s*REGISTERED NO\.? ?DL", re.I), re.compile(r"^\s*[_\-=~\s]{5,}$"), re.compile(r"^\s*[-–—]{3}\s*$"),
    # the cover of a Gazette of India: the legacy-font Hindi (which comes out as Latin letters), then the standing English lines
    re.compile(r"[ñªµ¼½¿ŒœÚÛ]"), re.compile(r"(?:jftLV|Hkkx|vlk/kkj|izkf/kdkj|ubZ fnYyh|bl Hkkx|ladyu)", re.I), re.compile(r"^\s*CG-?D[A-Za-z0-9x-]*\d{6}\s*$"),
    re.compile(r"[ऀ-ॿ]{2}"),
    re.compile(r"^\s*(?:EXTRAORDINARY|PUBLISHED BY AUTHORITY)\s*$"), re.compile(r"^\s*PART\s+I{1,3}\s*[—–-]+\s*Section\s+\d", re.I),
    re.compile(r"^\s*(?:No\.\s*\d+\]\s*)?NEW DELHI,\s+[A-Z]+DAY,.*\d{4}", re.I), re.compile(r"Separate paging is given to this Part", re.I),
]

ROMAN_VALUES = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}


def roman_value(s):
    s = re.sub(r"[A-Z]$", "", s) if not re.fullmatch(r"[IVXLC]+", s) else s
    total, prev = 0, 0
    for ch in reversed(s):
        v = ROMAN_VALUES.get(ch, 0)
        total += -v if v < prev else v
        prev = max(prev, v)
    return total


class Line:
    __slots__ = ("page", "indent", "text", "raw", "margin")

    def __init__(self, page, indent, text, raw, margin=0):
        self.page, self.indent, self.text, self.raw, self.margin = page, indent, text, raw, margin


# ───────────────────────── pages -> lines ─────────────────────────

def norm_key(text):
    return re.sub(r"\d+", "#", re.sub(r"\s+", " ", text.lower())).strip()


def raw_lines(text):
    out = []
    for raw in text.split(NL):
        s = raw.rstrip()
        if s.strip():
            indent = len(s) - len(s.lstrip(" "))
            out.append((indent, re.sub(r"\s{2,}", " ", s.strip()), s.strip()))
    return out


def merge_detached_numbers(lines):
    """OCR puts the footnote number on a row of its own, above or beside its text: '1' then 'Subs. by ...'."""
    out, i = [], 0
    while i < len(lines):
        ind, txt, raw = lines[i]
        if re.fullmatch(r"\d{1,2}", txt) and i + 1 < len(lines) and re.match(rf"^{FOOT_WORDS}", lines[i + 1][1]):
            out.append((ind, f"{txt} {lines[i + 1][1]}", f"{txt} {lines[i + 1][2]}"))
            i += 2
            continue
        out.append(lines[i])
        i += 1
    return out


def prepare(texts):
    """-> (pages: list of list of (indent, text, raw), dropped: list of str)"""
    pages = [merge_detached_numbers(raw_lines(t)) for t in texts]
    live = [i for i, p in enumerate(pages) if p]
    counts = collections.Counter()
    for i in live:
        p = pages[i]
        seen = set()
        for pos in list(range(min(3, len(p)))) + list(range(max(0, len(p) - 3), len(p))):
            seen.add(norm_key(p[pos][1]))
        counts.update(seen)
    threshold = max(3, int(0.3 * len(live))) if len(live) >= 10 else max(3, int(0.6 * len(live)))
    repeated = {k for k, c in counts.items() if c >= threshold and len(k) > 3 and not re.fullmatch(r"[#\W_]*", k) or k in ("#",)}
    dropped, out = [], []
    for i, p in enumerate(pages):
        kept = []
        for pos, (ind, txt, raw) in enumerate(p):
            edge = pos < 3 or pos >= len(p) - 3
            devan = sum(1 for ch in txt if "ऀ" <= ch <= "ॿ")
            if (edge and (norm_key(txt) in repeated)) or (edge and re.fullmatch(r"(?:-\s*)?(?:Page\s+)?\d{1,4}(?:\s*of\s*\d+)?(?:\s*-)?", txt, flags=re.I)) \
                    or any(b.search(txt) for b in BOILERPLATE) or (devan and devan / max(len(txt), 1) > 0.3):
                dropped.append(f"p{i + 1}: {txt}")
                continue
            kept.append((ind, txt, raw))
        out.append(kept)
    return out, dropped


def split_notes(lines):
    """Footnotes at the foot of a page -> (body lines, {number or '*': text})."""
    idx = None
    half = len(lines) // 3
    for i in range(len(lines) - 1, half - 1, -1):
        if FOOT_START.match(lines[i][1]):
            idx = i
            break
    if idx is None:
        return lines, {}
    notes, cur, expect = {}, None, 1
    for ind, txt, raw in lines[idx:]:
        star = re.match(r"^\*\.?\s+(.*)$", txt)
        m = re.match(r"^(\d{1,3})\s{0,3}[.)]?(?:\s+|(?=[A-Za-z]))(.*)$", txt)
        if star:
            notes["*"] = star.group(1)
            cur = "*"
        elif m and int(m.group(1)) == expect:
            notes[expect] = m.group(2)
            cur = expect
            expect += 1
        elif cur is not None:
            notes[cur] += " " + txt
    return lines[:idx], notes


NUM_ROW = re.compile(r"^\[?\s*\d{1,3}[A-Z]{0,2}\s?\.\s")


def segments(raw, indent):
    """Runs of text on a line, a run ends where three or more spaces follow: [(column, text)]."""
    return [(indent + m.start(), m.group(0)) for m in re.finditer(r"\S+(?: {1,2}\S+)*", raw)]


def has_margin_headings(pages):
    """A Parliament Act prints each section heading in the left margin, beside the first line of the section: 'Short title.     1. (1) This Act ...'."""
    hits = 0
    for lines in pages:
        for ind, txt, raw in lines:
            if ind < 6 and re.match(r"^\S.{0,26}?\S {3,}\d{1,3}\. ", raw) and not re.match(r"^\d", raw):
                hits += 1
    return hits >= 5


def split_margin(lines, fragments):
    """The left margin of the page (the section headings) is taken out of the lines; the headings go to `fragments`: their place is read from the PDF itself (scripts/act_margin.py)."""
    body_ind = [ind for ind, txt, raw in lines if ind >= 8 and len(txt) >= 25]
    if len(body_ind) < 5:
        return lines
    counts = collections.Counter(body_ind)
    frequent = [c for c, n in counts.items() if n >= max(3, 0.15 * len(body_ind))]
    if not frequent:
        return lines
    m = min(frequent)
    out = []
    for ind, txt, raw in lines:
        full = " " * ind + raw
        crosses = len(full) > m and full[m - 1:m] != " " and full[m:m + 1] != " "
        if ind < m - 1 and not crosses:
            frag = full[:m].strip()
            if frag and len(frag) <= 32 and ";" not in frag and len(frag.split()) <= 6 and frag[:1].isalpha() and not re.match(r"^\(?[a-z0-9]{1,4}\)", frag):
                fragments.append(frag)
                body_full = full[m:]
                if body_full.strip():
                    body_raw = body_full.strip()
                    out.append((m + (len(body_full) - len(body_full.lstrip())), re.sub(r"\s{2,}", " ", body_raw), body_raw))
                continue
        out.append((ind, txt, raw))
    return out


class Stream(list):
    margin_fragments = ()


def build_stream(texts):
    pages, dropped = prepare(texts)
    margin_docs = has_margin_headings(pages)
    stream, notes_by_page, fragments = Stream(), {}, []
    for pno, lines in enumerate(pages, 1):
        body, notes = split_notes(lines)
        if margin_docs:
            body = split_margin(body, fragments)
        notes_by_page[pno] = notes
        indents = sorted(ind for ind, txt, _ in body if len(txt) > 15)
        margin = indents[len(indents) // 5] if indents else 0
        for ind, txt, raw in body:
            stream.append(Line(pno, ind, txt, raw, margin))
    stream.margin_fragments = tuple(fragments) if margin_docs else None
    return stream, notes_by_page, dropped


# ───────────────────────── headings ─────────────────────────

LEAD = r"(?:\x01\d+\x02\[?\s*|\d{1,2}\s?\[\s*|\[\s*|\*\s*)*"
PREFIX = r"(?:(?:Rule|Regulation|Section|Article)\s+)?"
HEADING_FORMS = [
    # 12A. / 12-A. / 12 A. / 7- AA.
    re.compile(rf"^(?P<lead>{LEAD}){PREFIX}(?P<num>\d{{1,3}})(?:\s?[-–]\s?|\s?)(?P<suf>[A-Z]{{1,3}})(?![A-Za-z0-9])(?P<dot>\s*\.)?\s*(?P<rest>.*)$"),
    # 25.A- / 25.D / 25.FF.
    re.compile(rf"^(?P<lead>{LEAD})(?P<num>\d{{1,3}})\.(?P<suf>[A-Z]{{1,3}})(?![A-Za-z0-9])(?P<dot>\.)?\s*(?P<rest>.*)$"),
    # 25. FFF.
    re.compile(rf"^(?P<lead>{LEAD})(?P<num>\d{{1,3}})\.\s(?P<suf>[A-Z]{{2,3}})(?=\.)(?P<dot>\.)\s*(?P<rest>.*)$"),
    # 12.  or  12 (a dot is not always printed)
    re.compile(rf"^(?P<lead>{LEAD}){PREFIX}(?P<num>\d{{1,3}})(?P<dot>\s*\.)?\s*(?P<rest>.*)$"),
]


class HM:
    """What a heading line says: the marks before it, the number, the letter that follows it (2A), whether a full stop followed the number, and the rest of the line."""
    __slots__ = ("lead", "num", "suf", "dot", "rest")

    def __init__(self, g):
        self.lead, self.num, self.suf, self.dot, self.rest = g.get("lead") or "", g["num"], (g.get("suf") or ""), bool(g.get("dot")), (g.get("rest") or "")

    def group(self, name):
        return {"lead": self.lead, "num": self.num, "suf": self.suf, "rest": self.rest}[name]


def parse_heading(text):
    for rx in HEADING_FORMS:
        m = rx.match(text)
        if m:
            h = HM(m.groupdict())
            h.rest = re.sub(r"^[-–]\s*", "", h.rest) if h.suf else h.rest
            if not h.suf and re.match(r"^[-–]\s+(?=[A-Z][a-z])", h.rest):       # "1- Short title ..." (a hyphen in place of the full stop)
                h.rest, h.dot = re.sub(r"^[-–]\s+", "", h.rest), True
            return h
    return None


def split_dash(text):
    """('Short title', '(1) This Act ...') for 'Short title.-(1) This Act ...'; None when the text has no heading dash. A hyphen ends the heading after a full stop, a
    bracket, a colon, a space, or when a capital or a bracket follows it ('lockouts- No workman'), so 'sub-committees' stays whole; an en or em dash ends it after a stop, or when
    the words before it have no comma and are short ('Power to make rules—(1)'), so 'In this Code, unless the context otherwise requires,—' is not a title."""
    for m in re.finditer(r"[—–]{1,2}|-+", text):
        i = m.start()
        if i < 2 or i > 260:
            continue
        before = text[:i].rstrip()
        after = text[m.end():]
        if text[i] == "-":
            ok = before[-1:] in (".", "]", ":", ")") or text[i - 1].isspace() or (after[:1] == " " and re.match(r"\s*[A-Z(]", after) is not None)
        else:
            ok = before[-1:] in (".", "]", ":", ")") or ("," not in before and len(before) <= 100 and not before.startswith("(") and len(before.split()) <= 14)
        if not ok:
            continue
        title = before.rstrip(" .")
        if len(title) < 2:
            continue
        return title, after.strip()
    return None


def key_of(num, suf):
    return (int(num), (suf or "").replace("-", "").replace("–", "").replace(" ", "").upper())


def heading_title(stream, i, m):
    """-> (title, first body text, lines used, dash found) of the heading that starts at stream[i]."""
    rest = m.rest.strip()
    joined, used = rest, 1
    for _ in range(3):
        d = split_dash(joined)
        if d and not re.search(r"\b(?:[Ss]ec|[Ss]ub|[Nn]o|[Cc]l)$", d[0]):
            return d[0], d[1], used, True
        if i + used >= len(stream):
            break
        nxt = stream[i + used].text
        if parse_heading(nxt) or PARA_START.match(nxt) or CHAPTER.match(nxt):
            break
        joined += " " + nxt
        used += 1
    if len(rest) > 110 or rest.startswith("(") or rest.endswith((",", ";", ":", "—")) or len(rest.split()) > 18:
        return "", rest, 1, False
    return rest.strip(" .:"), "", 1, False


def side_title(stream, i):
    """A heading printed in the margin of a Parliament Act comes out as a line of its own just above the section number: 'Short title, extent and commencement.' then '1. (1) ...'."""
    if i == 0:
        return None
    t = stream[i - 1].text.strip()
    if not (3 <= len(t) <= 170) or not (t[0].isupper() or t[0] in "“\"(["):
        return None
    if not t.endswith(".") or t.isupper() or ";" in t or len(t.split()) > 26 or t.count(". ") > 1:
        return None
    if PARA_START.match(t) or parse_heading(t) or CHAPTER.match(t) or SCHEDULE.match(t):
        return None
    if i >= 2:
        before = stream[i - 2].text.strip()
        if not (before.endswith((".", ";", ":", "—", "–", ",", "-", "]", ")")) or before.isupper() or len(before) < 60 or CHAPTER.match(before)):
            return None
    return t


def candidates(stream):
    out = []
    for i, l in enumerate(stream):
        if l.indent > l.margin + 16 or len(l.text) > 420:
            continue
        m = parse_heading(l.text)
        if not m:
            continue
        rest = m.rest.strip()
        if rest and not (rest[0].isupper() or rest[0] in "[(*\x01“\"‘'" or rest[0].isdigit()):
            continue
        title, body, used, dash = heading_title(stream, i, m)
        toc = bool(TOC_LINE.search(l.text)) and bool(re.search(r"\.{3,}", l.text) or (re.search(r"\s\d{1,3}\s*$", l.text) and len(rest) < 90))
        if not m.dot and not dash:
            continue
        pre = side_title(stream, i) if not dash and rest else None
        out.append({"i": i, "start": i - 1 if pre else i, "key": key_of(m.num, m.suf), "m": m, "dash": dash, "pre": pre, "toc": toc, "title": title, "used": used, "body": body, "rest": rest})
    for k, c in enumerate(out):
        nxt = out[k + 1]["i"] if k + 1 < len(out) else c["i"] + 10
        c["gap"] = nxt - c["i"]
        if c["toc"]:
            c["score"] = 0.05
        elif c["dash"] and c["title"] and len(c["title"]) < 200:
            c["score"] = 1.0
        elif c["pre"]:
            c["score"] = 0.95
        else:
            base = 0.4 if not c["rest"] else (0.5 if c["rest"][0] in "([" or (c["rest"][0].isupper() and len(c["rest"]) <= 90) else 0.3)
            c["score"] = base * min(1.0, c["gap"] / 4)
    return out


def find_chain(cands, any_start=False):
    """The chain of headings 1, 2, 2A, 3 ... with the best total score (a gap of up to five numbers is allowed at a cost: a repealed section may leave no heading)."""
    by_num = collections.defaultdict(list)
    best = []
    for j, c in enumerate(cands):
        key = c["key"]
        top = None
        if key == (1, ""):
            top = (c["score"], -1)
        elif key[0] <= 3 and key[1] == "":
            top = (c["score"] - 1.0, -1)
        elif any_start and key[1] == "":
            top = (c["score"] - 1.5, -1)   # rules inserted into other Rules start at their own number (25, 26 ...)
        for num in range(key[0], max(-1, key[0] - 7), -1):
            for p in by_num.get(num, ()):
                pk = cands[p]["key"]
                if cands[p]["i"] >= c["i"] or best[p][0] is None:
                    continue
                if key[0] == pk[0] and key[1] > pk[1]:
                    ok = 0.0
                elif key[0] == pk[0] + 1 and key[1] in ("", "A"):
                    ok = 0.0
                elif pk[0] + 2 <= key[0] <= pk[0] + 6 and key[1] == "":
                    ok = -0.25 * (key[0] - pk[0] - 1)
                else:
                    continue
                total = best[p][0] + c["score"] + ok
                if top is None or total > top[0] + 1e-9:
                    top = (total, p)
        best.append(top if top else (None, -1))
        by_num[key[0]].append(j)
    ends = [j for j in range(len(best)) if best[j][0] is not None]
    if not ends:
        return []
    end = max(ends, key=lambda j: (round(best[j][0], 3), cands[j]["i"]))
    chain, j = [], end
    while j >= 0:
        chain.append(cands[j])
        j = best[j][1]
    chain.reverse()
    return chain


def select_chain(cands, stream=None):
    """Headings with a title and a dash ("12. Fixing of wages.-") are trusted first: their chain is the list of sections, and a numbered line without a title is added only where
    the next number is missing (between two of them, before the first, after the last). A document whose headings have no dash gets the best chain of all the numbered lines."""
    strong = [c for c in cands if c["score"] >= 0.9]
    chain_s = find_chain(strong, any_start=True) if len(strong) >= 5 else []
    if len(chain_s) < max(5, 0.5 * len(strong)):   # too few of the titled headings form a chain: they are not the section headings (a list in a schedule, say)
        return find_chain([c for c in cands if c["score"] >= 0.2])
    weak = [c for c in cands if c["score"] < 0.9]

    def fill(numbers, lo, hi, last_i):
        got = []
        for n in numbers:
            hit = next((c for c in weak if c["key"] == (n, "") and last_i < c["i"] < hi and lo <= c["i"]), None)
            if hit is None:
                break
            got.append(hit)
            last_i = hit["i"]
        return got

    first, last = chain_s[0], chain_s[-1]
    out = []
    lead = []
    if first["key"][0] > 1:
        lead = fill(range(1, first["key"][0]), 0, first["i"], -1)
        if len(lead) != first["key"][0] - 1:
            lead = []
    out.extend(lead)
    for a, b in zip(chain_s, chain_s[1:] + [None]):
        out.append(a)
        if b is None:
            break
        numbers = range(a["key"][0] + 1, b["key"][0])
        out.extend(fill(numbers, a["i"], b["i"], a["i"]))
    # after the last heading with a dash only up to the first schedule / form
    limit = 10 ** 9
    if stream is not None:
        for i in range(last["i"] + 1, len(stream)):
            l = stream[i]
            if SCHEDULE.match(l.text) and len(l.text) <= 100 and (l.text.isupper() or l.indent > l.margin + 8):
                limit = i
                break
    out.extend(fill(range(last["key"][0] + 1, last["key"][0] + 400), last["i"], limit, last["i"]))
    return out


def find_chapters(stream, first_start, last_start):
    out, last = [], 0
    pool = []
    for i in range(max(0, first_start - 12), last_start):
        l = stream[i]
        m = CHAPTER.match(l.text)
        if m and len(l.text) <= 120:
            pool.append((i, m))
    use_part = not any(m.group("kind").upper() == "CHAPTER" for _, m in pool)
    for i, m in pool:
        kind = m.group("kind").upper()
        if kind == "PART" and not use_part:
            continue
        if kind == "PART" and re.fullmatch(r"[A-Z]", m.group("num")) and not stream[i].text.isupper():
            continue
        num = re.sub(r"\s*[-–]\s*", "-", m.group("num").strip())
        base = re.match(r"[IVXLC]+|\d+", num)
        suffix = num[len(base.group(0)):].lstrip("-").strip() if base else ""
        value = (roman_value(base.group(0)) if base.group(0)[0] in "IVXLC" else int(base.group(0))) if base else 0
        value = value + (0.5 if suffix else 0)
        rest = m.group("rest").strip()
        if rest and not (rest.isupper() or rest[:1].isupper()):
            continue
        if re.search(r"\b(?:of|to|under)\b.*\b(?:Act|Rules|Schedule|Code)\b", rest) and not rest.isupper():
            continue
        if value <= last:
            continue
        title_lines = [rest] if rest else []
        j = i + 1
        while j < len(stream) and len(title_lines) < 4:
            t = stream[j].text
            if parse_heading(t) or PARA_START.match(t) or CHAPTER.match(t) or SCHEDULE.match(t) or re.match(r"^\d", t) or len(t) > 95:
                break
            if t.isupper() or (stream[j].indent > stream[j].margin + 10 and not t.endswith((".", ";", ","))) or (not title_lines and not t.endswith(".")):
                title_lines.append(t)
                j += 1
            else:
                break
        out.append({"start": i, "head_end": j, "kind": kind, "number": num, "title": tidy(" ".join(title_lines)).strip(" -–—.:") or f"{kind.title()} {num}"})
        last = value
    return out


def toc_indexes(stream, first_start):
    """Lines of the contents above the first section ('ARRANGEMENT OF SECTIONS'): only lines that look like entries of it, so nothing else is ever taken for contents."""
    start = None
    for i in range(0, first_start):
        t = stream[i].text.strip()
        if re.match(r"^(?:ARRANGEMENT OF (?:SECTIONS|RULES|REGULATIONS|PARAGRAPHS|CLAUSES)|CONTENTS|TABLE OF CONTENTS|INDEX|Contents)\b", t) and len(t) < 60:
            start = i
            break
    if start is None:
        return set(), []
    marked, entries, misses = {start}, [], 0
    last_entry = None
    for i in range(start + 1, first_start):
        t = stream[i].text
        h = parse_heading(t)
        if (h and (h.dot or TOC_LINE.search(t))) or CHAPTER.match(t) or SCHEDULE.match(t) or re.fullmatch(r"(?:SECTIONS?|RULES?|REGULATIONS?|Sec\.?|Page|Rule|Regulation|Page No\.?)\.?", t.strip(), flags=re.I) \
                or (re.fullmatch(r"(?:THE\s+)?[A-Z ,’'()&-]{4,80}", t.strip()) and misses < 2) or re.search(r"\.{4,}\s*\d*\s*$", t):
            marked.add(i)
            misses = 0
            if h and (h.dot or TOC_LINE.search(t)):
                entries.append({"key": key_of(h.num, h.suf), "title": re.sub(r"(?:\s*\.){3,}\s*\d*\s*$", "", h.rest).strip(), "line": i})
                last_entry = entries[-1]
            else:
                last_entry = None
        elif last_entry is not None and len(t) <= 110 and not re.match(r"^(?:An Act|WHEREAS|BE it|In exercise)", t) and (t[:1].islower() or not t.endswith(".")):
            marked.add(i)
            last_entry["title"] = (last_entry["title"] + " " + t).strip()
        else:
            misses += 1
            last_entry = None
            if misses > 3 or len(t) > 130:
                break
    # only a real contents is dropped: it must hold a good number of entries
    if len(entries) < 4:
        return set(), []
    return marked, entries


# ───────────────────────── text -> HTML ─────────────────────────

def cells_of(raw):
    t = re.sub(r"(?:\s*\.){4,}", " ", raw)
    return [c.strip() for c in re.split(r"\s{3,}|\t", t) if c.strip()]


def to_units(lines, pages=None, layout=False, split_right=True):
    """lines: [(indent, text-with-marks, raw-with-marks)] -> units: paragraph dicts and table dicts.
    layout=True (the schedules and forms): the lines keep their lines, their indent and their centring (scripts/act_layout.py); pages = the page of each line."""
    if any(act_tables.is_table_line(txt) for _ind, txt, _raw in lines):
        # a ruled table that the PDF draws (scripts/act_tables.py) stands in the lines as one line: it goes in as it is
        units, start = [], 0
        for i, (_ind, txt, _raw) in enumerate(lines):
            if act_tables.is_table_line(txt):
                if start < i:
                    units.extend(to_units(lines[start:i], pages[start:i] if pages else None, layout, split_right))
                reg = act_tables.REGISTRY.get(txt.strip())
                if reg:
                    units.append({"text": reg["plain"], "marker": None, "level": 0, "html": reg["html"]})
                start = i + 1
        if start < len(lines):
            units.extend(to_units(lines[start:], pages[start:] if pages else None, layout, split_right))
        return units
    units = []
    tables = act_layout.table_blocks(lines, to_html_text, tidy, forms=layout)
    cursor = 0

    def paragraphs(a, b):
        if a >= b:
            return
        if layout:
            for p in act_layout.layout_paragraphs(lines[a:b], (pages or [0] * len(lines))[a:b], split_right, (lines, pages or [0] * len(lines))):
                units.append({"text": p["text"], "marker": None, "level": p["level"], "align": p["align"]})
        else:
            units.extend(build_paragraphs([(ind, txt) for ind, txt, _raw in lines[a:b]]))

    for a, b, html, plain in tables:
        paragraphs(cursor, a)
        units.append({"text": plain, "marker": None, "level": 0, "html": html})
        cursor = b
    paragraphs(cursor, len(lines))
    return units


def build_paragraphs(lines):
    paras, last_alpha = [], None
    widest = max((len(t) for _, t in lines), default=0)
    prev_len = None
    for indent, text in lines:
        if not text.strip():
            continue
        m = PARA_START.match(text)
        # a line that stops well short of the others ends its paragraph (a title, a date, the last line of a paragraph): the next capital starts a new one
        short_end = (prev_len is not None and widest >= 60 and prev_len < 0.55 * widest and paras
                     and (paras[-1]["text"].endswith((".", ":", ";", "—", "?", "]", ")")) or paras[-1]["text"].isupper()) and (text.strip()[:1].isupper() or text.strip()[:1].isdigit() or text.strip()[:1] in "([“\""))
        prev_len = len(text)
        if m or not paras or short_end:
            marker = m.group(1) if m else None
            if marker and re.fullmatch(r"\d+[A-Z]{0,2}", marker):
                last_alpha = None
            level = clause_level(marker, indent, last_alpha)
            as_letter = bool(marker and re.fullmatch(r"[a-z]", marker)) and (not ROMAN.match(marker) or (marker, last_alpha) in (("i", "h"), ("v", "u"), ("x", "w")))
            if as_letter:
                last_alpha = marker
            if m and m.group(2) == "Provided":
                level = 1
            paras.append({"text": text.strip(), "marker": marker, "level": level, "indent": indent})
        else:
            prev = paras[-1]["text"]
            if re.search(r"[A-Za-z]-$", prev) and text.strip()[:1].islower():
                paras[-1]["text"] = prev + text.strip()
            else:
                paras[-1]["text"] += " " + text.strip()
    return paras


def unit_html(u):
    if "html" in u:
        return u["html"]
    attr = f' data-indent="{min(u["level"], 6)}"' if u["level"] else ""
    if u.get("align"):
        attr += f' data-align="{u["align"]}"'
    text = to_html_text(tidy(u["text"])).replace("\x03", "\u00a0")
    if u.get("align") == "center" and u["text"].isupper():
        text = f"<strong>{text}</strong>"
    return f"<p{attr}>{text}</p>"


# ───────────────────────── the parser ─────────────────────────

STRICT_SCHEDULE = re.compile(r"^(?:\x01\d+\x02|\d{1,2}\s?\[?)?\s*(?:THE\s+)?(?:(?:FIRST|SECOND|THIRD|FOURTH|FIFTH|SIXTH|SEVENTH|EIGHTH|NINTH|TENTH)\s+)?SCHEDULES?\b[\s\-–—:.]*(?:[IVXLC]+\b|\d{1,2}[A-Z]?\b)?[\s\-–—:.]*(?:\(.{0,60}\))?\s*$", re.I)


STRICT_SCHEDULE_TITLED = re.compile(r"^(?:THE\s+)?SCHEDULES?\s+(?:[IVXLC]+|\d{1,2}[A-Z]?)\s*[:\-–—.]\s*[A-Z][^.]{3,90}$")


def cut_at_schedule(chain, stream):
    """The numbers of a list inside a schedule (the standards of a schedule numbered 1 to 114, the items of a schedule that go on counting after the last rule) continue the numbers of the rules
    and so join the chain. The chain stops at the heading of the FIRST schedule (a line that is only SCHEDULE, SCHEDULE I, FIRST SCHEDULE, or Schedule I with its title) when no titled
    heading follows it: a rule that has a title and a dash after a schedule is a rule, a bare numbered line is an item of the schedule."""
    if len(chain) < 4:
        return chain
    first_id = re.compile(r"(?:^|[^A-Za-z])(?:I|1|FIRST|ONE)(?![A-Za-z0-9])", re.I)
    for i in range(chain[2]["start"] + 1, len(stream)):
        text = re.sub(r"^(?:\x01\d+\x02\[?|\d{1,2}(?=[A-Za-z]))\s*", "", stream[i].text.strip())
        strict = len(text) <= 70 and STRICT_SCHEDULE.match(text) and (text.isupper() or re.search(r"(?:^|[^A-Za-z])(?:[IVXLC]+|[0-9]+[A-Z]?)(?![A-Za-z])", text))
        titled = len(text) <= 120 and STRICT_SCHEDULE_TITLED.match(text)
        lead = len(text) <= 170 and SCHEDULE_LEAD.match(text)
        if not (strict or titled or lead):
            continue
        ident = (lead.group("id") if lead else text)
        bare = re.fullmatch(r"(?:THE\s+)?SCHEDULE\.?", text, flags=re.I)
        if not (bare or first_id.search(ident if lead else re.sub(r"(?i)^the\s+", "", text))):
            continue            # a later schedule (Schedule III): the first one has not been seen, so this is no place to stop
        before = [c for c in chain if c["start"] < i]
        after = [c for c in chain if c["start"] > i]
        if len(before) >= 3 and all(c["score"] < 0.9 for c in after):
            return before
    return chain


def parse_document(texts, meta, columns_note=None, side_titles=None):
    stream, notes_by_page, dropped = build_stream(texts)
    qa = {"pages": len(texts), "lines": len(stream), "dropped_lines": dropped[:400], "dropped_count": len(dropped), "notes": columns_note or [], "margin_headings": stream.margin_fragments is not None}
    cands = candidates(stream)
    chain = cut_at_schedule(select_chain(cands, stream), stream)
    qa["sections_found"] = len(chain)
    if len(chain) < 3:
        chain = []
    first_start = chain[0]["start"] if chain else len(stream)
    last_start = chain[-1]["start"] if chain else len(stream)
    chapters = find_chapters(stream, first_start, last_start) if chain else []
    qa["chapters_found"] = len(chapters)
    toc_set, toc_entries = toc_indexes(stream, first_start) if chain else (set(), [])
    qa["toc_entries"] = len(toc_entries)
    qa["toc_lines"] = [stream[i].text for i in sorted(toc_set)]

    # schedules: only after the last section of the chain
    schedules = []
    if chain:
        for i in range(chain[-1]["i"] + 1, len(stream)):
            l = stream[i]
            m = SCHEDULE.match(l.text)
            loose = False
            if not m and len(l.text) <= 80:
                # "Schedule II", "Form 'M'", "Annexure A" in capitals and small letters, a line of its own (a footnote mark may stick to it: "1Schedule -I (See Rule 3)")
                m = SCHEDULE_SHORT.match(re.sub(r"^(?:\x01\d+\x02\[?|\d{1,2}(?=[A-Za-z]))\s*", "", l.text.strip()))
                loose = m is not None
            if not m and len(l.text) <= 170:
                # a heading with its title or the heading of its table on the same line ("Schedule X - Hazardous Chemicals Part I ...", "Schedule II List of Priority Substances Sr. ..."):
                # the line begins with the word and a number, and the line before it ended a sentence or a table (the line is not the continuation of a text that mentions a schedule)
                head = re.sub(r"^(?:\x01\d+\x02\[?|\d{1,2}(?=[A-Za-z]))\s*", "", l.text.strip())
                prev = stream[i - 1].text.strip() if i > 0 else ""
                m2 = SCHEDULE_LEAD.match(head)
                if m2 and (not prev or prev[-1:] in ".;:)]—-" or prev.isupper() or len(prev) < 45):
                    m, loose = m2, True
            if not m or len(l.text) > 170 or (not loose and len(l.text) > 100) or re.search(r"contd|continued|\(cont", l.text, flags=re.I):
                continue
            word = m.group("word").upper()
            form = word in ("FORM", "FORMS", "PERFORMA")
            if not loose:
                if form and not (l.text.isupper() or l.indent > l.margin + 8 or re.match(r"^FORM[\s-]*(?:No\.?\s*)?[\dIVXLC]+[A-Z]?\s*$", l.text)):
                    continue
                if not form and not (l.text.isupper() or l.indent > l.margin + 8):
                    continue
            schedules.append(i)
    sched_events = []
    for n, i in enumerate(schedules):
        title_lines, j = [], i + 1
        limit = schedules[n + 1] if n + 1 < len(schedules) else len(stream)
        while j < limit and len(title_lines) < 3:
            t = stream[j].text
            if (t.isupper() or re.match(r"^\(\s*(?:See|Vide|Refer|\[)", t)) and len(t) < 90 and not parse_heading(t):
                title_lines.append(t)
                j += 1
            else:
                break
        label = tidy(re.sub(r"^\d{1,2}(?=[A-Za-z])", "", re.sub(r"^[\[\s]+|\x01\d+\x02", "", stream[i].text)))
        label = re.sub(r"^(FORMS?|SCHEDULES?|ANNEXURES?|ANNEX|APPENDIX|PERFORMA)(?=[IVXLC]{1,5}(?![A-Za-z])|\d)", r"\1 ", label)      # "FORMIII" -> "FORM III"
        sched_events.append({"start": i, "head_end": j, "label": label, "title_lines": title_lines})
    qa["schedules_found"] = len(sched_events)

    events = []
    for c in chapters:
        events.append({"start": c["start"], "head_end": c["head_end"], "type": "chapter", "data": c})
    for c in chain:
        events.append({"start": c["start"], "head_end": c["i"] + c["used"], "type": "section", "data": c})
    for s in sched_events:
        events.append({"start": s["start"], "head_end": s["head_end"], "type": "schedule", "data": s})
    events.sort(key=lambda e: (e["start"], {"chapter": 0, "section": 1, "schedule": 2}[e["type"]]))
    for k, e in enumerate(events):
        e["end"] = events[k + 1]["start"] if k + 1 < len(events) else len(stream)
        if e["end"] < e["head_end"]:
            e["head_end"] = e["end"]

    refs_used = collections.defaultdict(set)
    qa.update({"marks_without_note": 0, "notes_total": 0, "notes_unmarked": 0})

    def convert(range_lines):
        refs, notes, out = {}, {}, []
        for l in range_lines:
            def repl(m, page=l.page):
                n = int(m.group(1))
                note = notes_by_page.get(page, {}).get(n)
                if note is None:
                    qa["marks_without_note"] += 1
                    return m.group(0)
                key = (page, n)
                refs_used[page].add(n)
                if key not in refs:
                    refs[key] = len(refs) + 1
                    notes[refs[key]] = note
                return f"\x01{refs[key]}\x02"
            star = notes_by_page.get(l.page, {}).get("*")
            text, raw = l.text, l.raw
            if text.startswith("*") and star and not text.startswith("***"):
                key = (l.page, "*")
                refs_used[l.page].add("*")
                if key not in refs:
                    refs[key] = len(refs) + 1
                    notes[refs[key]] = star
                text = f"\x01{refs[key]}\x02" + text[1:]
                raw = f"\x01{refs[key]}\x02" + raw[1:]
            out.append((l.indent, MARK.sub(repl, text), MARK.sub(repl, raw)))
        return out, notes

    def amendments_for(text, notes):
        used = sorted({int(x) for x in re.findall(r"\x01(\d+)\x02", text)})
        return [{"reference": str(r), "description": tidy(notes[r])} for r in used if r in notes]

    def node(kind, number, title, units, notes, status="active"):
        raw = " ".join(u["text"] for u in units)
        return {"kind": kind, "number": number, "title": title or "", "status": status, "body_html": "".join(unit_html(u) for u in units) or None,
                "amendments": amendments_for(raw, notes), "children": []}

    toc_titles = {e["key"]: e["title"] for e in toc_entries if e["title"]}
    built = {}
    qa.update({"subsections": 0, "sections_without_text": [], "sections_split": 0})
    for e in events:
        if e["type"] != "section":
            continue
        c = e["data"]
        m = c["m"]
        label = f"{int(m.num)}{c['key'][1]}"
        body_lines = list(stream[e["head_end"]:e["end"]])
        side = (side_titles or {}).get(label)
        title = side or c["pre"] or c["title"]
        first_body = c["body"] if not c["pre"] else c["rest"]
        if side:
            # the heading is the margin heading of the page: the whole numbered line, and the lines a title might have taken, are the text of the section
            first_body = c["rest"]
            body_lines = list(stream[c["i"] + 1:e["end"]])
        if first_body:
            head = stream[c["i"]]
            body_lines.insert(0, Line(head.page, head.indent, first_body, first_body, head.margin))
        converted, notes = convert(body_lines)
        heading_marks = re.findall(r"\x01(\d+)\x02", m.lead or "")
        units = to_units(converted)
        plain = " ".join(u["text"] for u in units)
        status = "active"
        if re.fullmatch(r"\W*(\x01\d+\x02)?\W*(Omitted|\*\*\*|\*\s*\*\s*\*)\W*", plain, flags=re.I) or (not plain.strip() and re.search(r"omitted|repealed|\*\*\*", m.rest or "", flags=re.I)):
            status = "omitted"
        if re.search(r"^\W*\[?\s*(?:Repealed|Rep\.)", plain, flags=re.I) or re.search(r"^\[?\s*(?:Repealed|Rep\.)", title, flags=re.I):
            status = "repealed"
        if re.search(r"^\[?\s*Omitted", title, flags=re.I):
            status = "omitted"
        title_clean = re.sub(r"\x01\d+\x02\[?|^\[|\]$", "", title).strip()
        if not title_clean:
            title_clean = toc_titles.get(c["key"]) or ("Omitted" if status == "omitted" else f"{meta.get('unit_name', 'Section')} {label}")
        starts = sub_split(units, max_lead=1)
        top_units = units if not starts else units[: starts[0]]
        sec = node("Section", label[:40], title_clean[:500], top_units, notes, status)
        if heading_marks:
            sec["amendments"] = amendments_for(" ".join(f"\x01{x}\x02" for x in heading_marks), notes) + sec["amendments"]
        if starts:
            qa["sections_split"] += 1
            bounds = starts + [len(units)]
            for a, b in zip(bounds, bounds[1:]):
                group = [dict(u) for u in units[a:b]]
                first = group[0]
                number = f"({first['marker']})"
                first["text"] = re.sub(r"^((?:\x01\d+\x02\[\s*)*)\([0-9A-Za-z]+\)\s*", r"\1", first["text"])
                first["level"] = 0
                plain_sub = re.sub(r"\x01\d+\x02", "", " ".join(g["text"] for g in group))
                excerpt = re.sub(r"^[\[\s]+", "", tidy(plain_sub))[:110].rstrip()
                sec["children"].append(node("Sub Section", number[:40], excerpt or number, group, notes))
                qa["subsections"] += 1
        if not sec["body_html"] and not sec["children"] and status == "active":
            qa["sections_without_text"].append(f"{label}. {title_clean}")
        sec["_page"] = stream[c["i"]].page
        built[e["start"]] = sec

    # footnotes that no mark in the text points to go to the section the page started in
    orphans = collections.defaultdict(list)
    for page, notes in notes_by_page.items():
        for n, text in notes.items():
            if n not in refs_used.get(page, set()):
                orphans[page].append((n, text))
                qa["notes_unmarked"] += 1
    qa["notes_total"] = sum(len(n) for n in notes_by_page.values())

    top_level, cur = [], None
    for e in events:
        if e["type"] == "chapter":
            c = e["data"]
            lines = list(stream[e["head_end"]:e["end"]])
            converted, notes = convert(lines)
            units = to_units(converted)
            number = c["number"] if c["kind"] == "CHAPTER" else f"Part {c['number']}"
            cur = {"kind": "Chapter", "number": number[:40], "title": c["title"][:500] or number, "status": "active", "body_html": "".join(unit_html(u) for u in units) or None,
                   "amendments": amendments_for(" ".join(u["text"] for u in units), notes), "children": [], "_page": stream[e["start"]].page}
            top_level.append(cur)
        elif e["type"] == "section":
            (cur["children"] if cur is not None else top_level).append(built[e["start"]])
    flat = []
    for n in top_level:
        flat.extend([n] if n["kind"] == "Section" else n["children"])
    for page, items in orphans.items():
        previous = [s for s in flat if s.get("_page", 0) <= page]
        target = previous[-1] if previous else (flat[0] if flat else (top_level[0] if top_level else None))
        if target is None:
            continue
        base = len(target["amendments"])
        for k, (n, text) in enumerate(items, 1):
            target["amendments"].append({"reference": f"{base + k}", "description": tidy(text)})

    # the preamble: everything above the first event, without the contents
    first = events[0]["start"] if events else len(stream)
    pre_lines = [l for i, l in enumerate(stream[:first]) if i not in toc_set]
    pre_converted, pre_notes = convert(pre_lines)
    pre_units = to_units(pre_converted, [l.page for l in pre_lines], layout=True)
    if pre_units:
        if top_level and top_level[0]["kind"] == "Chapter" and not top_level[0]["body_html"] and events and events[0]["type"] == "chapter":
            top_level[0]["body_html"] = "".join(unit_html(u) for u in pre_units)
            top_level[0]["amendments"] = amendments_for(" ".join(u["text"] for u in pre_units), pre_notes) + top_level[0]["amendments"]
        elif top_level and top_level[0]["kind"] == "Chapter" and events and events[0]["type"] == "chapter":
            top_level[0]["body_html"] = "".join(unit_html(u) for u in pre_units) + (top_level[0]["body_html"] or "")
        else:
            top_level.insert(0, {"kind": "Chapter", "number": None, "title": "Preamble", "status": "active", "body_html": "".join(unit_html(u) for u in pre_units),
                                 "amendments": amendments_for(" ".join(u["text"] for u in pre_units), pre_notes), "children": []})

    out_sched = []
    for e in events:
        if e["type"] != "schedule":
            continue
        s = e["data"]
        sched_lines = list(stream[e["head_end"]:e["end"]])
        converted, notes = convert(sched_lines)
        units = to_units(converted, [l.page for l in sched_lines], layout=True)
        title = tidy(" ".join(s["title_lines"])) or s["label"]
        out_sched.append(node("Schedule", s["label"][:40], title[:500], units, notes))
    if not chain:
        converted, notes = convert(stream)
        top_level = [node("Chapter", None, "Full text", to_units(converted), notes)]
        out_sched = []
        qa["structure"] = "none found: whole text kept in one block"
    else:
        qa["structure"] = "sections found"

    def clean(n):
        n.pop("_page", None)
        n["title"] = re.sub(r"^[^\w(\[“\"]+", "", re.sub(r"\s+", " ", n["title"])).strip()
        if len(n["title"]) < 2:
            n["title"] = (n["title"] + " -")[:3] if n["title"] else "Untitled"
        if len(n["amendments"]) > 100:
            extra = n["amendments"][99:]
            n["amendments"] = n["amendments"][:99] + [{"reference": "more", "description": " ".join(f"({a['reference']}) {a['description']}" for a in extra)[:4000]}]
        for a in n["amendments"]:
            a["description"] = a["description"][:4000] if len(a["description"]) >= 2 else (a["description"] + " -")
        for ch in n["children"]:
            clean(ch)
    for n in top_level + out_sched:
        clean(n)
    return {"act": meta, "nodes": top_level + out_sched, "qa": qa}


# ───────────────────────── coverage ─────────────────────────

def tokens(text):
    return re.findall(r"[A-Za-z]{2,}|\d+", text)


def strip_html(h):
    h = re.sub(r"<sup>\d+</sup>", " ", h or "")
    return html.unescape(re.sub(r"<[^>]+>", " ", h))


def collect_text(nodes):
    parts = []
    for n in nodes:
        parts.append(f"{n.get('number') or ''} {n.get('title') or ''} {strip_html(n.get('body_html'))}")
        parts.extend(a["description"] for a in n.get("amendments", []))
        parts.append(collect_text(n.get("children", [])))
    return " ".join(parts)


def coverage(texts, result):
    """Share of the words of the pages that are in the result, apart from the lines taken out on purpose (running headers, page numbers, contents)."""
    stream, notes_by_page, dropped = build_stream(texts)
    src = []
    for l in stream:
        src.append(MARK.sub(" ", act_tables.expand(l.text)))
    for notes in notes_by_page.values():
        src.extend(notes.values())
    if getattr(stream, "margin_fragments", None):
        src.extend(stream.margin_fragments)
    toc = set(tokens(" ".join(result["qa"].get("toc_lines", []))))
    src_tokens = collections.Counter(t.lower() for t in tokens(" ".join(src)))
    out_tokens = collections.Counter(t.lower() for t in tokens(collect_text(result["nodes"])))
    # contents lines are repeated in the tree (titles of chapters / sections), so they are not expected twice
    for t in tokens(" ".join(result["qa"].get("toc_lines", []))):
        src_tokens[t.lower()] -= 1
    missing = collections.Counter()
    for t, c in src_tokens.items():
        d = c - out_tokens.get(t, 0)
        if d > 0:
            missing[t] = d
    alpha_total = sum(c for t, c in src_tokens.items() if t.isalpha() and c > 0)
    alpha_missing = sum(c for t, c in missing.items() if t.isalpha())
    num_total = sum(c for t, c in src_tokens.items() if t.isdigit() and c > 0)
    num_missing = sum(c for t, c in missing.items() if t.isdigit())
    return {"alpha_total": alpha_total, "alpha_missing": alpha_missing, "alpha_pct": round(100 * (1 - alpha_missing / max(alpha_total, 1)), 3),
            "num_total": num_total, "num_missing": num_missing, "num_pct": round(100 * (1 - num_missing / max(num_total, 1)), 3), "top_missing": missing.most_common(25)}


def weak_pages(texts, result, floor=97.0, first_page=1):
    """Page by page check: the words of every page, two at a time in their order, must be in the result. -> [(page, share of the word triples found, [some words missing])] for the pages
    below `floor` percent. A line that is a page number, a running head or part of the contents is not counted (the lines the parser takes out on purpose)."""
    stream, notes_by_page, dropped = build_stream(texts)
    toc = {t for t in (result.get("qa", {}).get("toc_lines") or [])}
    out_tokens = [t.lower() for t in tokens(collect_text(result["nodes"]))]
    have = {tuple(out_tokens[i:i + 2]) for i in range(len(out_tokens) - 1)}
    per_page = collections.defaultdict(list)
    for l in stream:
        if l.text in toc:
            continue
        per_page[l.page].extend(t.lower() for t in tokens(MARK.sub(" ", act_tables.expand(l.text))))
    for page, notes in notes_by_page.items():
        for text in notes.values():
            per_page[page].extend(t.lower() for t in tokens(text))
    bad = []
    for page in sorted(per_page):
        toks = per_page[page]
        grams = [tuple(toks[i:i + 2]) for i in range(len(toks) - 1)]
        if len(grams) < 6:
            continue
        missing = [g for g in grams if g not in have]
        pct = 100.0 * (1 - len(missing) / len(grams))
        if pct < floor:
            words = []
            for g in missing:
                for w in g:
                    if w not in words and len(words) < 8:
                        words.append(w)
            bad.append((first_page + page - 1, round(pct, 1), words))
    return bad
