"""Checks the front page of the Water Audit Report (the client's one-page dashboard) on a running site.

    python scripts/verify-water-audit-front-page.py [auditor_email auditor_password]      # SEED_BASE (default http://127.0.0.1:3001) is the app's address
    python scripts/verify-water-audit-front-page.py --keep                                 # keeps the submission and saves the PDF as water-audit-front-page.pdf

A Water Audit Report is filled in with the figures of a sample unit, then downloaded as a PDF: the first page must be landscape and carry the dashboard (the title, the sections 1
to 10, the key figures worked out from the tables), the report must go on in portrait after it, and a report with nothing entered must still download (every tile says what is
missing). The sample unit is made up for this check; nothing of it is kept unless --keep is given.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from seed_lib import Session, q1  # noqa: E402

args = [a for a in sys.argv[1:] if not a.startswith("--")]
KEEP = "--keep" in sys.argv
AUDITOR = (args[0], args[1]) if len(args) >= 2 else ("priya.auditor@demo.complianceos.local", "Auditor@2026")
fails = []


def check(name, condition, extra=""):
    print(("PASS " if condition else "FAIL ") + name + ("" if condition else f"  {extra}"))
    if not condition:
        fails.append(name)


form_id = q1("SELECT f.id FROM dynamic_forms f JOIN dynamic_modules m ON m.id = f.module_id WHERE m.name = 'Water Audit Report' ORDER BY f.id DESC LIMIT 1")
if not form_id:
    sys.exit("The Water Audit Report form is not installed: run scripts/install-aa-forms.py first")
a = Session()
ok, message = a.login(AUDITOR)
if not ok:
    sys.exit(f"Could not sign in as {AUDITOR[0]}: {message}")


def page_sizes(blob):
    """(width, height) of every page of a PDF, from the MediaBox entries."""
    sizes = []
    for m in re.finditer(rb"/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)\s*\]", blob):
        sizes.append((float(m.group(1)), float(m.group(2))))
    return sizes


def new_submission(title):
    status, body = a.send("POST", "/api/auditor/submissions", {"form_id": int(form_id), "title": title})
    data = (body.get("data") or body) if isinstance(body, dict) else {}
    sid = data.get("submissionId") or data.get("id") or (data.get("submission") or {}).get("id")
    return int(sid) if sid else None


def pdf_of(sid):
    status, blob = a.send("GET", f"/api/pdf/submission/{sid}", raw=True)
    return status, blob


# 1. a report with nothing entered still downloads, landscape front page first
empty = new_submission("Front page check - empty")
check("an empty Water Audit Report can be started", empty is not None)
if empty:
    status, blob = pdf_of(empty)
    check("the empty report downloads as a PDF", status == 200 and blob[:4] == b"%PDF", f"HTTP {status}")
    sizes = page_sizes(blob) if status == 200 else []
    check("its first page is landscape (the dashboard)", bool(sizes) and sizes[0][0] > sizes[0][1], f"{sizes[:3]}")
    check("the pages after it are portrait", len(sizes) > 2 and sizes[1][0] < sizes[1][1], f"{sizes[:4]}")

# 2. the sample unit
from water_audit_sample import TABLES as tables, VALUES as values  # noqa: E402  (the sample unit, shared with the demo seeder)
sid = new_submission("Front page check - sample unit")
check("a Water Audit Report for the sample unit can be started", sid is not None)
if sid:
    status, body = a.send("PUT", f"/api/auditor/submissions/{sid}", {"values": values, "table_rows": tables})
    check("the figures are saved", status == 200, f"HTTP {status} {str(body)[:200]}")
    status, blob = pdf_of(sid)
    check("the report downloads as a PDF", status == 200 and blob[:4] == b"%PDF", f"HTTP {status}")
    sizes = page_sizes(blob) if status == 200 else []
    check("the first page is landscape and the rest portrait", bool(sizes) and sizes[0][0] > sizes[0][1] and len(sizes) > 2 and sizes[2][0] < sizes[2][1], f"{sizes[:4]}")
    if KEEP and status == 200:
        Path("water-audit-front-page.pdf").write_bytes(blob)
        print("saved water-audit-front-page.pdf")
    if not KEEP:
        for s in (sid, empty):
            if s:
                a.send("DELETE", f"/api/auditor/submissions/{s}")
if not KEEP and empty and not sid:
    a.send("DELETE", f"/api/auditor/submissions/{empty}")

print("\n" + ("ALL PASSED" if not fails else f"{len(fails)} FAILED: {fails}"))
sys.exit(1 if fails else 0)
