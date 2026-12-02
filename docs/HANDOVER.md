# Handover guide

Who can change what on the platform without a developer, what still needs one, and how a release goes live.
No passwords or keys are written here (the repository is public).

## 1. Day-to-day changes the client's staff make themselves

Everything below is done by an administrator, from the screen. Each place has a one-line explanation at the top, and every
panel has **Help & Guide** (sidebar, and the round "?" menu in the top bar) with step-by-step tasks.

| I want to change… | Where (administrator) |
|---|---|
| Words, numbers, links, services, directory lists, enquiry heading on the **home page**; hide a part of it; the **principal's photo, name, designation and message** (Kannan) | Content & System → CMS → **Home Page** |
| Company name, address, phones, e-mail, working hours, social links, GSTIN, bank details printed on invoices | Administration → Settings → **Company Settings** |
| The mail server that sends password resets, notices and reminders | Settings → **Email Settings** (SMS / WhatsApp likewise) |
| Backups (schedule, run now, history) | Settings → **Backup Settings** |
| **About Us** (the client's own text, with the Compliance, Safety and Environment Wings), the four compliance pages (Payroll & IR, Social Security, Health & Safety, Environmental), Services and every other page | CMS → **Pages**; the body is a Word-style editor (headings, bold, lists, tables; pasting from Word keeps the structure) |
| Downloadable resources (only files that do not need a sign-in are listed on the public Resources page), media | CMS → Resources / Media Library |
| Enquiries sent through the website form | CMS → **Contact Enquiries** |
| Acts and Rules (chapters, sections, sub-sections, amendments) shown on the public site and to auditors | Compliance → **Acts & Rules** |
| Employers, employees, auditors, verifiers, users, what each role may do | Organisation, Audit Operations, Administration menus |
| What is still sample or missing before launch | Content & System → **Go-live Checklist** |
| The emission factors the carbon calculation uses | Compliance → Data Management → **Emission Factors** |

The **footer lists** of services and Acts follow the Home Page blocks (change them once, both places update).

### Photo of the principal
The portrait stands in the **top banner** of the home page (name and designation under it) and again, small, beside the message further down.
Home Page → "Principal — photo and message" → Edit → *Choose photo* → Save. JPG, PNG or WebP up to 5 MB, a portrait works best.
Kannan's portrait ships with the site (`public/brand/kannan.jpg`), so it shows from the first deploy; a photo uploaded here replaces it. Designation and message are blank until
the client writes them; nothing about the person is invented by the platform.

### Factory data (Data Management)
* The employer enters the factory's daily data in **Factory Data → Data Management**: 22 registers (purchase, raw material, stock, production, finished goods and
  dispatch, transport, water, ETP/STP, electricity, fuel, waste, GHG, material balance, CAPA, statutory compliance, incidents), each with the client's formulas.
  Day, week, month and financial-year (April–March) totals, the KPI dashboard, the material / water / waste balances and the Scope 1, 2 and 3 carbon footprint are
  worked out from those records. The employer verifies records; every correction is in the audit trail.
* An employee may enter records when the employer switches it on (employee → Login Account tab). Auditors and the administrator see any company read-only.
* **Emission factors are never pre-filled.** The administrator enters the client's official factors (value, unit, source, year, validity) and approves them;
  an activity without an approved factor is shown as "factor missing" and adds nothing. The Go-live Checklist says when none is approved.

### Forms, permits and signatures
* The seven **Permit to Work** forms (Cold Work, Confined Space to Entry, Electrical (Isolation), Excavation, Hot Work, Lifting Operation, Work at Height) are the client's PTW file word for
  word, including its misspellings (for example "Danger/Waning Sign", "Arial lift", "utlities"): the client asked for no change of content. Fix a spelling in Compliance → Audit and Assessment → the form.
* **Form 3** (records of hazardous and other wastes) and **Form 4** (annual return) of the Hazardous and Other Wastes Rules 2016 sit under the Environmental Audit. The sample data of the
  client's filled files is not carried over.
* Every audit, assessment, risk, study, inspection and permit form ends with **Signatures**: auditor and verifier (name, drawn signature, date), the other members of the audit team and
  their signed sheets. Signatures are drawn with a mouse, stylus or finger. They are optional so a form can be saved before it is signed.
* An auditor can also be a verifier: give the same user both roles (Administration → Users → Edit). The person then sees both workspaces and a link between them. In the auditor workspace
  they act as an auditor, in the verifier workspace as a verifier; nobody verifies their own submission.

### Auditors
Every auditor sees every audit, assessment, study and permit form and every company; nothing is handed to an auditor by the administrator.
Audit Assignments remain for scheduling (they fill in the date and unit and appear under "Assigned Audits"). The Groundwater NOC register is still kept
by water auditors only.

## 2. What still needs a developer

* The **header menus** (About, Compliance, Services, Tools …) and the **footer "Quick links"** are
  fixed in code (`components/public/site-header.tsx`, `site-footer.tsx`); the pages they open are CMS pages and are editable. Every entry opens its own page or its own heading on a page
  (the heading ids come from `lib/utils/anchors.ts`): if you rename a heading in the CMS, the menu entry that points at it needs the new name in `site-header.tsx`.
* The wording of **Privacy Policy** and **Terms & Conditions** (`app/(public)/privacy-policy`, `terms-conditions`) is in code.
  Their company details come from Company Settings. When the text is revised, update `LEGAL_TEXT_REVISED` in
  `lib/utils/constants.ts` (it is a fixed date on purpose; it no longer shows "today").
* New kinds of home-page blocks, new emission-factor / GHG features, new roles.

## 3. Before real clients are given logins

Open **Go-live Checklist** (administrator). It reads the live data and lists, with a button to the right screen:
company details still showing sample values, GSTIN, e-mail sending, sample/demo accounts that are still active,
an administrator that still uses the published demo password, backups, social links that only point at the social
sites' home pages, the principal's photo.

The first database seed contained **sample company details** (an `.example` e-mail, a made-up GSTIN and CIN, "ComplianceOS
Technologies Private Limited"). They are ignored on public pages and e-mails, but invoices and PDFs print whatever is in
Company Settings, so enter the real details there.

## 4. Releasing a change (the developer)

1. Local: `npm run db:migrate` (if the release has migrations), `npm run serve -- --rebuild`, run the checks below.
2. Commit, then `git push origin main:compliance-platform`.
3. VPS (`/opt/compliance-platform`, service `complianceos`):
   `git pull origin compliance-platform && npm ci --include=dev && npm run db:migrate && npm run build && systemctl restart complianceos`
   (if `package-lock.json` blocks the pull: `git checkout -- package-lock.json`; if the 2 GB build is killed, add swap and use
   `NODE_OPTIONS=--max-old-space-size=1200 npm run build`).
4. Scripts that call the app API (`install-aa-forms.py`, `install-ptw-forms.py`, `import-act.py`, `import-acts-list.py`) run **after** the restart, with
   `LIVE_ADMIN_EMAIL` and `LIVE_ADMIN_PASSWORD` exported in the same terminal. Migrations 054-057 (TSDF audit name, About Us page, compliance page text, signature blocks) run with `npm run db:migrate`.
   `install-ptw-forms.py` never rebuilds a permit that somebody has already filled in (it lists it at the end).

Checks: `python scripts/verify-*.py` (each suite is independent; set `VERIFY_ADMIN_EMAIL`, `VERIFY_ADMIN_PASSWORD`,
`VERIFY_ADMIN_ID`, `VERIFY_ADMIN_NAME` for your demo administrator). Never stop or rebuild the server while a suite is running:
`verify-settings.py` rewrites the settings table and puts it back at the end.

## 4b. The demo for the client (one connected story)

`scripts/seed-client-demo.py` builds one company, **Demo Industries Private Limited (DEMO-001)**, and everything the roles do with it, through the site's own API:
an HR manager and three employees (payroll run for last month with published payslips), two auditors on the company (one of them is also a verifier: one login, both
workspaces), a separate verifier, a signed audit report with four site photographs, a Permit to Work with six drawn signatures, Form 3, five days of factory data entered
and verified by the employer, and a CAPAR report from the findings to the closing signatures. Every PDF is fetched at the end and its size printed. Run it after the
installers, with `LIVE_ADMIN_EMAIL`, `LIVE_ADMIN_PASSWORD` and `DEMO_PASSWORD` exported (the password is typed on the server, never stored in the repository).
It is safe to run again. The demo logins are listed by the Go-live Checklist; deactivate them before real clients are given theirs.
The site photographs are in `scripts/fixtures/demo-photos` (made with a local image model; empty scenes, no people).

## 4c. The client's Acts, Rules and Codes (2026-11-29 batch)

The client's WhatsApp batch (109 PDFs, 8,595 pages) is read into the Act builder, so every Act, Rule, Regulation, Code and notification opens in the same reader (public
**Acts & Compliance**, the auditor panel and the administrator's **Acts & Rules**) with its chapters, sections, sub sections, schedules, forms and amendment notes.
Held after the import: 109 documents (the whole batch, the four books in full), 18,751 entries - 544 chapters, 6,984 sections/rules, 10,284 sub sections and notes, 939 schedules,
annexures and forms (772 of them forms), 1,687 tables, 3,607 amendment notes; the list with the numbers of every document is `docs/ACT-LIBRARY.md`.

* `scripts/act_library_catalog.py` says which file is which (the client's own captions; a PDF that carries two instruments, such as the Minimum Wages Act with the Minimum Wages
  (Central) Rules, 1950, is split by pages), and lists what the client's chat names but the zip did not contain.
* `scripts/build-act-library.py <folder with the PDFs>` reads them: text layer with `pdftotext`, Windows OCR for scans and for pages whose own text layer is garbled
  (`scripts/ocr_windows.py`), the English version of a Gazette (the Hindi version printed with it is left out), two-column pages, margin headings of the Parliament Acts
  (`scripts/act_margin.py`), the structure (`scripts/act_parser_generic.py`) and a **word-by-word coverage check**. The result is `scripts/data/act-library/*.json.gz`
  (kept in the repository, the PDFs are not) and `report.json` (per document: pages, sections found, the share of the letters and numbers of the pages that are in the result).
* `scripts/import-act-library.py` loads them through the admin API (an Act already in the register keeps its name and its details; only an empty summary is filled), safe to run
  again; `scripts/verify-act-library.py` checks the counts, a section of each and the public page.
* Scanned documents are OCR text (a letter or a figure may be misread) and say so in their summary; the original PDF is not stored in the Act. A scanned page that was fed upside
  down is turned and read again (`ocr_windows.fix_rotation`).
* **The four books** (`scripts/build-act-books.py`, run after `build-act-library.py`; parts in `act_books.py`, `act_book_tu.py`, `act_book_pcls.py`, `act_book_misc.py`) are read in
  full, each as one Act whose chapters are the instruments of the book in the order of the book: the Trade Unions commentary (442 pages: the Act section by section with its
  notes and the case-law footnotes, the 2001 Amendment, the Central Regulations 1938 and the regulations of the eleven States with their forms, the Table of Cases, the Subject
  Index), the CPCB's Pollution Control Law Series (1,270 pages: 38 instruments, notifications cut one by one), the POSH handbook and IS 14489:2018 (clauses, Annexes A, B, C).
  Not law and left out (listed in each JSON): covers, advertisements, the contents pages (the tree is the contents), a library card.
* **Forms and schedules keep their look** (`scripts/act_layout.py`): a form's lines stay on their lines, centred and right-hand parts stay centred and right, indents stay, a table keeps
  its columns and rows (a cell that runs over printed lines is one cell), the column headings of a register stay as printed (a preformatted block), a Symbol-font bullet is a bullet,
  and the diagonal watermark of a PDF is not text (`pdftotext -nodiag`). What the editor allows is `data-indent` 0-6, `data-align`, tables and `pre`.
* **Original PDF of every Act** (exact pages, letters and alignment): `python scripts/import-act-library.py --pdf-dir "<folder with the client's PDFs>"` (add `--pdfs-only` to send only the
  PDFs) stores each PDF in pieces of 3 MB through `PUT /api/admin/compliance/acts/<id>/source-pdf` into `storage/act-pdfs/act-<id>.pdf` (not in git; `ACT_PDF_PATH` moves it); the Act
  page then has an **Original PDF** button (`GET /api/public/acts/<id>/pdf`, byte ranges, so `#page=12` opens at once). Run it from a computer that has the PDFs, against the live site
  (`SEED_BASE=https://... LIVE_ADMIN_EMAIL=... LIVE_ADMIN_PASSWORD=...`); about 290 MB in all.
* Checks while reading (dev tools only, not part of the site): `ocr_fix.py` corrects scanner misreadings that are one edit away from a word the text-layer documents use (needs
  `pyspellchecker`, MIT, so that a real word is never changed; the list of changes is in each document's notes), `act_tables.py` reads the ruled tables of text-layer PDFs from the lines they
  draw (needs `pdfplumber`, MIT; a table is used only when its words are the words `pdftotext` reads in the same place), and every document's `report.json` row lists the `weak_pages`
  (pages whose words, two at a time, are not all in the Act). Install the two libraries with `pip install --target <folder> pdfplumber pyspellchecker` and set `ACT_PLUMBER` / `ACT_PYLIBS`.
* `python scripts/act-library-inventory.py --md docs/ACT-LIBRARY.md` lists every Act with its pages, sections, forms, tables and how well it was read.
* IS 14489:2018 ("Safety Audit"): the elements of its Annex A and the records of its Annex B are options in the Safety Audit Report form
  (`python scripts/install-aa-forms.py --refresh "Safety Audit Report"` rebuilds a form nobody has filled in).

## 4d. Water Audit Report front page

The first page of the Water Audit Report PDF is the client's one-page dashboard (`lib/pdf/water-audit-front-page.ts`), worked out from the tables of the form (water sources,
trend by financial year, water balance, treatment units and reuse, recommendations, implementation plan). New fields for it: cost of water, process steps, treatment units, reuse,
"Water used (KLD)" in the sources table, and the value of each saving (payback is calculated). `python scripts/install-aa-forms.py --refresh "Water Audit Report"` adds them to a form
nobody has filled in; a form that already has reports keeps its old fields and the page simply shows "not entered" for what is missing.
`python scripts/verify-water-audit-front-page.py` checks it. The Word copy of the report does not carry the dashboard.

## 4e. Payroll calculators, overtime structure and ESI notes (2026-12-01)

The client sent two articles (Kredily on overtime, HRTailor on the ESIC wage ceiling) and a PF calculator as the model of how a calculator should look. What changed:

* **Calculators** (`components/public/payroll-calculators.tsx`, maths in `lib/calculators/index.ts`, notes in `lib/calculators/guides.ts`): PF, ESI, gratuity, bonus and overtime are laid out as an
  "Enter ..." card with a Calculate button and a "... Breakdown" card. PF: wage ceiling chosen from 25,000 (shown first), 15,000 (earlier) or the actual wage; EPF 3.67 %, EPS 8.33 %, EDLI 0.5 %
  and admin charges 0.5 %, each rounded to the rupee, total employer cost. ESI: Code wages (basic + DA + fixed allowances count; HRA, conveyance, overtime, commission, bonus do not; the 50 % rule adds
  back the excess), ceiling 21,000 or 25,000 for a person with a disability, the contribution period. Overtime: monthly, 48-hour week, or daily-rated (8-hour day), double rate, and a 144-hour
  quarterly cap check. Gratuity prints the formula (last drawn basic + DA) x 15 x years / 26. Under the Overtime and ESI tools there is a structure-and-notes section with worked examples and a "Note"
  box that says the text summarises the two guides, not the law. The worked figures are asserted in `npm run test:calculators`.
* **Where**: public `/calculators` and, new, the Employee portal `/employee/calculators` (menu "Payroll Calculators" under Attendance & Pay; `groups={['payroll']}`).
* **Attendance register** (employer, admin, employee scope): a banner lists the workers at 90 % of the 144-hour quarterly cap or over it (`overtimeCap` in the attendance `stats`, rates in
  `STATUTORY_RATES.overtime`, helpers `calendarQuarter`, `overtimeCapStatus`, `esiContributionPeriod` in `lib/payroll/statutory.ts`). A payslip with overtime carries a note on how it was worked out
  (standard layout: in the Declaration; service card: one line under the frame).
* **Demo data for all of this** (`python scripts/seed-demo.py payroll waterreport`, safe to re-run; `stages_more._overtime_demo`, `stages_water.stage_waterreport`): at Sri Balaji Textiles the first
  three employees get overtime in October and November 2026: EMP/2026/000001 (the demo employee login) 160 hours = 16 over the cap, EMP/2026/000002 136 hours = near it, EMP/2026/000003 10 hours;
  the October 2026 payroll is run, approved and published, so their payslips carry overtime pay and the overtime note; one Water Audit Report filled with the client's sample unit
  (`scripts/water_audit_sample.py`, shared with `verify-water-audit-front-page.py`) is left as a draft with the lead auditor Priya. The cap banner shows for the quarter Oct - Dec 2026 only
  (the seeder's dates are fixed, like its September ones).
* **NOT changed, needs a decision**: the payroll engine still takes the PF wage ceiling as 15,000 (`STATUTORY_RATES.pf.ceiling`, or the structure's own ceiling) and works ESI on the month's
  gross earnings including overtime (`services/payroll.service.ts`); the calculators now follow the client's 25,000 PF ceiling and the Code wage definition. Moving the engine needs an effective date
  (wage periods before it keep 15,000) and a check of the ESI wage base against the notified text; the articles are vendor summaries, not the law.

## 5. Open items

* **Form 5** of the Environmental Audit is named in the client's list but no file was sent; "Environmental Risk Assessment" is shown as the Environmental Aspects and Impacts Register and
  "Environmental Compliance Report" as the Environmental Compliance Audit until the client says otherwise.
* The Audit and Assessment forms and the Water Audit Report are filled form by form; one **compiled final report** that merges the forms of several auditors into one document is not built.
* Data Management: the client's official emission factors must be entered before any carbon figure appears; attachments are photos/PDFs only.
* Auditor self-registration with a referral code and administrator approval is not built.
* Brevo (or other) SMTP key to be entered under Email Settings; the live administrator password to be changed.
* Marketing claims in the client's own wording (for example "Statutory Clearances Guaranteed with Zero Closure Notice
  Liability", "15+ years of zero-penalty compliance") should be confirmed by the client; they are editable on the Home Page.
