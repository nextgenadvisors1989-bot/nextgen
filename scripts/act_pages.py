"""The text of every page of an Act / Rules PDF, ready for the parser (scripts/act_parser_generic.py).

    pages = document_pages("x.pdf", name="x", cache_root="...", columns=False, scanned=False)
    pages.texts      list of str, one per page ("" for a page that is left out)
    pages.sources    list of "layer" | "ocr" | "skipped" per page
    pages.notes      what was done (pages read by OCR, pages left out because they are Hindi)

Rules:
  * the text layer is read with pdftotext -layout (Xpdf 4, the one that ships with Git for Windows); a document printed in two columns is read column by column;
  * ligature letters are written out ("ﬁ" -> "fi"), non-breaking spaces and soft hyphens are cleaned;
  * a page whose text layer is garbled (a bad OCR inside the PDF) or almost empty (a scan) is read again by the Windows OCR (scripts/ocr_windows.py) and the better of
    the two readings is kept (the one with more real English words, judged with a vocabulary built from the documents themselves, scripts/data/act-library/vocab.txt);
  * Gazette PDFs carry the Hindi version first and the English version after it: the pages of the Hindi version are left out (their text layer is not reliable and
    the English version is the same law); the English version is the longest run of pages that read as English.
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
for extra in (os.environ.get("ACT_LIBS"), os.environ.get("ACT_PYLIBS"), os.environ.get("ACT_PLUMBER")):
    if extra and extra not in sys.path:
        sys.path.insert(0, extra)

STOP = set("the of and to in shall be is for or by a an any as this that with from on which under are at it not such has have been may their his her its all than other where who if no".split())
LIG = {"\ufb00": "ff", "\ufb01": "fi", "\ufb02": "fl", "\ufb03": "ffi", "\ufb04": "ffl", "\ufb05": "st", "\ufb06": "st"}
VOCAB_FILE = HERE / "data" / "act-library" / "vocab.txt"
_VOCAB = None


def find_pdftotext():
    for candidate in (os.environ.get("PDFTOTEXT"), shutil.which("pdftotext"), r"C:\Program Files\Git\mingw64\bin\pdftotext.exe", "/usr/bin/pdftotext"):
        if candidate and os.path.exists(candidate):
            return candidate
    sys.exit("pdftotext was not found (set PDFTOTEXT)")


def normalize(text):
    for k, v in LIG.items():
        text = text.replace(k, v)
    text = text.replace("\u00a0", " ").replace("\u00ad", "").replace("\u200b", "").replace("\u200c", "").replace("\u200d", "").replace("\ufeff", "").replace("\t", "    ")
    text = text.replace("\r", "")
    # the bullets of a Symbol font come out as private-use characters: the common ones are the bullets they stand for, the rest is dropped
    for src, dst in (("", "•"), ("", "o"), ("", "▪"), ("", "➢"), ("", "✓"), ("", "❖"), ("", "-"), ("", "*"), ("", " ")):
        text = text.replace(src, dst)
    text = re.sub("[-]", "", text)
    return text


def vocab():
    global _VOCAB
    if _VOCAB is None:
        _VOCAB = set(VOCAB_FILE.read_text(encoding="utf-8").split()) if VOCAB_FILE.exists() else set()
    return _VOCAB


def words_of(text):
    return [w.lower() for w in re.findall(r"[A-Za-z]{3,}", text)]


def hits_of(text):
    """(number of words of three letters or more, how many of them are real English words)."""
    v = vocab()
    ws = words_of(text)
    return len(ws), sum(1 for w in ws if w in v)


def english_score(text):
    toks = re.findall(r"[A-Za-z]+", text)
    if len(toks) < 8:
        return None
    return sum(1 for x in toks if x.lower() in STOP) / len(toks)


def english_window(scores):
    """First and last index of the longest run that reads as English (a page with too few words does not count against it)."""
    best, cur, start, b0, b1 = 0, 0, 0, 0, -1
    for i, s in enumerate(scores):
        w = 0 if s is None else (1 if s > 0.12 else -2)
        if cur <= 0:
            cur, start = 0, i
        cur += w
        if cur > best:
            best, b0, b1 = cur, start, i
    return b0, b1


def english_start(scores):
    """Index of the first page of the English version in a scan that has the Hindi version in front of it: from there on most of the pages read as English, before it almost none do (0 when
    the document has no such Hindi front)."""
    n = len(scores)
    flags = [None if s is None else (1 if s > 0.3 else 0) for s in scores]
    prefix = [0]
    scored = [0]
    for f in flags:
        prefix.append(prefix[-1] + (1 if f == 1 else 0))
        scored.append(scored[-1] + (1 if f is not None else 0))
    for p in range(5, n):
        tail_scored = scored[n] - scored[p]
        head_scored = scored[p]
        if tail_scored < 5 or head_scored < 5:
            continue
        tail_good = (prefix[n] - prefix[p]) / tail_scored
        head_good = prefix[p] / head_scored
        if tail_good >= 0.6 and head_good < 0.2:
            return p
    return 0


def has_hindi(pages):
    total = sum(len(p) for p in pages) or 1
    dev = sum(1 for p in pages for ch in p if "\u0900" <= ch <= "\u097f")
    legacy = sum(len(re.findall(r"jftLV|Hkkx|vlk/kkj|REGD\. ?No\. ?D", p)) for p in pages)
    return dev / total > 0.02 or legacy > 0


def layer_pages(pdf_path, columns=False, mode="layout", table_cache=None):
    exe = find_pdftotext()

    def run(*extra):
        flags = ["-layout"] if mode == "layout" else []
        out = subprocess.run([exe, *flags, "-nodiag", "-enc", "UTF-8", "-eol", "unix", *extra, str(pdf_path), "-"], capture_output=True, check=True).stdout.decode("utf-8", "replace")
        return out.split("\f")

    if not columns:
        pages = run()
        if pages and not pages[-1].strip():
            pages.pop()
        pages = [normalize(p) for p in pages]
        if mode == "layout" and table_cache is not None and os.environ.get("ACT_PLUMBER"):
            # the ruled tables of the page, read from the lines the PDF draws (scripts/act_tables.py)
            import act_tables
            found = act_tables.read_tables(pdf_path, act_tables.candidate_pages(pages), table_cache)
            for page_no, tables in found.items():
                if tables:
                    composed = act_tables.compose_page(exe, pdf_path, page_no, tables, ["-layout"], normalize)
                    if composed:
                        pages[page_no - 1] = composed
        return pages
    from pypdf import PdfReader
    reader = PdfReader(str(pdf_path))
    out = []
    for i, page in enumerate(reader.pages, 1):
        half = float(page.mediabox.width) / 2
        parts = []
        for left, right in ((0, half), (half, 0)):
            raw = subprocess.run([exe, "-layout", "-nodiag", "-enc", "UTF-8", "-eol", "unix", "-f", str(i), "-l", str(i), "-marginl", str(int(left)), "-marginr", str(int(right)), "-margint", "30",
                                  str(pdf_path), "-"], capture_output=True, check=True).stdout.decode("utf-8", "replace")
            parts.append(raw.replace("\f", "").rstrip("\n"))
        out.append(normalize(parts[0] + "\n" + parts[1]))
    return out


class DocumentPages:
    def __init__(self, texts, sources, notes):
        self.texts, self.sources, self.notes = texts, sources, notes


def document_pages(pdf_path, name, cache_root, columns=False, scanned=False, mode="layout"):
    """ocr_text: optional list of page texts already read by the Windows OCR (a whole scanned document)."""
    from ocr_windows import ocr_pages

    cache_dir = os.path.join(cache_root, re.sub(r"[^A-Za-z0-9_.-]+", "_", name))
    if os.path.isdir(os.path.join(cache_root, name)):   # a folder named as the file (an earlier run of the plain scanner) is reused
        cache_dir = os.path.join(cache_root, name)
    layer = layer_pages(pdf_path, columns=columns, mode=mode, table_cache=os.path.join(cache_dir, "tables.json"))
    count = len(layer)
    notes = []
    texts, sources = list(layer), ["layer"] * count

    if scanned or sum(len(p.strip()) for p in layer) < 400 * count:
        got = ocr_pages(pdf_path, None, cache_dir)
        texts = [normalize(got.get(i + 1, "")) for i in range(count)]
        sources = ["ocr"] * count
        notes.append(f"all {count} pages read by OCR (scanned document)")
    # the English version: only when the document also carries Hindi
    keep = list(range(count))
    if has_hindi(texts):
        a, b = english_window([english_score(t) for t in texts])
        keep = list(range(a, b + 1))
        left_idx = [i for i in range(count) if i not in set(keep)]          # 0-based places of the pages that are left out
        left_out = [i + 1 for i in left_idx]                                 # their page numbers
        if left_out:
            notes.append(f"Hindi pages left out: {len(left_out)} ({left_out[0]}-{left_out[-1]})" if left_out == list(range(left_out[0], left_out[-1] + 1)) else f"Hindi pages left out: {left_out}")
        for i in left_idx:
            texts[i], sources[i] = "", "skipped"
    elif "ocr" in sources and not has_hindi(texts):
        start = english_start([english_score(t) for t in texts])
        if start:
            keep = list(range(start, count))
            notes.append(f"Hindi version left out: pages 1-{start} (the English version starts on page {start + 1})")
            for i in range(start):
                texts[i], sources[i] = "", "skipped"
    if "ocr" not in sources:
        # pages whose layer is garbled or nearly empty: read them again and keep the better reading
        candidates = []
        for i in keep:
            n, h = hits_of(texts[i])
            if n < 60 or (n >= 25 and h / max(n, 1) < 0.92):
                candidates.append(i + 1)
        if candidates:
            got = ocr_pages(pdf_path, candidates, cache_dir)
            used = []
            for p in candidates:
                alt = normalize(got.get(p, ""))
                na, ha = hits_of(texts[p - 1])
                nb, hb = hits_of(alt)
                if hb > ha * 1.15 + 10:
                    texts[p - 1], sources[p - 1] = alt, "ocr"
                    used.append(p)
            if used:
                notes.append(f"{len(used)} pages with a garbled text layer read by OCR: {used if len(used) <= 40 else str(used[:40]) + ' ...'}")
    # misreadings of the scanner's recogniser that are one edit away from a word the text-layer documents use all the time ('paynent', 'offcer', 'govemment')
    ocr_at = [i for i, s in enumerate(sources) if s == "ocr"]
    if ocr_at:
        import ocr_fix
        sample = []
        fixed, changed = ocr_fix.fix_pages([texts[i] for i in ocr_at], sample=sample)
        for i, t in zip(ocr_at, fixed):
            texts[i] = t
        if changed:
            notes.append(f"{changed} misread words corrected from the vocabulary of the documents that have a text layer (e.g. {'; '.join(sample[:6])})")
    return DocumentPages(texts, sources, notes)
