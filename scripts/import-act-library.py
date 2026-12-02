"""Loads the client's Acts, Rules, Regulations, Codes and notifications (scripts/data/act-library/*.json.gz, made by scripts/build-act-library.py) into the Act builder through the
site's own admin API: the Act in the register (found by its name, else added), then its chapters, sections, sub sections, schedules, texts and amendment notes.

    python scripts/import-act-library.py                         # local demo administrator, http://127.0.0.1:3001
    LIVE_ADMIN_EMAIL=... LIVE_ADMIN_PASSWORD=... python3 scripts/import-act-library.py
    python scripts/import-act-library.py --only "minimum wages"  # the instruments whose name contains the text
    python scripts/import-act-library.py --dry-run               # what would be done
    python scripts/import-act-library.py --replace               # first removes what an Act already has (only when nothing in CAPAR points at it)
    python scripts/import-act-library.py --pdf-dir "<folder with the client's PDFs>"   # also stores each Act's original PDF (the Act page then has an "Original PDF" button)
    python scripts/import-act-library.py --pdf-dir "<folder>" --pdfs-only                # only the PDFs (a file that is already there with the same size is not sent again)

Safe to run again: an Act that already has chapters or sections is left alone. The register is matched on the name without "The", capitals, spaces and punctuation, so
"The Minimum Wages Act, 1948" is the register's "Minimum Wages Act, 1948". A chapter goes in as one request when it is small and, when it is big, as the chapter first and its
sections in batches, so no request is larger than about 400 KB.
"""
import gzip
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from seed_lib import Session  # noqa: E402

HERE = Path(__file__).resolve().parent
EMAIL = os.environ.get("LIVE_ADMIN_EMAIL", "demo.admin@complianceos.local")
PASSWORD = os.environ.get("LIVE_ADMIN_PASSWORD", "Admin@2026")
BATCH_BYTES = 400_000
import act_library_catalog as catalog  # noqa: E402

ACT_FIELDS = ("act_name", "short_name", "subtitle", "act_number", "act_year", "jurisdiction", "state_name", "ministry", "enactment_date", "effective_date", "summary", "status")


def _plain(name):
    return re.sub(r"[^a-z0-9]", "", re.sub(r"^\s*the\s+", "", str(name or "").lower()))


ALIASES = {_plain(a): _plain(b) for a, b in catalog.REGISTER_ALIASES}   # the library's name -> the name the register already has


def squash(name):
    s = _plain(name)
    return ALIASES.get(s, s)


def count(tree):
    return sum(1 + count(n.get("children", [])) for n in tree)


def size(node):
    return len(json.dumps(node, ensure_ascii=False))


def fill_blank_details(admin, act_id, act):
    """An Act that is already in the register keeps everything it has; its summary and sub title are filled only where they are empty."""
    detail = admin.call("GET", f"/api/admin/compliance/acts/{act_id}", what="read the Act") or {}
    current = (detail.get("data") or detail).get("act") or (detail.get("data") or detail)
    pick = lambda *keys: next((current.get(k) for k in keys if current.get(k) not in (None, "")), None)  # noqa: E731
    wanted = {"summary": act.get("summary"), "subtitle": act.get("subtitle")}
    if not any(wanted[k] and not pick(k) for k in wanted):
        return
    body = {
        "act_name": pick("act_name", "actName"), "short_name": pick("short_name", "shortName") or act.get("short_name"), "subtitle": pick("subtitle") or act.get("subtitle"),
        "act_number": pick("act_number", "actNumber"), "act_year": pick("act_year", "actYear") or act.get("act_year"), "jurisdiction": pick("jurisdiction") or act.get("jurisdiction") or "Central",
        "state_name": pick("state_name", "stateName"), "ministry": pick("ministry"), "department": pick("department"),
        "enactment_date": (str(pick("enactment_date", "enactmentDate") or "")[:10]) or None, "effective_date": (str(pick("effective_date", "effectiveDate") or "")[:10]) or None,
        "last_amended_date": (str(pick("last_amended_date", "lastAmendedDate") or "")[:10]) or None,
        "applicability_criteria": pick("applicability_criteria", "applicabilityCriteria"), "industry_applicability": pick("industry_applicability", "industryApplicability"),
        "employee_threshold": pick("employee_threshold", "employeeThreshold"), "summary": pick("summary") or act.get("summary"),
        "official_source_url": pick("official_source_url", "officialSourceUrl"), "status": pick("status") or "active",
    }
    if admin.call("PUT", f"/api/admin/compliance/acts/{act_id}", body, what="update the Act") is not None:
        print("   = summary / sub title filled where they were empty")


PIECE = 3 * 1024 * 1024


def upload_pdf(admin, act_id, path):
    """Sends the original PDF of an Act in pieces of 3 MB (no proxy refuses a piece); a PDF already stored with the same size is not sent again."""
    if not path.exists():
        print(f"   ! the original PDF {path.name} is not in the folder")
        return False
    size = path.stat().st_size
    status, info = admin.send("GET", f"/api/admin/compliance/acts/{act_id}/source-pdf")
    stored = ((info.get("data") or info) if isinstance(info, dict) else {}).get("size_bytes")
    if status == 200 and stored == size:
        print(f"   = original PDF already stored ({size / 1048576:.1f} MB)")
        return True
    offset = 0
    with open(path, "rb") as handle:
        while True:
            chunk = handle.read(PIECE)
            if not chunk:
                break
            status, reply = admin.send("PUT", f"/api/admin/compliance/acts/{act_id}/source-pdf?offset={offset}&total={size}", chunk, content_type="application/pdf")
            if status not in (200, 201):
                print(f"   ! original PDF: HTTP {status} {reply.get('message') if isinstance(reply, dict) else reply}")
                return False
            offset += len(chunk)
    print(f"   + original PDF stored ({size / 1048576:.1f} MB)")
    return True


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    only = sys.argv[sys.argv.index("--only") + 1].lower() if "--only" in sys.argv else None
    folder = Path(sys.argv[sys.argv.index("--dir") + 1]) if "--dir" in sys.argv else HERE / "data" / "act-library"
    replace, dry = "--replace" in sys.argv, "--dry-run" in sys.argv
    pdf_dir = Path(sys.argv[sys.argv.index("--pdf-dir") + 1]) if "--pdf-dir" in sys.argv else None
    pdfs_only = "--pdfs-only" in sys.argv
    report_file = folder / "report.json"
    file_of = {r["name"]: r.get("file") for r in json.loads(report_file.read_text(encoding="utf-8"))} if report_file.exists() else {}
    files = sorted(folder.glob("*.json.gz"))
    admin = Session()
    ok, message = admin.login((EMAIL, PASSWORD))
    if not ok:
        sys.exit(f"Could not sign in as {EMAIL}: {message}")

    register = {}
    page = 1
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
    print(f"{len(register)} Acts in the register; {len(files)} documents in the library")

    totals = {"added": 0, "loaded": 0, "kept": 0, "reference": 0, "entries": 0}
    for f in files:
        data = json.loads(gzip.decompress(f.read_bytes()))
        act, nodes = data["act"], data.get("nodes", [])
        if only and only not in act["act_name"].lower():
            continue
        name = act["act_name"]
        entries = count(nodes)
        act_id = register.get(squash(name))
        print(f"{name[:90]}: {len(nodes)} chapters / schedules, {entries} entries" + ("  [reference only]" if data.get("reference") else ""))
        if dry:
            print(f"   would {'use register entry ' + str(act_id) if act_id else 'add to the register'}")
            continue
        if act_id is None:
            body = {k: v for k, v in act.items() if k in ACT_FIELDS and v is not None}
            body.update({"show_on_public": True})
            created = admin.call("POST", "/api/admin/compliance/acts", body, what="add the Act")
            if created is None:
                print("   ! could not add the Act, skipped")
                continue
            act_id = int((created.get("data") or created).get("actId"))
            register[squash(name)] = act_id
            totals["added"] += 1
            print(f"   + added to the register (id {act_id})")
        else:
            print(f"   = in the register (id {act_id})")
            fill_blank_details(admin, act_id, act)
        if pdf_dir and file_of.get(name):
            upload_pdf(admin, act_id, pdf_dir / file_of[name])
        if pdfs_only:
            continue
        if data.get("reference"):
            totals["reference"] += 1
            continue
        status, tree = admin.send("GET", f"/api/admin/compliance/acts/{act_id}/provisions")
        existing = ((tree.get("data") or tree) if isinstance(tree, dict) else {}).get("tree") or []
        if existing and not replace:
            print(f"   ! already has {len(existing)} chapters / sections; left as it is (use --replace to start again)")
            totals["kept"] += 1
            continue
        removed_all = True
        for node in existing:
            if admin.call("DELETE", f"/api/admin/compliance/acts/{act_id}/provisions/{node['id']}", what=f"remove {node.get('title')}") is None:
                removed_all = False
                break
        if not removed_all:
            print("   ! could not remove the earlier text; left as it is")
            continue
        created_n = 0
        failed = False
        for node in nodes:
            if size(node) <= BATCH_BYTES:
                result = admin.call("POST", f"/api/admin/compliance/acts/{act_id}/provisions/bulk", {"nodes": [node]}, what=f"{node['kind']} {node.get('number') or ''}")
                if result is None:
                    failed = True
                    break
                created_n += (result.get("data") or result).get("created", 0)
                continue
            head = {k: v for k, v in node.items() if k != "children"}
            result = admin.call("POST", f"/api/admin/compliance/acts/{act_id}/provisions/bulk", {"nodes": [head]}, what=f"{node['kind']} {node.get('number') or ''}")
            if result is None:
                failed = True
                break
            data_r = result.get("data") or result
            parent_id = int(data_r["ids"][0])
            created_n += data_r.get("created", 0)
            batch, bytes_ = [], 0
            for child in node.get("children", []) + [None]:
                if child is not None and bytes_ + size(child) <= BATCH_BYTES:
                    batch.append(child)
                    bytes_ += size(child)
                    continue
                if batch:
                    result = admin.call("POST", f"/api/admin/compliance/acts/{act_id}/provisions/bulk", {"parent_id": parent_id, "nodes": batch}, what=f"sections of {node.get('number') or node['title'][:30]}")
                    if result is None:
                        failed = True
                        break
                    created_n += (result.get("data") or result).get("created", 0)
                batch, bytes_ = ([child], size(child)) if child is not None else ([], 0)
            if failed:
                break
        if failed:
            print(f"   ! stopped part way ({created_n} entries are in); run again with --replace")
            continue
        totals["loaded"] += 1
        totals["entries"] += created_n
        print(f"   + {created_n} entries loaded (expected {entries})")
        if created_n != entries:
            print("   ! the number of entries differs from the file")
    print(f"Done: {totals['added']} added to the register, {totals['loaded']} loaded ({totals['entries']} entries), {totals['kept']} left as they were, {totals['reference']} reference only.")


if __name__ == "__main__":
    main()
