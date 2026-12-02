"""Reads the client's PDFs (scripts/act_library_catalog.py) into JSON the Act builder imports (scripts/import-act-library.py).

    python scripts/build-act-library.py <folder with the PDFs> [--only text] [--out scripts/data/act-library] [--list] [--shard i/n]

For every instrument of the catalog: the pages are read (scripts/act_pages.py: text layer, OCR for scans and garbled pages, English version of a Gazette), parsed into
chapters, sections, sub sections and schedules (scripts/act_parser_generic.py), and checked: every word of the pages must be in the result ("coverage"). One gzip'ed JSON per
instrument goes to --out, and report.json lists what was found and what was not, so a document that did not read well is seen before anything is imported.
Environment: ACT_OCR_CACHE (where the OCR of a page is kept), ACT_LIBS (pypdfium2), ACT_PYLIBS (pypdf), PDFTOTEXT.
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

import act_library_catalog as catalog  # noqa: E402
import act_pages  # noqa: E402
import act_parser_generic as parser  # noqa: E402


def slug(name):
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", name.lower())).strip("-")[:110]


def short_name(name):
    s = re.sub(r"^The\s+", "", name)
    s = re.sub(r",?\s*\d{4}\)?\s*$", "", s)
    return s[:100]


def cut_pages(texts, sources, from_line=None, until=None):
    """Two instruments in one PDF: keep what comes from the first line that matches `from_line` and what comes before the first line that matches `until`."""
    texts, sources = list(texts), list(sources)
    nl = chr(10)

    def first(rx):
        pat = re.compile(rx)
        for pi, text in enumerate(texts):
            for li, line in enumerate(text.split(nl)):
                if pat.search(line):
                    return pi, li
        return None

    if from_line:
        at = first(from_line)
        if at:
            pi, li = at
            texts = [nl.join(texts[pi].split(nl)[li:])] + texts[pi + 1:]
            sources = sources[pi:]
    if until:
        at = first(until)
        if at:
            pi, li = at
            head = nl.join(texts[pi].split(nl)[:li])
            texts = texts[:pi] + ([head] if head.strip() else [])
            sources = sources[:len(texts)]
    return texts, sources


def count(nodes):
    return sum(1 + count(n.get("children", [])) for n in nodes)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    only = None
    out_dir = HERE / "data" / "act-library"
    if "--only" in sys.argv:
        only = sys.argv[sys.argv.index("--only") + 1].lower()
    if "--out" in sys.argv:
        out_dir = Path(sys.argv[sys.argv.index("--out") + 1])
    folder = Path(args[0]) if args else None
    if "--list" in sys.argv:
        for e in catalog.E:
            print(f"{e['kind']:11s} {e['year'] or '----'} {e['name']}")
        return
    if folder is None:
        sys.exit(__doc__)
    cache_root = os.environ.get("ACT_OCR_CACHE") or os.path.join(tempfile.gettempdir(), "act-library-ocr")
    out_dir.mkdir(parents=True, exist_ok=True)
    pages_cache = {}
    report = []
    shard = [int(x) for x in sys.argv[sys.argv.index("--shard") + 1].split("/")] if "--shard" in sys.argv else None    # --shard 2/6: every sixth instrument from the third (several runs at once)
    for index, e in enumerate(catalog.E):
        if shard and index % shard[1] != shard[0]:
            continue
        if only and only not in e["name"].lower() and only not in e["file"].lower():
            continue
        file_slug = slug(e["name"]) + (f"-{e['pages']}" if e.get("pages") and False else "")
        row = {"name": e["name"], "file": e["file"], "kind": e["kind"], "slug": file_slug}
        if e.get("book"):
            continue          # a book: scripts/build-act-books.py
        if e.get("dup_of"):
            row["status"] = f"skipped: the same instrument is in {e['dup_of']}"
            report.append(row)
            print(f"-- {e['name']}: {row['status']}")
            continue
        meta = {"act_name": e["name"][:500], "short_name": short_name(e["name"]), "subtitle": {"Act": "Arrangement of Sections", "Code": "Arrangement of Sections", "Bill": "Arrangement of Clauses"}.get(e["kind"], "Arrangement of Rules"),
                "act_number": None, "act_year": e["year"], "jurisdiction": "State" if e["state"] else "Central", "state_name": e["state"], "enactment_date": None, "effective_date": None,
                "summary": e.get("note"), "status": "active", "kind": e["kind"],
                "unit_name": {"Rules": "Rule", "Regulations": "Regulation"}.get(e["kind"], "Section")}
        if e.get("reference"):
            out = {"act": meta, "nodes": [], "reference": True, "qa": {"structure": "reference document only", "note": e.get("note")}}
            (out_dir / f"{file_slug}.json.gz").write_bytes(gzip.compress(json.dumps(out, ensure_ascii=False).encode("utf-8")))
            row["status"] = "reference only"
            report.append(row)
            print(f"-- {e['name']}: reference only")
            continue
        pdf = folder / e["file"]
        if not pdf.exists():
            row["status"] = "file not found"
            report.append(row)
            print(f"!! {e['name']}: file not found")
            continue
        def read(mode):
            key = (e["file"], bool(e.get("columns")), bool(e.get("scanned")), mode)
            if key not in pages_cache:
                pages_cache[key] = act_pages.document_pages(pdf, Path(e["file"]).stem, cache_root, columns=bool(e.get("columns")), scanned=bool(e.get("scanned")), mode=mode)
            pg = pages_cache[key]
            texts = list(pg.texts)
            sources = list(pg.sources)
            notes = list(pg.notes)
            lo = 0
            if e.get("pages"):
                a, b = (int(x) for x in e["pages"].split("-"))
                texts, sources, lo = texts[a - 1:b], sources[a - 1:b], a - 1
                notes.append(f"pages {a}-{b} of the PDF")
            if e.get("from_line") or e.get("until"):
                texts, sources = cut_pages(texts, sources, e.get("from_line"), e.get("until"))
                notes.append("only the part of the PDF " + (f"from the line '{e['from_line'][:40]}'" if e.get("from_line") else f"up to the line '{e['until'][:40]}'"))
            res = parser.parse_document(texts, meta, notes)
            if res["qa"].get("margin_headings"):
                # a Parliament Act: the section headings are printed in the margin; their place on the page tells which section each belongs to
                import act_margin
                wanted = [lo + i + 1 for i, src in enumerate(sources) if src != "skipped"]
                side = act_margin.margin_titles(pdf, wanted)
                res = parser.parse_document(texts, meta, notes + [f"{len(side)} margin headings placed by their position on the page"], side_titles=side)
            return pg, texts, sources, notes, res

        pages, texts, sources, notes, result = read("layout")
        qa = result["qa"]
        expected = qa["toc_entries"]
        tried_reading = False
        weak = (expected >= 8 and qa["sections_found"] < 0.85 * expected) or (qa["structure"].startswith("none") and len(texts) >= 8 and e["kind"] in ("Act", "Code", "Bill"))
        if weak and not e.get("scanned"):
            tried_reading = True
            pages_r, texts_r, sources_r, notes_r, result_r = read("reading")
            qr = result_r["qa"]
            expected = max(expected, qr["toc_entries"])
            score = lambda q: (q["sections_found"] / expected) if expected >= 8 else q["sections_found"]
            if score(qr) > score(qa) * 1.1 and parser.coverage(texts_r, result_r)["alpha_pct"] >= 98.0:
                pages, texts, sources, notes, result = pages_r, texts_r, sources_r, notes_r, result_r
                qa = result["qa"]
                notes.append("read in reading order (the Act prints its section headings in the margin)")
        cov = parser.coverage(texts, result)
        qa["coverage"] = cov
        qa["weak_pages"] = parser.weak_pages(texts, result, first_page=(int(e["pages"].split("-")[0]) if e.get("pages") else 1))
        extra = []
        if any(str(n).startswith("Hindi") for n in notes):
            extra.append("This is the English version of the Gazette notification; the Hindi version printed with it is not included.")
        ocr_count = sources.count("ocr")
        if ocr_count and (e.get("scanned") or ocr_count == len([x for x in sources if x != "skipped"])):
            extra.append("The text was read from a scanned copy by OCR, so a letter or a figure may be misread: check the wording and the tables against the original before relying on them.")
        elif ocr_count:
            extra.append(f"{ocr_count} pages of the PDF have a damaged text layer and were read by OCR: check them against the original.")
        if e.get("status") == "draft":
            extra.insert(0, "This is a draft (a bill or a draft notification) and not yet law in force; it is shown here because the client asked for it.")
        if extra:
            result["act"]["summary"] = " ".join([x for x in [e.get("note"), *extra] if x])[:4000]
        qa["toc_expected"] = expected
        qa["page_sources"] = {s: sources.count(s) for s in ("layer", "ocr", "skipped")}
        (out_dir / f"{file_slug}.json.gz").write_bytes(gzip.compress(json.dumps(result, ensure_ascii=False).encode("utf-8")))
        row.update({"status": "ok", "pages": len(texts), "structure": qa["structure"], "sections": qa["sections_found"], "chapters": qa["chapters_found"], "schedules": qa["schedules_found"],
                    "subsections": qa["subsections"], "nodes": count(result["nodes"]), "letters_pct": cov["alpha_pct"], "numbers_pct": cov["num_pct"], "notes": qa["notes_total"],
                    "unmarked_notes": qa["notes_unmarked"], "without_text": len(qa["sections_without_text"]), "toc_expected": qa.get("toc_expected"), "tried_reading": tried_reading, "page_sources": qa["page_sources"], "page_notes": notes,
                    "top_missing": cov["top_missing"][:8], "weak_pages": qa["weak_pages"][:60], "weak_page_count": len(qa["weak_pages"])})
        report.append(row)
        print(f"{e['name'][:70]:70s} pages {len(texts):4d} sections {qa['sections_found']:4d} ch {qa['chapters_found']:3d} sch {qa['schedules_found']:3d} sub {qa['subsections']:4d} "
              f"letters {cov['alpha_pct']:7.3f}% numbers {cov['num_pct']:7.3f}% {qa['structure'][:12]}")
    path = out_dir / "report.json"
    if only and path.exists():   # a run for one document keeps the rows of the others
        previous = {r["name"]: r for r in json.loads(path.read_text(encoding="utf-8"))}
        previous.update({r["name"]: r for r in report})
        report = list(previous.values())
    path.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
