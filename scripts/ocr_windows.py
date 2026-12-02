"""OCR of PDF pages with the text recogniser that ships with Windows 10 / 11 (Windows.Media.Ocr, English), used for scanned documents and for pages whose own text
layer is garbled.

    from ocr_windows import ocr_pages
    texts = ocr_pages("scan.pdf", [1, 2, 5], cache_dir)      # {page number: text}

A page is drawn to a grey PNG about 2,500 px wide (pypdfium2), read by ocr_windows.ps1 (one TSV of word boxes per page: x, y, width, height, text) and rebuilt into
lines from the boxes: words on the same row are one line, a wide gap becomes several spaces, and the left margin gives the indent. Results are cached per page, so a run
that stops can be started again. pypdfium2 (Apache-2.0 / BSD) is looked for on sys.path and in the folder named by ACT_LIBS.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for extra in (os.environ.get("ACT_LIBS"),):
    if extra and extra not in sys.path:
        sys.path.insert(0, extra)

TARGET_WIDTH = 2500


def read_words(tsv_path):
    words = []
    if not os.path.exists(tsv_path):
        return words
    with open(tsv_path, encoding="utf-8") as handle:
        for row in handle:
            parts = row.rstrip("\n").split("\t", 4)
            if len(parts) == 5 and parts[4]:
                x, y, w, h = (int(v) for v in parts[:4])
                words.append((x, y, w, h, parts[4]))
    return words


def _rows(words):
    heights = sorted(w[3] for w in words)
    median_h = heights[len(heights) // 2] or 20
    rows = []
    for w in sorted(words, key=lambda w: (w[1] + w[3] / 2, w[0])):
        mid = w[1] + w[3] / 2
        for row in rows:
            if abs(row["mid"] - mid) <= median_h * 0.55:
                row["words"].append(w)
                row["mid"] = sum(v[1] + v[3] / 2 for v in row["words"]) / len(row["words"])
                break
        else:
            rows.append({"mid": mid, "words": [w]})
    return sorted(rows, key=lambda r: r["mid"])


def _line(items, margin, char_w):
    items = sorted(items, key=lambda w: w[0])
    line = " " * int(max(0, items[0][0] - margin) / char_w)
    cursor = None
    for w in items:
        if cursor is not None:
            gap = w[0] - cursor
            line += " " * (1 if gap < char_w * 3 else max(2, int(gap / char_w)))
        line += w[4]
        cursor = w[0] + w[2]
    return line.rstrip()


def gutter_of(words, page_width):
    """x of the gutter of a page printed in two columns (None when it is one column): a vertical strip, in the middle third, that almost no word touches."""
    if len(words) < 80:
        return None
    lo, hi = int(page_width * 0.3), int(page_width * 0.7)
    cover = [0] * (page_width + 2)
    for x, y, w, h, t in words:
        for k in range(max(0, x), min(page_width, x + w)):
            cover[k] += 1
    limit = max(2, int(0.03 * len(words) ** 0.5 * 3))
    best, start = None, None
    for k in range(lo, hi + 1):
        if cover[k] <= limit:
            start = k if start is None else start
        else:
            if start is not None and (best is None or k - start > best[1] - best[0]):
                best = (start, k)
            start = None
    if start is not None and (best is None or hi - start > best[1] - best[0]):
        best = (start, hi)
    if best is None or best[1] - best[0] < max(18, page_width * 0.012):
        return None
    g = (best[0] + best[1]) // 2
    left = sum(1 for w in words if w[0] + w[2] / 2 < g)
    if left < 0.25 * len(words) or left > 0.75 * len(words):
        return None
    return g


def page_text(tsv_path):
    """Lines of one page from its word boxes; a page in two columns is read column by column (a heading across both columns splits it into bands)."""
    words = read_words(tsv_path)
    if not words:
        return ""
    page_width = max(w[0] + w[2] for w in words)
    margin = min(w[0] for w in words)
    char_w = max(8.0, sum(w[2] / max(len(w[4]), 1) for w in words) / len(words))
    g = gutter_of(words, int(page_width))
    if g is None:
        return "\n".join(_line(r["words"], margin, char_w) for r in _rows(words)) + "\n"
    out, band_left, band_right = [], [], []
    margin_left = min(w[0] for w in words if w[0] < g)
    margin_right = min(w[0] for w in words if w[0] >= g)

    def flush():
        for r in _rows(band_left) if band_left else []:
            out.append(_line(r["words"], margin_left, char_w))
        for r in _rows(band_right) if band_right else []:
            out.append(_line(r["words"], margin_right, char_w))
        band_left.clear()
        band_right.clear()

    for r in _rows(words):
        ws = sorted(r["words"], key=lambda w: w[0])
        has_left = any(w[0] + w[2] / 2 < g for w in ws)
        has_right = any(w[0] + w[2] / 2 >= g for w in ws)
        # a heading across both columns: its words run over the gutter, with no gap there
        touches = any(w[0] < g - 3 and w[0] + w[2] > g + 3 for w in ws) or not any(a[0] + a[2] <= g and b[0] >= g for a, b in zip(ws, ws[1:]))
        if has_left and has_right and touches:
            flush()
            out.append(_line(ws, margin_left, char_w))
            continue
        for w in ws:
            (band_left if w[0] + w[2] / 2 < g else band_right).append(w)
    flush()
    return "\n".join(out) + "\n"


STOP = frozenset("the of and to in a is that for be by shall or as on this are with any it from at which not an has have was such under may his her their than if no all other been so who but its he they when into upon should".split())


def stop_share(text):
    """Share of the words that are common English words: about 0.3-0.5 for a page read the right way up, about 0 for a page read upside down."""
    words = [w.lower() for w in text.split() if w.isalpha() or w.replace(".", "").isalpha()]
    return ((sum(1 for w in words if w.strip(".,;:()") in STOP) / len(words)) if words else 0.0), len(words)


def fix_rotation(pdf, pages, cache_dir):
    """A scanned page that was fed upside down (or sideways) reads as nonsense. For every page that does, the page is turned by 180, 90 and 270 degrees, read again and
    the reading with the most English in it replaces the cached one (the turn is remembered in <page>.rot)."""
    todo = []
    for p in pages:
        tsv = os.path.join(cache_dir, f"{p:04d}.tsv")
        if not os.path.exists(tsv) or os.path.exists(os.path.join(cache_dir, f"{p:04d}.rot")):
            continue
        share, n = stop_share(page_text(tsv))
        if n >= 40 and share < 0.04:
            todo.append(p)
    for p in todo:
        page = pdf[p - 1]
        scale = TARGET_WIDTH / max(page.get_width(), 1)
        image = page.render(scale=scale).to_pil().convert("L")
        best = (stop_share(page_text(os.path.join(cache_dir, f"{p:04d}.tsv")))[0], 0, None)
        for angle in (180, 90, 270):
            work = os.path.join(cache_dir, f"rot{angle}")
            os.makedirs(work, exist_ok=True)
            for old in os.listdir(work):
                os.remove(os.path.join(work, old))
            image.rotate(angle, expand=True).save(os.path.join(work, f"{p:04d}.png"))
            subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.join(HERE, "ocr_windows.ps1"), "-Folder", work], check=True, stdout=subprocess.DEVNULL)
            tsv = os.path.join(work, f"{p:04d}.tsv")
            share = stop_share(page_text(tsv))[0]
            if share > best[0] * 3 and share >= 0.08:
                best = (share, angle, tsv)
        if best[2]:
            with open(best[2], encoding="utf-8") as src, open(os.path.join(cache_dir, f"{p:04d}.tsv"), "w", encoding="utf-8") as dst:
                dst.write(src.read())
        open(os.path.join(cache_dir, f"{p:04d}.rot"), "w").write(str(best[1]))
    for angle in (180, 90, 270):
        work = os.path.join(cache_dir, f"rot{angle}")
        if os.path.isdir(work):
            for old in os.listdir(work):
                os.remove(os.path.join(work, old))
            os.rmdir(work)


def ocr_pages(pdf_path, pages, cache_dir):
    """{page: text} for the given 1-based pages (all pages when `pages` is None)."""
    import pypdfium2 as pdfium

    os.makedirs(cache_dir, exist_ok=True)
    pdf = pdfium.PdfDocument(pdf_path)
    wanted = list(range(1, len(pdf) + 1)) if pages is None else sorted(set(pages))
    todo = [p for p in wanted if not os.path.exists(os.path.join(cache_dir, f"{p:04d}.tsv"))]
    for start in range(0, len(todo), 25):
        batch = todo[start:start + 25]
        for p in batch:
            page = pdf[p - 1]
            scale = TARGET_WIDTH / max(page.get_width(), 1)
            page.render(scale=scale).to_pil().convert("L").save(os.path.join(cache_dir, f"{p:04d}.png"))
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.join(HERE, "ocr_windows.ps1"), "-Folder", cache_dir],
                       check=True, stdout=subprocess.DEVNULL)
        for p in batch:
            png = os.path.join(cache_dir, f"{p:04d}.png")
            if os.path.exists(png):
                os.remove(png)
    fix_rotation(pdf, wanted, cache_dir)
    return {p: page_text(os.path.join(cache_dir, f"{p:04d}.tsv")) for p in wanted}
