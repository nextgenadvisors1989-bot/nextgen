"""The two smaller books of the library:

  * IS 14489:2018 (Occupational Health and Safety Audit - Code of Practice, First Revision, BIS): the foreword, the clauses 1 to 7 (the sub clauses 3.1 ... as sub sections) and the
    Annexes A (elements), B (records) and C (the sample checklist, C-1 ... C-25) as schedules;
  * the Handbook on Sexual Harassment of Women at Workplace (Ministry of Women and Child Development, 2015): the messages, the sections 1 to 6 and their parts (1.1 ... 4.9).
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import act_books as B  # noqa: E402
import act_parser_generic as P  # noqa: E402
from act_parser_factories import tidy, to_html_text  # noqa: E402

NL = chr(10)


def para(text, indent=0):
    attr = f' data-indent="{indent}"' if indent else ""
    return f"<p{attr}>{to_html_text(tidy(text))}</p>"


def clean_lines(texts):
    lines, where, dropped = B.lines_of(texts)
    return [t for _, t, _ in lines], dropped


def title_case(text):
    small = {"and", "of", "the", "for", "to", "in", "on", "at", "by", "a", "an", "or"}
    words = text.lower().split()
    return " ".join(w if (k and w in small) else (w.upper() if w.strip("()/,.") in ("oh", "&", "ohs", "oh&s", "ppe", "sop", "msds", "ohc", "srd", "do", "nsg") else (w.capitalize() if not w.startswith("(") else "(" + w[1:].capitalize())) for k, w in enumerate(words))


# ───────────────────────── IS 14489 ─────────────────────────

def build_is14489(reading, layout, meta):
    """reading: the page texts in reading order (columns one after the other); layout: the same with the layout kept."""
    nodes, used = [], []
    # the foreword
    used.append(reading[1])
    fore = [l for l in clean_lines([reading[1]])[0] if l.strip()]
    nodes.append(B.node("Chapter", None, "Foreword", "".join(para(l) for l in fore if l.strip().upper() != "FOREWORD")))
    # the clauses, pages 3-8
    body_pages = reading[2:8]
    used.extend(body_pages)
    lines, _ = clean_lines(body_pages)
    lines = [l for l in lines if not re.fullmatch(r"(?:Indian Standard|IS 14489\s*:\s*2018)", l.strip())]
    top = re.compile(r"^(\d)\s+([A-Z][A-Z ,&/()'’\-—]+)$")
    sub = re.compile(r"^(\d+\.\d+)\s+(.*)$")
    deep = re.compile(r"^(\d+\.\d+\.\d+(?:\.\d+)*)\s+(.*)$")
    sections, cur, subn = [], None, None
    i = 0
    title_pre = []
    while i < len(lines):
        l = lines[i].strip()
        m = top.match(l)
        if m:
            title = m.group(2)
            while i + 1 < len(lines) and re.fullmatch(r"[A-Z ,&/()'’\-—]{4,}", lines[i + 1].strip()) and not top.match(lines[i + 1].strip()):
                title += " " + lines[i + 1].strip()
                i += 1
            cur = {"n": m.group(1), "title": title_case(title), "body": [], "subs": []}
            sections.append(cur)
            subn = None
            i += 1
            continue
        if cur is None:
            title_pre.append(l)
            i += 1
            continue
        if deep.match(l):
            (subn["body"] if subn else cur["body"]).append(f"<p><strong>{to_html_text(deep.match(l).group(1))}</strong> {to_html_text(tidy(deep.match(l).group(2)))}</p>")
            i += 1
            continue
        ms = sub.match(l)
        if ms and (not subn or ms.group(1) != subn["n"]):
            head = ms.group(2)
            t = re.split(r"\s+[—–-]\s+", head, maxsplit=1)[0]
            subn = {"n": ms.group(1), "title": (t if len(t) < 90 else t[:87] + "..."), "body": [para(l)]}
            cur["subs"].append(subn)
            i += 1
            continue
        indent = 1 if re.match(r"^(?:[a-z]\)|\([a-z]\)|[ivx]+\))\s", l) else 0
        (subn["body"] if subn else cur["body"]).append(para(l, indent))
        i += 1
    for s in sections:
        nodes.append(B.node("Section", s["n"], s["title"], "".join(s["body"]), None, [B.node("Sub Section", x["n"], x["title"], "".join(x["body"])) for x in s["subs"]]))
    # Annex A (pages 9-10): the lists are printed in two columns; the lines keep their place
    used.extend(reading[8:10])
    a_body, _ = B.layout_html(layout[8:10], split_right=False)
    nodes.append(B.node("Schedule", "ANNEX A", "ANNEX A (Clauses 3.8 and 5.2.4) - ELEMENTS OF OCCUPATIONAL HEALTH AND SAFETY (OH & S) SYSTEMS", a_body))
    used.append(reading[10])
    b_body, _ = B.layout_html(layout[10:11], split_right=False)
    nodes.append(B.node("Schedule", "ANNEX B", "ANNEX B (Clause 5.3.3) - TYPES OF RECORDS TO BE EXAMINED DURING THE SAFETY AUDIT", b_body))
    # Annex C (pages 12-25): C-1 ... C-25, each with its parts C-1.1 ...
    c_pages = reading[11:25]
    used.extend(c_pages)
    clines, _ = clean_lines(c_pages)
    clines = [l for l in clines if not re.fullmatch(r"IS 14489\s*:\s*2018", l.strip())]
    clines = [part for l in clines for part in re.split(r"\s+(?=C-\d{1,2}(?:\.\d+)+\s+[A-Z])", l)]
    c_top = re.compile(r"^C-\s?(\d{1,2})\s+([A-Z][A-Z ,&/()'’\-]+)$")
    c_sub = re.compile(r"^C-\s?(\d{1,2}(?:\.\d+)+)\s+(.+)$")
    c_sections, ccur, csub = [], None, None
    intro = []
    for l in clines:
        l = l.strip()
        m = c_top.match(l)
        if m:
            ccur = {"n": "C-" + m.group(1), "title": title_case(m.group(2)), "body": [], "subs": []}
            c_sections.append(ccur)
            csub = None
            continue
        ms = c_sub.match(l)
        if ms and ccur is not None:
            depth = ms.group(1).count(".")
            if depth == 1:
                csub = {"n": "C-" + ms.group(1), "title": ms.group(2)[:200], "body": []}
                ccur["subs"].append(csub)
            else:
                (csub["body"] if csub else ccur["body"]).append(f"<p><strong>C-{to_html_text(ms.group(1))}</strong> {to_html_text(tidy(ms.group(2)))}</p>")
            continue
        if ccur is None:
            intro.append(para(l))
            continue
        indent = 1 if re.match(r"^(?:[a-z]\)|\([a-z]\)|[ivx]+\)|[0-9]\))\s", l) else 0
        (csub["body"] if csub else ccur["body"]).append(para(l, indent))
    c_children = [B.node("Section", s["n"], s["title"], "".join(s["body"]), None, [B.node("Sub Section", x["n"], x["title"], "".join(x["body"])) for x in s["subs"]]) for s in c_sections]
    nodes.append(B.node("Schedule", "ANNEX C", "ANNEX C - SAMPLE CHECKLIST FOR OCCUPATIONAL HEALTH AND SAFETY AUDIT", "".join(intro), None, c_children))
    result = {"act": meta, "nodes": nodes, "book": True, "qa": {"structure": "standard", "pages": len(reading), "notes": ["left out: page 1 (cover), pages 26-28 (the BIS pages: Bureau of Indian Standards notes and committee)"]}}
    result["qa"]["coverage"] = P.coverage(used, {"nodes": nodes, "qa": {"toc_lines": []}})
    return result


# ───────────────────────── the POSH handbook ─────────────────────────

POSH_TOC = [
    ("1", "INTRODUCTION", [("1.1", "THE MANDATE"), ("1.2", "THE GENESIS"), ("1.3", "THE ACT"), ("1.4", "PURPOSE OF THIS HANDBOOK"), ("1.5", "WHO IS THIS HANDBOOK FOR"), ("1.6", "STRUCTURE OF THE HANDBOOK")]),
    ("2", "WORKPLACE SEXUAL HARASSMENT - WHAT IS IT?", [("2.1", "WHO IS AN AGGRIEVED WOMAN"), ("2.2", "WHAT IS A WORKPLACE"), ("2.3", "WHAT IS SEXUAL HARASSMENT AT THE WORKPLACE"),
                                                       ("2.4", "KEY ELEMENTS OF WORKPLACE SEXUAL HARASSMENT"), ("2.5", "EXAMPLES OF BEHAVIOURS AND SCENARIOS THAT CONSTITUTE SEXUAL HARASSMENT"),
                                                       ("2.6", "FORMS OF WORKPLACE SEXUAL HARASSMENT"), ("2.7", "SCENARIOS")]),
    ("3", "PREVENTION & PROHIBITION", [("3.1", "PREVENTIVE AUTHORITIES"), ("3.2", "WHO IS A DISTRICT OFFICER (DO)"), ("3.3", "RESPONSIBILITIES OF THE AFOREMENTIONED AUTHORITIES")]),
    ("4", "REDRESS", [("4.1", "WHO CAN COMPLAIN AND WHERE"), ("4.2", "WHAT SHOULD THE COMPLAINT CONTAIN"), ("4.3", "WHAT CAN AN EMPLOYEE/WORKER EXPECT"), ("4.4", "KEY RESPONSIBILITIES"),
                      ("4.5", "KNOWLEDGE, SKILLS, TRAINING"), ("4.6", "DO'S AND DON'TS FOR COMPLAINTS COMMITTEE"), ("4.7", "NON-NEGOTIABLES DURING THE INQUIRY PROCESS"),
                      ("4.8", "THE SEXUAL HARASSMENT COMPLAINT PROCESS"), ("4.9", "AT A GLANCE")]),
    ("5", "MONITORING", []),
    ("6", "GLOBAL NORMS AND GOOD PRACTICES", []),
]


def undouble(text):
    """Stylised running heads come out of the scan with every letter twice ('HHaannddbbooookk'): the doubled letters are read once."""
    pairs = len(text) // 2
    if pairs >= 6 and sum(1 for k in range(pairs) if text[2 * k] == text[2 * k + 1]) >= 0.8 * pairs:
        return text[::2]
    return text


def norm(t):
    return re.sub(r"[^a-z0-9]", "", t.lower())


def build_posh(texts, meta):
    import difflib
    used = []
    # the messages and the foreword (pages 2, 6-14): the Hindi lines are left out by the page filter (only English is kept)
    front_pages = [texts[1]] + texts[5:14]
    used.extend(front_pages)
    front_html, _ = B.layout_html(front_pages)
    nodes = [B.node("Chapter", None, "Messages, foreword and preface", front_html)]
    body_pages = texts[15:55]
    used.extend(body_pages)
    lines, where, _ = B.lines_of(body_pages)
    items = [(ind, undouble(txt), undouble(raw), w) for (ind, txt, raw), w in zip(lines, where)]
    # the place of every part: the first line, in order, that reads like the title of the part from the contents
    marks = []   # (line index, kind, number, title)
    pos = 0
    for sec_n, sec_t, parts in POSH_TOC:
        for number, title in [(sec_n, sec_t)] + parts:
            key = norm(title)[:36]
            found = None
            for k in range(pos, len(items)):
                txt = items[k][1].strip()
                t = norm(re.sub(r"^(?:SECTION\s*)?\d+(?:[.-]\d+)?\s*[:.]?\s*", "", txt, flags=re.I))
                n = min(len(t), len(key))
                if n >= 12 and (txt.isupper() or re.match(r"^(?:SECTION\s*)?\d+(?:[.-]\d+)?[.:]?\s", txt, flags=re.I) or number == sec_n) and difflib.SequenceMatcher(None, t[:n], key[:n]).ratio() >= 0.85:
                    found = k
                    break
            if found is None and number != sec_n:
                continue
            if found is not None:
                marks.append((found, "section" if number == sec_n else "part", number, title))
                pos = found + 1
    marks.sort()
    cuts = [m[0] for m in marks] + [len(items)]
    def html_of(a, b):
        part = [(i[0], i[1], i[2]) for i in items[a:b]]
        if not part:
            return ""
        units = P.to_units(part, [i[3] for i in items[a:b]], layout=True)
        return "".join(P.unit_html(u) for u in units)
    first = cuts[0]
    lead = html_of(0, first)
    cur_chapter = None
    for k, (idx, kind, number, title) in enumerate(marks):
        end = cuts[k + 1]
        if kind == "section":
            sec_title = next(t for n, t, _ in POSH_TOC if n == number)
            cur_chapter = B.node("Chapter", number, "SECTION " + number + ": " + title_case(sec_title), (lead if k == 0 else "") + html_of(idx + 1, end), None, [])
            nodes.append(cur_chapter)
        else:
            if cur_chapter is None:
                continue
            cur_chapter["children"].append(B.node("Section", number, title_case(title), html_of(idx + 1, end)))
    result = {"act": meta, "nodes": nodes, "book": True,
              "qa": {"structure": "book", "pages": len(texts), "notes": ["left out: page 1 (cover), page 4 (the contents: the tree is the contents), the Hindi pages and Hindi lines, the last page (cover)"]}}
    result["qa"]["coverage"] = P.coverage(used, {"nodes": nodes, "qa": {"toc_lines": []}})
    return result
