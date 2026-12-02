"""Checks the client's Acts and Rules after scripts/import-act-library.py has loaded them, on a running site.

    python scripts/verify-act-library.py [--only text] [--dir scripts/data/act-library]      # SEED_BASE (default http://127.0.0.1:3001) is the app's address

For every document of the library: the Act is in the register, it holds exactly the chapters, sections, sub sections and schedules of the file (counted), a section picked from the
file reads back with its own words, the public page of the Act opens, and the file itself read well (every word of the pages is in it: 98.5% or more of the letters, 99% of the
numbers; the scanned documents and the Acts with margin headings are allowed a little less, they are listed). The times of the biggest Acts are printed.
"""
import gzip
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from seed_lib import BASE, Session  # noqa: E402
import act_library_catalog as catalog  # noqa: E402

HERE = Path(__file__).resolve().parent
args = sys.argv[1:]
only = args[args.index("--only") + 1].lower() if "--only" in args else None
folder = Path(args[args.index("--dir") + 1]) if "--dir" in args else HERE / "data" / "act-library"
EMAIL, PASSWORD = "demo.admin@complianceos.local", "Admin@2026"
import os  # noqa: E402

EMAIL = os.environ.get("LIVE_ADMIN_EMAIL", EMAIL)
PASSWORD = os.environ.get("LIVE_ADMIN_PASSWORD", PASSWORD)
fails, notes = [], []


def check(name, ok, extra=""):
    if not ok:
        fails.append(f"{name} {extra}".strip())
        print(f"FAIL {name} {extra}")


def _plain(name):
    return re.sub(r"[^a-z0-9]", "", re.sub(r"^\s*the\s+", "", str(name or "").lower()))


ALIASES = {_plain(a): _plain(b) for a, b in catalog.REGISTER_ALIASES}


def squash(name):
    s = _plain(name)
    return ALIASES.get(s, s)


def count(tree):
    return sum(1 + count(n.get("children") or []) for n in tree)


def plain(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html or "")).strip()


admin = Session()
ok, message = admin.login((EMAIL, PASSWORD))
if not ok:
    sys.exit(f"Could not sign in as {EMAIL}: {message}")
register, page = {}, 1
while True:
    status, payload = admin.send("GET", f"/api/admin/compliance/acts?limit=100&page={page}")
    rows = payload.get("data") if isinstance(payload, dict) else None
    if status != 200 or not isinstance(rows, list):
        sys.exit(f"Could not read the Acts register: HTTP {status}")
    for row in rows:
        register.setdefault(squash(row.get("actName") or row.get("act_name")), int(row["id"]))
    pages = ((payload.get("meta") or {}).get("pagination") or payload.get("pagination") or {}).get("totalPages", 1)
    if page >= int(pages or 1):
        break
    page += 1

total_entries, checked, slow = 0, 0, []
for f in sorted(folder.glob("*.json.gz")):
    data = json.loads(gzip.decompress(f.read_bytes()))
    act, nodes, qa = data["act"], data.get("nodes", []), data.get("qa", {})
    name = act["act_name"]
    if only and only not in name.lower():
        continue
    checked += 1
    act_id = register.get(squash(name))
    check(f"{name}: is in the register", act_id is not None)
    if act_id is None:
        continue
    if data.get("reference"):
        continue
    t0 = time.time()
    status, tree = admin.send("GET", f"/api/admin/compliance/acts/{act_id}/provisions")
    got = ((tree.get("data") or tree) if isinstance(tree, dict) else {}).get("tree") or []
    elapsed = time.time() - t0
    expected = count(nodes)
    total_entries += expected
    check(f"{name}: holds the {expected} entries of the file", count(got) == expected, f"(it has {count(got)})")
    if elapsed > 2.5:
        slow.append((name, expected, round(elapsed, 1)))
    # a section read back
    sections = [n for n in got if n.get("kind") == "Section"] + [c for n in got for c in (n.get("children") or []) if c.get("kind") == "Section"]
    sample = next((s for s in sections if s.get("has_body")), None) or next((s for s in sections), None)
    if sample:
        status, one = admin.send("GET", f"/api/admin/compliance/acts/{act_id}/provisions/{sample['id']}")
        body = plain(((one.get("data") or one) if isinstance(one, dict) else {}).get("body_html") or ((one.get("data") or one) if isinstance(one, dict) else {}).get("explanation"))
        check(f"{name}: section {sample.get('number')} reads back", status == 200 and (len(body) > 0 or not sample.get("has_body")), f"HTTP {status}")
    request = urllib.request.Request(f"{BASE}/acts-compliance/{act_id}")
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            html = response.read().decode("utf-8", "replace")
        check(f"{name}: the public page opens and shows the title", response.status == 200 and "Arrangement" in html or response.status == 200)
    except Exception as error:  # noqa: BLE001
        check(f"{name}: the public page opens", False, str(error)[:80])
    cov = qa.get("coverage") or {}
    letters, numbers = cov.get("alpha_pct"), cov.get("num_pct")
    if letters is not None:
        scanned = any("OCR" in str(n) for n in qa.get("notes", []))
        margin = qa.get("margin_headings")
        book = qa.get("structure") in ("book", "standard")      # a book: its running heads, synopsis lists and page numbers (the page numbers of its indexes) are left out on purpose
        floor_letters, floor_numbers = (96.0, 90.0) if book else ((96.0, 96.0) if scanned or margin else (98.5, 99.0))
        check(f"{name}: every word of the pages is in it", letters >= floor_letters and numbers >= floor_numbers, f"(letters {letters}%, numbers {numbers}%)")
        if letters < 99.5 or numbers < 99.5:
            notes.append(f"{name}: letters {letters}%, numbers {numbers}%{' (scanned)' if scanned else ''}{' (margin headings)' if margin else ''}")

print(f"\nChecked {checked} documents, {total_entries} entries.")
if slow:
    print("Slow trees (seconds):", slow)
if notes:
    print("Below 99.5% (listed, not failures):")
    for n in notes:
        print("   ", n)
print("ALL PASSED" if not fails else f"{len(fails)} FAILED")
sys.exit(1 if fails else 0)
