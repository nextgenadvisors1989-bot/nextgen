"""The section headings of a Parliament Act (the Labour Codes, the Motor Vehicles Amendment Act, the Sexual Harassment Act ...) are printed in the left margin, beside the first
line of the section. Text extraction mixes them with the body, so their place on the page is used instead: every chunk of text is read with its position (pypdf), the chunks in
the left margin are the headings, and a heading belongs to the section number that sits on the same row (the lines under it, as long as they are close, are its next lines).

    titles = margin_titles("code.pdf", pages=[3, 4, 5])      # {"6": "National Social Security Board and State Unorganised Workers' Board.", ...}
"""
import collections
import re
import sys

try:
    from pypdf import PdfReader
except ImportError:  # the folder named by ACT_PYLIBS is added by the caller
    PdfReader = None

CROSS_REFERENCE = re.compile(r"^\d+ of \d{4}")
NUMBER = re.compile(r"^\[?(\d{1,3}[A-Z]{0,2})\s?\.(?!\d)")


def page_chunks(page):
    chunks = []

    def visitor(text, cm, tm, font_dict, font_size):
        if text and text.strip():
            x = tm[4] * cm[0] + cm[4] if cm else tm[4]
            y = tm[5] * (cm[3] if cm else 1) + (cm[5] if cm else 0)
            chunks.append((round(y, 1), round(x, 1), text.strip(), font_size or 0))

    page.extract_text(visitor_text=visitor)
    return chunks


def rows_of(chunks, tolerance=2.6):
    rows = []
    for y, x, text, size in sorted(chunks, key=lambda c: (-c[0], c[1])):
        if rows and abs(rows[-1]["y"] - y) <= tolerance:
            rows[-1]["items"].append((x, text, size))
        else:
            rows.append({"y": y, "items": [(x, text, size)]})
    for r in rows:
        r["items"].sort()
    return rows


def margin_titles(pdf_path, pages):
    reader = PdfReader(str(pdf_path))
    titles = {}
    for pno in pages:
        rows = rows_of(page_chunks(reader.pages[pno - 1]))
        starts = [r["items"][0][0] for r in rows if sum(len(t) for _, t, _ in r["items"]) >= 25]
        if len(starts) < 5:
            continue
        # the margin of the body is the most common start of a line of text; headings start to the left of it
        counts = collections.Counter(round(x / 3) * 3 for x in starts)
        frequent = [x for x, n in counts.items() if n >= max(3, 0.12 * len(starts))]
        if not frequent:
            continue
        body_x = min(frequent)
        left_rows = []
        width = float(reader.pages[pno - 1].mediabox.width)
        for r in rows:
            frag = [(x, t) for x, t, s in r["items"] if x < body_x - 6 or (x >= width * 0.77 and not CROSS_REFERENCE.match(t) and len(t) > 2)]
            if frag and len(" ".join(t for _, t in frag)) <= 40:
                left_rows.append((r["y"], " ".join(t for _, t in frag)))
        def number_of(r):
            body = [(x, t) for x, t, s in r["items"] if x >= body_x - 6]
            if not body or body[0][0] > body_x + 40:
                return None
            joined = "".join(t for _, t in body[:6])
            m = NUMBER.match(joined)
            return m.group(1) if m else None

        for idx, r in enumerate(rows):
            label = number_of(r)
            if not label:
                continue
            next_y = next((rows[j]["y"] for j in range(idx + 1, len(rows)) if number_of(rows[j])), -1e9)
            # fragments that start on this row (or one row above) and go on downwards in a run
            chain, y_prev = [], None
            for y, frag in left_rows:
                if y > r["y"] + 14 or y < next_y + 1:
                    continue
                if not chain:
                    if y <= r["y"] + 14 and y >= r["y"] - 3:
                        chain.append(frag)
                        y_prev = y
                elif y_prev - y <= 19:
                    chain.append(frag)
                    y_prev = y
                else:
                    break
            if chain and label not in titles:
                titles[label] = " ".join(chain).strip()
    return titles


if __name__ == "__main__":
    out = margin_titles(sys.argv[1], [int(p) for p in sys.argv[2:]])
    for k, v in out.items():
        print(k, "|", v)
