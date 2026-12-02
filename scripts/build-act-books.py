"""Reads the client's books (scripts/act_library_catalog.py, the entries with book=...) into the JSON the Act builder imports (scripts/import-act-library.py), next to the
instruments read by scripts/build-act-library.py:

    python scripts/build-act-books.py <folder with the PDFs> [--only text] [--out scripts/data/act-library]

A book carries many instruments (a commentary with the Acts and the regulations of the States, a compilation of the pollution control laws ...): one Act of the Act builder with one
chapter for each instrument, in the order of the book, each chapter with the sections, rules and forms of the instrument (scripts/act_books.py). Pages that are not law (the
covers, the contents - the tree is the contents -, the library card, the advertisements) are listed in the JSON and left out.
Environment: ACT_OCR_CACHE, ACT_LIBS (pypdfium2), ACT_PYLIBS (pypdf), PDFTOTEXT.
"""
import gzip
import json
import os
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
for extra in (os.environ.get("ACT_LIBS"), os.environ.get("ACT_PYLIBS")):
    if extra and extra not in sys.path:
        sys.path.insert(0, extra)

import act_book_tu  # noqa: E402
import act_books as B  # noqa: E402
import act_library_catalog as catalog  # noqa: E402
import act_pages  # noqa: E402
import act_parser_generic as P  # noqa: E402


def slug(name):
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", name.lower())).strip("-")[:110]


def count(nodes):
    return sum(1 + count(n.get("children", [])) for n in nodes)


def short_name(name):
    s = re.sub(r"^The\s+", "", name)
    return re.sub(r",?\s*\d{4}\)?\s*$", "", s)[:100]


def meta_of(entry, subtitle):
    return {"act_name": entry["name"][:500], "short_name": short_name(entry["name"]), "subtitle": subtitle, "act_number": None, "act_year": entry["year"],
            "jurisdiction": "State" if entry["state"] else "Central", "state_name": entry["state"], "enactment_date": None, "effective_date": None,
            "summary": entry.get("note"), "status": "active", "kind": entry["kind"], "unit_name": "Section"}


def cover_of(pages, a, b):
    """Pages a..b (1-based, inclusive) as text."""
    return [pages.texts[i - 1] for i in range(a, b + 1)]


# ───────────────────────── the Trade Unions book ─────────────────────────

TU_PARTS = [
    # (first page, last page, number, title, unit)
    (165, 169, "2", "THE TRADE UNIONS (AMENDMENT) ACT, 2001", "Section"),
    (170, 179, "3", "CENTRAL TRADE UNION REGULATIONS, 1938", "Regulation"),
    (180, 205, "4", "THE A.P. TRADE UNION REGULATIONS, 1927 (as adapted by the State of Andhra Pradesh)", "Regulation"),
    (206, 232, "5", "BIHAR & ORISSA TRADE UNIONS REGULATIONS, 1928", "Regulation"),
    (233, 264, "6", "BOMBAY TRADE UNIONS REGULATIONS, 1927", "Regulation"),
    (265, 281, "7", "KARNATAKA TRADE UNIONS REGULATIONS, 1958", "Regulation"),
    (282, 293, "8", "KARNATAKA TRADE UNIONS ELECTION (MODEL) RULES, 1953", "Rule"),
    (294, 325, "9", "KERALA TRADE UNIONS REGULATIONS, 1958", "Regulation"),
    (326, 352, "10", "MADHYA PRADESH TRADE UNIONS REGULATIONS, 1961", "Regulation"),
    (353, 363, "11", "PUNJAB TRADE UNION REGULATIONS, 1927", "Regulation"),
    (364, 389, "12", "TAMIL NADU TRADE UNION REGULATIONS, 1927", "Regulation"),
    (390, 404, "13", "UTTAR PRADESH TRADE UNIONS REGULATIONS, 1927", "Regulation"),
    (405, 432, "14", "WEST BENGAL TRADE UNIONS RULES, 1998", "Rule"),
]


def section_titles_of(out_dir, file_name):
    path = Path(out_dir) / file_name
    if not path.exists():
        return []
    data = json.loads(gzip.decompress(path.read_bytes()))
    out = []

    def walk(nodes):
        for n in nodes:
            if n["kind"] == "Section" and n.get("number"):
                out.append((n["number"], n["title"]))
            walk(n.get("children") or [])

    walk(data["nodes"])
    return out


TU_SECTIONS = [("1", "Short title, extent and commencement"), ("2", "Definitions"), ("3", "Appointment of Registrars"), ("4", "Mode of registration"), ("5", "Application for registration"),
               ("6", "Provisions to be contained in the rules of a Trade Union"), ("7", "Power to call for further particulars and to require alteration of name"), ("8", "Registration"),
               ("9", "Certificate of registration"), ("9A", "Minimum requirement about membership of a Trade Union"), ("10", "Cancellation of registration"), ("11", "Appeal"),
               ("12", "Registered office"), ("13", "Incorporation of registered Trade Unions"), ("14", "Certain Acts not to apply to registered Trade Unions"),
               ("15", "Objects on which general funds may be spent"), ("16", "Constitution of a separate fund for political purposes"), ("17", "Criminal conspiracy in trade disputes"),
               ("18", "Immunity from civil suit in certain cases"), ("19", "Enforceability of agreement"), ("20", "Right to inspect books of Trade Union"),
               ("21", "Rights of minors to membership of Trade Unions"), ("21A", "Disqualifications of office-bearers of Trade Unions"),
               ("22", "Proportion of office-bearers to be connected with the industry"), ("23", "Change of name"), ("24", "Amalgamation of Trade Unions"),
               ("25", "Notice of change of name or amalgamation"), ("26", "Effects of change of name and of amalgamation"), ("27", "Dissolution"), ("28", "Returns"),
               ("29", "Power to make regulations"), ("30", "Publication of regulations"), ("31", "Failure to submit returns"), ("32", "Supplying false information regarding Trade Unions"),
               ("33", "Cognizance of offences")]


def build_tu(entry, folder, cache_root, out_dir):
    pdf = folder / entry["file"]
    pages = act_pages.document_pages(pdf, Path(entry["file"]).stem, cache_root, scanned=True)
    T = pages.texts
    total = len(T)
    nodes, notes, used = [], [], []

    def page(a, b):
        used.extend(T[a - 1:b])
        return T[a - 1:b]

    front = B.layout_html(page(3, 4)[0:2])[0]
    nodes.append(B.node("Chapter", None, "Title page, publisher's details, foreword and preface", front + B.layout_html(page(5, 10))[0]))
    cases_html = B.chunks_by_pages(page(25, 34), lambda part: B.layout_html(part, split_right=False))
    nodes.append(B.node("Chapter", None, "Table of Cases", None, None, [B.node("Section", None, "Table of Cases" + (f" (part {k})" if len(cases_html) > 1 else ""), body) for k, (_, _, body) in enumerate(cases_html, 1)]))
    titles = TU_SECTIONS
    act_nodes, counts = act_book_tu.build(page(35, 164), titles, first_page=35)
    nodes.append(B.node("Chapter", "1", "THE TRADE UNIONS ACT, 1926 [Act No. XVI of 1926] (as amended by Act No. 31 of 2001) with the commentary and the case law", None, None, act_nodes))
    notes.append(f"the Act with commentary: {counts['sections']} sections, {counts['notes']} notes, {counts['footnotes']} footnotes of pages")
    qa_parts = {}
    for a, b, number, title, unit in TU_PARTS:
        chapter, qa, _ = B.act_chapter(page(a, b), number, title, unit)
        nodes.append(chapter)
        qa_parts[title] = {"pages": f"{a}-{b}", "sections": qa.get("sections_found"), "schedules": qa.get("schedules_found")}
    index_html = B.chunks_by_pages(page(433, 439), lambda part: B.layout_html(part, split_right=False))
    nodes.append(B.node("Chapter", None, "Subject Index", None, None, [B.node("Section", None, "Subject Index" + (f" (part {k})" if len(index_html) > 1 else ""), body) for k, (_, _, body) in enumerate(index_html, 1)]))
    notes.append("left out: pages 1-2 (cover and advertisements), 11-24 (the contents: the tree is the contents), 440-442 (library card and advertisements)")
    result = {"act": meta_of(entry, "Arrangement of the book"), "nodes": nodes, "book": True,
              "qa": {"structure": "book", "pages": total, "parts": qa_parts, "notes": notes + pages.notes}}
    result["qa"]["coverage"] = P.coverage(used, {"nodes": nodes, "qa": {"toc_lines": []}})
    result["act"]["summary"] = (entry.get("note") or "") + " The text was read from a scanned copy by OCR, so a letter or a figure may be misread: check the wording and the tables against the original before relying on them."
    return result


# ───────────────────────── the driver ─────────────────────────

def build_pcls(entry, folder, cache_root, out_dir):
    import act_book_pcls
    pages = act_pages.document_pages(folder / entry["file"], Path(entry["file"]).stem, cache_root)
    return act_book_pcls.build(pages, meta_of(entry, "Arrangement of the book"))


def build_is14489(entry, folder, cache_root, out_dir):
    import act_book_misc
    pdf = folder / entry["file"]
    reading = act_pages.document_pages(pdf, Path(entry["file"]).stem, cache_root, mode="reading")
    layout = act_pages.document_pages(pdf, Path(entry["file"]).stem, cache_root, mode="layout")
    result = act_book_misc.build_is14489(reading.texts, layout.texts, meta_of(entry, "Arrangement of clauses"))
    result["qa"]["notes"] += reading.notes
    return result


def build_posh(entry, folder, cache_root, out_dir):
    import act_book_misc
    pages = act_pages.document_pages(folder / entry["file"], Path(entry["file"]).stem, cache_root)
    result = act_book_misc.build_posh(pages.texts, meta_of(entry, "Arrangement of the handbook"))
    result["qa"]["notes"] += pages.notes
    return result


BUILDERS = {"tu": build_tu, "pcls": build_pcls, "is14489": build_is14489, "posh": build_posh}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    only = sys.argv[sys.argv.index("--only") + 1].lower() if "--only" in sys.argv else None
    out_dir = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else HERE / "data" / "act-library"
    if not args:
        sys.exit(__doc__)
    folder = Path(args[0])
    cache_root = os.environ.get("ACT_OCR_CACHE") or os.path.join(tempfile.gettempdir(), "act-library-ocr")
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for e in catalog.E:
        if not e.get("book"):
            continue
        if only and only not in e["name"].lower() and only not in e["book"]:
            continue
        result = BUILDERS[e["book"]](e, folder, cache_root, out_dir)
        file_slug = slug(e["name"])
        (out_dir / f"{file_slug}.json.gz").write_bytes(gzip.compress(json.dumps(result, ensure_ascii=False).encode("utf-8")))
        cov = result["qa"]["coverage"]
        row = {"name": e["name"], "file": e["file"], "kind": e["kind"], "slug": file_slug, "status": "ok", "pages": result["qa"]["pages"], "structure": "book", "nodes": count(result["nodes"]),
               "sections": sum(1 for n in result["nodes"] for c in n.get("children", []) if c["kind"] == "Section"), "chapters": len(result["nodes"]), "letters_pct": cov["alpha_pct"],
               "numbers_pct": cov["num_pct"], "page_notes": result["qa"]["notes"], "top_missing": cov["top_missing"][:8]}
        rows.append(row)
        print(f"{e['name'][:70]:70s} pages {row['pages']:5d} chapters {row['chapters']:3d} nodes {row['nodes']:5d} letters {cov['alpha_pct']:7.3f}% numbers {cov['num_pct']:7.3f}%")
        for n in result["qa"]["notes"]:
            print("   -", n)
    path = out_dir / "report.json"
    previous = {r["name"]: r for r in json.loads(path.read_text(encoding="utf-8"))} if path.exists() else {}
    previous.update({r["name"]: r for r in rows})
    path.write_text(json.dumps(list(previous.values()), ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
