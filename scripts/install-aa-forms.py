"""Installs the Audit and Assessment forms built from the client's sample files (2026-11-05) through the site's own API, and links each
Audit and Assessment entry to its forms. The client's own headings for the files are the four jobs of the environmental auditor, so they all sit
under "Environmental Audit and Statement":

    Environmental Audit Report            the two environmental audit reports integrated into one form
    Risk Engineering Compliance Report    "Risk Engineering"
    ETP Functionality Assessment          the functionality form and the H&M ETP Assessment Document List
    Environmental Aspects and Impacts Register   "Environmental Risk Impact Register" (SR - Form 001)

(the same forms stay under Fire Safety, Risk Assessment and ETP Design and Functionality, where they were first linked).

Links are added to the ones an entry already has (the existing forms stay); change them any time from Audit and Assessment (admin).
Safe to run again: a form that already has its structure is left alone, and a form somebody has already filled in is never rebuilt.
Migration 050 empties the three older, shorter versions (ETP document list, aspects register, risk engineering report) when nobody has used them,
so run `npm run db:migrate` first; this script then writes the complete structure.

    LIVE_ADMIN_EMAIL='you@company.com' LIVE_ADMIN_PASSWORD='...' python3 scripts/install-aa-forms.py

Without those two variables the local demo administrator is used. SEED_BASE (default http://127.0.0.1:3001) is the app's address.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from seed_lib import Session  # noqa: E402  (standard library only)
from forms_catalogue import AUDITOR_TYPES  # noqa: E402
from forms_catalogue_aa_environment import AA_ENV_CATALOGUE  # noqa: E402
from forms_catalogue_aa_studies import AA_STUDIES_CATALOGUE  # noqa: E402
from forms_catalogue_aa_site import AA_SITE_CATALOGUE  # noqa: E402
from forms_catalogue_aa_batch3 import AA_BATCH3_CATALOGUE  # noqa: E402
from forms_catalogue_aa_etp import AA_ETP_CATALOGUE  # noqa: E402
from forms_catalogue_aa_general import AA_GENERAL_CATALOGUE  # noqa: E402
from forms_catalogue_aa_carbon import AA_CARBON_CATALOGUE  # noqa: E402
from forms_catalogue_aa_wastes import AA_WASTE_CATALOGUE  # noqa: E402

EMAIL = os.environ.get("LIVE_ADMIN_EMAIL", "demo.admin@complianceos.local")
PASSWORD = os.environ.get("LIVE_ADMIN_PASSWORD", "Admin@2026")

# Audit and Assessment entry (name starts with) -> the forms (module names) it should open
LINKS = {
    "ETP Design and Functionality Assessment": ["ETP Assessment Document List", "ETP Treatment Level Assessment"],
    "Risk Assessment (Safety and Environment)": ["Environmental Aspects and Impacts Register"],
    "Fire Safety Audit": ["Fire Safety Audit Report", "Risk Engineering Compliance Report"],
    "Safety Audits (IS 14489:2018)": ["Safety Audit Report"],
    "Factory Capacity and Capability Audit": ["Factory Capability and Capacity Audit"],
    # renamed by migration 054 to the client's name; the old name is kept here so the script still works before that migration has run
    "Integrated Common Hazardous Waste Treatment, Storage and Disposal Facility Audit": ["Integrated CHWTSDF Audit Report", "Form 3 - Records of Hazardous and Other Wastes",
                                                                                         "Form 4 - Annual Return (Hazardous and Other Wastes)"],
    "Common and Captive TSDF Audit": ["Integrated CHWTSDF Audit Report", "Form 3 - Records of Hazardous and Other Wastes", "Form 4 - Annual Return (Hazardous and Other Wastes)"],
    "Life Cycle Assessment": ["Life Cycle Assessment Report"],
    "Certified Compliance Report": ["Certified Compliance Report (CCR)"],
    "Ground Water Extraction NOC": ["Ground Water Extraction NOC Application"],
    "Environmental Audit and Statement": ["Environmental Audit Report", "Risk Engineering Compliance Report", "ETP Functionality Assessment",
                                          "ETP Assessment Document List", "ETP Treatment Level Assessment", "Environmental Aspects and Impacts Register",
                                          # the client's six forms of the Environmental Audit (message of 2026-11-14): the risk assessment is the Aspects and Impacts
                                          # Register above, the compliance report is the Environmental Compliance Audit, Form 5 is still to come from the client
                                          "Environmental Compliance Audit", "Environmental Statement (Form V)", "Form 3 - Records of Hazardous and Other Wastes",
                                          "Form 4 - Annual Return (Hazardous and Other Wastes)"],
    "Energy Audit and Water Audit": ["Water Audit Report", "Resource Data Management (Water, Waste and Energy)"],
    "Environmental Impact Assessment": ["Environmental Impact Assessment Report"],
    "GHG / Carbon Footprint": ["Carbon Footprint Report"],
    # Entries that had no form of their own ("coming soon" until 2026-11-06): the nearest forms the platform already has, plus the general report.
    # Every auditor can open every linked form, so these are links for convenience, not a restriction; change any of them from Audit and Assessment (admin).
    "Labour Law and Statutory Compliance": ["Legal Compliance Calendar and Documents Checklist", "Factory Profile and Legal Documents Checklist", "Legal Register - Tamil Nadu Factories",
                                            "General Audit and Assessment Report"],
    "Social Security Benefits Statutory Compliance": ["Social Security Compliance Calendar Tracker", "Payroll Audit Checklist", "General Audit and Assessment Report"],
    "HIRA Study": ["Workplace Hazard Assessment", "Chemical Handling Risk Register", "General Audit and Assessment Report"],
    "Chemical Safety and MSIHC Compliance Audit": ["Chemical Handling Risk Register", "Factory Audit (Internal and External) Checklist", "General Audit and Assessment Report"],
    "TNEB and Electrical Safety Compliance Audit": ["Safety Compliance Calendar Tracker", "General Audit and Assessment Report"],
    "Competency Third Party EHS Training": ["Safety and Compliance Training Plan", "General Audit and Assessment Report"],
    "International Buyer Compliance": ["WRAP Site Information and Checklist", "Factory Capability and Capacity Audit", "General Audit and Assessment Report"],
    "Buyer CoC Compliance": ["WRAP Site Information and Checklist", "Factory Capability and Capacity Audit", "Working Conditions Study", "General Audit and Assessment Report"],
    "6S Project": ["General Audit and Assessment Report"],
}

# Entries of the client's own headings that the list of audits did not have yet
NEW_ENTRIES = ["Environmental Impact Assessment (EIA)", "Life Cycle Assessment (LCA)", "Certified Compliance Report (CCR)", "Ground Water Extraction NOC Application"]

# First drafts that the integrated form replaces; removed when nobody has filled them in
RETIRE = ["Environmental Audit Report (Green Audit)", "Environment Audit Report - Carbon Footprint"]

admin = Session()
ok, message = admin.login((EMAIL, PASSWORD))
if not ok:
    sys.exit(f"Could not sign in as {EMAIL}: {message}")


def rows(payload):
    """The list inside an API answer, whichever way it is wrapped."""
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for key in ("data", "rows", "items"):
            if isinstance(payload.get(key), list):
                return payload[key]
    return []


def find_module(name):
    payload = admin.call("GET", f"/api/admin/dynamic-modules?limit=50&search={name.replace(' ', '%20')}", what=f"find {name}")
    for row in rows(payload):
        if str(row.get("name")) == name:
            return int(row["id"])
    return None


def form_of(module_id):
    payload = admin.call("GET", f"/api/admin/dynamic-modules/{module_id}", what="module detail") or {}
    detail = payload.get("data", payload)
    forms = detail.get("forms") or []
    return int(forms[0]["id"]) if forms else None, int(forms[0].get("submission_count") or 0) if forms else 0


def section_count(form_id):
    payload = admin.call("GET", f"/api/admin/dynamic-forms/{form_id}", what="form detail") or {}
    detail = payload.get("data", payload)
    structure = detail.get("structure") or detail
    return len(structure.get("sections") or [])


def retire(name):
    module_id = find_module(name)
    if module_id is None:
        return
    form_id, submissions = form_of(module_id)
    if submissions:
        print(f"  ! {name}: has {submissions} submission(s), left in place")
        return
    if admin.call("DELETE", f"/api/admin/dynamic-modules/{module_id}", what=f"retire {name}") is not None:
        print(f"  - {name}: replaced by the integrated form")


REFRESH = {sys.argv[i + 1] for i, a in enumerate(sys.argv[:-1]) if a == "--refresh"}   # python install-aa-forms.py --refresh "Water Audit Report": rebuild that form (only when it has no submissions)


def attach_ids(structure, current):
    """Gives the sections, fields, tables and columns of the new structure the ids of the ones the form already has (same title / key), so the form is updated in place: what is
    new is added, what is gone is removed, and the rest keeps its id (a form is never written twice under the same keys)."""
    old_sections = {str(sec.get("title")): sec for sec in (current.get("sections") or [])}
    for sec in structure["sections"]:
        old = old_sections.get(str(sec.get("title")))
        if not old:
            continue
        sec["id"] = old["id"]
        old_fields = {str(f["field_key"]): f for f in (old.get("fields") or [])}
        for field in sec.get("fields") or []:
            if str(field.get("field_key")) in old_fields:
                field["id"] = old_fields[str(field["field_key"])]["id"]
        old_tables = {str(t["table_key"]): t for t in (old.get("tables") or [])}
        for table in sec.get("tables") or []:
            ot = old_tables.get(str(table.get("table_key")))
            if not ot:
                continue
            table["id"] = ot["id"]
            old_columns = {str(c["column_key"]): c for c in (ot.get("columns") or [])}
            for column in table.get("columns") or []:
                if str(column.get("column_key")) in old_columns:
                    column["id"] = old_columns[str(column["column_key"])]["id"]


def install(name, builder, module_type, category):
    module_id = find_module(name)
    structure = builder()
    if module_id is None:
        created = admin.call("POST", "/api/admin/dynamic-modules", {
            "name": name, "description": structure["description"], "category": category, "module_type": module_type, "default_tat_days": 15,
            "requires_verification": True, "is_public": False, "create_default_form": True, "roles": []}, what=f"create module {name}")
        if not created:
            return None
        payload = created.get("data", created)
        module_id, form_id = int(payload["moduleId"]), int(payload["formId"])
        print(f"  + module {name}")
    else:
        form_id, submissions = form_of(module_id)
        if form_id is None:
            print(f"  ! {name}: the module has no form")
            return None
        if section_count(form_id) > 0:
            if (name in REFRESH or "--refresh-all" in sys.argv) and submissions == 0:
                detail = admin.call("GET", f"/api/admin/dynamic-forms/{form_id}", what=f"read {name}") or {}
                attach_ids(structure, (detail.get("data", detail).get("structure") or {}))
                print(f"  ~ {name}: updated from the catalogue (--refresh)")
            else:
                note = " (it has submissions, so it was not rebuilt)" if submissions else ""
                print(f"  = {name}: already installed{note}")
                return module_id, form_id
    if not admin.call("PUT", f"/api/admin/dynamic-forms/{form_id}", structure, what=f"structure {name}"):
        return None
    admin.call("POST", f"/api/admin/dynamic-forms/{form_id}/publish", {}, what=f"publish form {name}")
    admin.call("POST", f"/api/admin/dynamic-modules/{module_id}/publish", {}, what=f"publish module {name}")
    fields = sum(len(s["fields"]) for s in structure["sections"])
    tables = sum(len(s["tables"]) for s in structure["sections"])
    print(f"  + {name}: {len(structure['sections'])} sections, {fields} fields, {tables} tables")
    return module_id, form_id


print("Forms")
for name in RETIRE:
    retire(name)
installed = {}
for name, builder, module_type, category, codes in [*AA_SITE_CATALOGUE, *AA_ENV_CATALOGUE, *AA_STUDIES_CATALOGUE, *AA_BATCH3_CATALOGUE, *AA_ETP_CATALOGUE, *AA_GENERAL_CATALOGUE, *AA_CARBON_CATALOGUE, *AA_WASTE_CATALOGUE]:
    result = install(name, builder, module_type, category)
    if result:
        installed[name] = (result[0], result[1], codes)

print("Auditor types -> forms")
types = {str(t.get("code")): int(t["id"]) for t in rows(admin.call("GET", "/api/admin/auditor-types?limit=100", what="auditor types"))}
for code in sorted({c for _, _, codes in installed.values() for c in codes}):
    type_id = types.get(code)
    if not type_id:
        print(f"  ! no auditor type {code}")
        continue
    state = admin.call("GET", f"/api/admin/auditor-types/{type_id}/modules", what=f"modules of {code}") or {}
    state = state.get("data", state)
    current = {int(m["id"]) for m in (state.get("assigned") or [])}
    wanted = {module_id for module_id, _, codes in installed.values() if code in codes}
    merged = sorted(current | wanted)
    if merged != sorted(current):
        admin.call("PUT", f"/api/admin/auditor-types/{type_id}/modules", {"module_ids": merged}, what=f"map {code}")
    print(f"  {code:8s} {len(merged)} form module(s)")

print("Audit and Assessment entries")
entries = rows(admin.call("GET", "/api/compliance-register/types", what="audit types"))
for new_name in NEW_ENTRIES:
    if not any(str(e["name"]) == new_name for e in entries) and admin.call("POST", "/api/compliance-register/types", {"name": new_name}, what=f"add {new_name}") is not None:
        print(f"  + entry {new_name}")
entries = rows(admin.call("GET", "/api/compliance-register/types", what="audit types"))
for entry in entries:
    for prefix, names in LINKS.items():
        if not str(entry["name"]).startswith(prefix):
            continue
        wanted = []
        for n in names:
            if n in installed:
                wanted.append(installed[n][1])
            elif find_module(n) is not None:
                form_id, _ = form_of(find_module(n))
                if form_id:
                    wanted.append(form_id)
        if not wanted:
            continue
        current = [int(form["id"]) for form in entry.get("forms", [])]
        merged = current + [f for f in wanted if f not in current]
        if merged != current:
            result = admin.call("PUT", f"/api/compliance-register/types/{entry['id']}", {"name": entry["name"], "form_ids": merged}, what=f"link {entry['name']}")
            if result is not None:
                print(f"  + {entry['name'][:60]}: {len(merged)} form(s)")
        else:
            print(f"  = {entry['name'][:60]}: already linked")
print("Done.")
