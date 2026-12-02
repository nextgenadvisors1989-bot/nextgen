"""The client's Acts, Rules, Regulations, Codes and notifications (WhatsApp batch of 2026-11-28/29): which file is which, named as in the client's own captions.

Each entry: file (name inside the zip), name (the title used in the register), kind, year, state (None = Central), optional:
  until / from_line  a regular expression: the instrument ends before (or starts at) the first line that matches it (two instruments in one PDF, within a page);
  pages "a-b"  the instrument is only that part of the PDF (a PDF may carry two: the Minimum Wages Act and, after it, the Minimum Wages (Central) Rules, 1950);
  columns      the page is printed in two columns;   scanned   the PDF is a scan (all pages are read by OCR);
  status       'draft' for a draft notification;      reference  kept as a reference document only (no section tree);
  note         what the client or the file says that the register should keep;   dup_of  another file already carries the same instrument.
"""

E = []


def add(file, name, kind, year, state=None, **kw):
    E.append({"file": file, "name": name, "kind": kind, "year": year, "state": state, **kw})


# ── Labour codes and rules ─────────────────────────────────────────────────────────────────────
add("682a44b5426bff2c1f4943ee1b2fd566 (1).pdf", "The Industrial Relations Code, 2020", "Code", 2020)
add("THE CODE ON SOCIAL SECURITY 2020.pdf", "The Code on Social Security, 2020", "Code", 2020)
add("e0971b414d2951d58dd958ecec9c8c09.pdf", "The Occupational Safety, Health and Working Conditions Code, 2020", "Code", 2020)
add("91ef39e2096112f8b798e6c45c732e2f.pdf", "The Industrial Relations Code (Amendment) Act, 2026", "Act", 2026)
add("The Industrial Relations Central Rules 2025.pdf", "The Industrial Relations (Central) Rules, 2025", "Rules", 2025)
add("the Code on Wages CentralRules 2025.pdf", "The Code on Wages (Central) Rules, 2025", "Rules", 2025)
add("the Social Security Central Rules 2025.pdf", "The Social Security (Central) Rules, 2025", "Rules", 2025)
add("Occupational Safety Health and Working Conditions Code 2020.pdf", "The Occupational Safety, Health and Working Conditions (Central) Rules, 2026", "Rules", 2026,
    note="The client's caption is 'Occupational Safety, Health and Working Conditions Rules, 2020'; the Gazette in the file is dated 8 May 2026.")
add("CODE ON WAGES TAMIL NADU RULES 2022.pdf", "The Code on Wages (Tamil Nadu) Rules, 2022", "Rules", 2022, "Tamil Nadu")
add("Industrial Relations (Tamil Nadu) Rules, 2022.pdf", "The Industrial Relations (Tamil Nadu) Rules, 2022", "Rules", 2022, "Tamil Nadu", dup_of="INDUSTRIAL RELATIONS (TAMIL NADU)RULES, 2022.pdf")
add("INDUSTRIAL RELATIONS (TAMIL NADU)RULES, 2022.pdf", "The Industrial Relations (Tamil Nadu) Rules, 2022", "Rules", 2022, "Tamil Nadu")
add("Occupational Safety, Health and Working Condition (Tamil Nadu) Rules, 2022.pdf", "The Occupational Safety, Health and Working Conditions (Tamil Nadu) Rules, 2022", "Rules", 2022, "Tamil Nadu")
add("TN safety officer rules amendment.pdf", "The Tamil Nadu Safety Officer (Duties and Responsibilities) Rules (Amendment), 2023", "Rules", 2023, "Tamil Nadu")

# ── Wages, bonus, gratuity, compensation, insurance, provident fund, maternity ──────────────────
add("THE MINIMUM WAGES ACT 1948.pdf", "The Minimum Wages Act, 1948", "Act", 1948, pages="1-19")
add("THE MINIMUM WAGES ACT 1948.pdf", "The Minimum Wages (Central) Rules, 1950", "Rules", 1950, pages="20-49", note="Printed in the same PDF as the Act (pages 20 to 49).")
add("THE PAYMENT OF WAGES ACT,1936.pdf", "The Payment of Wages Act, 1936", "Act", 1936)
add("THE PAYMENT OF WAGES (AMENDMENT) ACT, 2017.pdf", "The Payment of Wages (Amendment) Act, 2017", "Act", 2017)
add("THE PAYMENT OF BONUS ACT, 1965.pdf", "The Payment of Bonus Act, 1965", "Act", 1965)
add("THE EQUAL REMUNERATION (AMENDMENT) ACT 1987.pdf", "The Payment of Gratuity Act, 1972", "Act", 1972,
    note="The client's caption is 'The Equal Remuneration (Amendment) Act, 1987' but the PDF contains the Payment of Gratuity Act, 1972.")
add("261fb00f35711ebaf15076c0a67c2be4.pdf", "The Payment of Gratuity (Central) Rules, 1972", "Rules", 1972)
add("Equal Remuneration Act, 1976.pdf", "The Equal Remuneration Act, 1976", "Act", 1976, scanned=True)
add("employees-provident-fund-act-1952.pdf", "The Employees' Provident Funds and Miscellaneous Provisions Act, 1952", "Act", 1952)
add("employees-state-insurance-act-1948.pdf", "The Employees' State Insurance Act, 1948", "Act", 1948)
add("THE EMPLOYEES STATE INSURANCE (GENERAL) REGULATIONS 1950.pdf", "The Employees' State Insurance (General) Regulations, 1950", "Regulations", 1950, note="As amended up to 2020.")
add("THE EMPLOYEE S COMPENSATION ACT 1923.pdf", "The Employees' Compensation Act, 1923", "Act", 1923, note="As amended by the Employees' Compensation (Amendment) Act, 2017.")
add("MATERNITY BENEFIT ACT 1961.pdf", "The Maternity Benefit Act, 1961", "Act", 1961)
add("_BillsTexts_RSBillTexts_Asintroduced_06_Maternity benefit_KRsuresh-E29202470731PM.pdf", "The Maternity Benefit for Women in the Unorganised Sector Bill, 2023", "Bill", 2023, status="draft")
add("Unorganised Workers Social Security Rules 2009.pdf", "The Unorganised Workers' Social Security Rules, 2009", "Rules", 2009, scanned=True)

# ── Industrial relations, trade unions, standing orders, shops and establishments ──────────────
add("THE INDUSTRIAL DISPUTES ACT, 1947.pdf", "The Industrial Disputes Act, 1947", "Act", 1947)
add("The TamilNadu Industrial Disputes Rules1958.pdf", "The Tamil Nadu Industrial Disputes Rules, 1958", "Rules", 1958, "Tamil Nadu")
RULE_START = r"Title and Application.{0,6}\(1\) These regulations"
add("THE TRADE UNIONS ACT,1926.pdf", "The Trade Unions Act, 1926", "Act", 1926, until=RULE_START,
    note="The Act as amended (sections 1 to 33); the Central Trade Union Regulations printed after it in the same PDF are a separate entry.")
add("THE TRADE UNIONS ACT,1926.pdf", "The Central Trade Union Regulations, 1938", "Regulations", 1938, from_line=RULE_START, note="Printed in the same PDF as the Trade Unions Act, 1926.")
add("THE TAMIL NADU REGULATIONS UNDER THE TRADE UNIONS ACT.pdf", "The Tamil Nadu Regulations under the Trade Unions Act", "Regulations", None, "Tamil Nadu")
add("The Trade Unions Act 1926 and Industrial Disputes Act 1947.pdf", "The Trade Unions Act, 1926 with the Central and State Trade Union Regulations (Justice P. S. Narayana's edition, 442 pages)", "Handbook", None, book="tu", scanned=True,
    note="Commentary on the Trade Unions Act, 1926 (as amended by Act 31 of 2001) with the case law, the Central Trade Union Regulations and the regulations of the States (A.P., Bihar and Orissa, Bombay, Karnataka, Kerala, Madhya Pradesh, Punjab, Tamil Nadu, Uttar Pradesh, West Bengal), the forms and the subject index. The client's file is named 'The Trade Unions Act 1926 and Industrial Disputes Act 1947'; the Industrial Disputes Act is not in it.")
add("Industrial Employment (Standing Orders) Act, 1946.pdf", "The Industrial Employment (Standing Orders) Act, 1946", "Act", 1946, scanned=True)
add("INDUSTRIAL EMPLOYMENT (STANDING ORDERS) CENTRAL RULES,1946.pdf", "The Industrial Employment (Standing Orders) Central Rules, 1946", "Rules", 1946)
add("The TamilNadu Shops And Establishments Act 1947.pdf", "The Tamil Nadu Shops and Establishments Act, 1947", "Act", 1947, "Tamil Nadu")
add("TamilNadu Shops and Establishments Amendment Act 2025.pdf", "The Tamil Nadu Shops and Establishments (Amendment) Act, 2025", "Act", 2025, "Tamil Nadu", scanned=True)
add("THETAMILNADU SHOPS AND ESTABLISHMENTS RULES 1948.pdf", "The Tamil Nadu Shops and Establishments Rules, 1948", "Rules", 1948, "Tamil Nadu")
add("Weekly Holiday Act GOI.pdf", "The Weekly Holidays Act, 1942", "Act", 1942)
add("The Tamil Nadu Lifts Act, 1997.pdf", "The Tamil Nadu Lifts Act, 1997", "Act", 1997, "Tamil Nadu")
add("1992TN24.pdf", "The Tamil Nadu Tax on Professions, Trades, Callings and Employments Act, 1992", "Act", 1992, "Tamil Nadu")
add("Panchayat_Profession_Tax.pdf", "The Tamil Nadu Village Panchayats (Collection of Tax on Profession, Trade, Calling and Employment) Rules, 2000", "Rules", 2000, "Tamil Nadu")
add("THE TEXTILES COMMITTEE ACT,1963.pdf", "The Textiles Committee Act, 1963", "Act", 1963)

# ── Contract labour, migrant workmen, child labour, bonded labour, apprentices, dock workers, construction workers ──
add("Contract_Labour_Central_Rules-1971.pdf", "The Contract Labour (Regulation and Abolition) Central Rules, 1971", "Rules", 1971)
add("8753816f61f0c4e552591579c2b5daa2.pdf", "The Contract Labour (Regulation and Abolition) Central Rules, 1971 (G.S.R. 190 as notified)", "Rules", 1971,
    note="Second copy of the Central Rules, 1971 that the client sent; the text is the notification of 1 February 1971.", dup_of="Contract_Labour_Central_Rules-1971.pdf")
add("THE-TAMIL-NADU-CONTRACT-LABOUR-REGULATION-AND-ABOLITION-RULES-1975-.pdf", "The Tamil Nadu Contract Labour (Regulation and Abolition) Rules, 1975", "Rules", 1975, "Tamil Nadu",
    note="Quick reference (from the client's note). Registration and licensing: Form I (application for registration), Form II (registration certificate), Form IV (contractor licence application), "
         "Form V (principal employer certificate), Form VI (licence certificate) and Form VII (licence renewal). Registers and records: Form XII (register of contractors), Form XIII "
         "(register of persons employed), Form XIV (employment card), Form XVI (muster roll), Form XVII (register of wages), Form XVIII (wage slip), and the registers for deductions, "
         "fines, advances and overtime (Forms XIX to XXII). Returns: Form XXIII (return of wages) and the half-yearly returns in Form XXIV, due within 30 days after 30 June and 31 December.")
add("AMENDMENT IN REGISTERS.pdf", "The Tamil Nadu Contract Labour (Regulation and Abolition) Rules, 1975 - Amendment in Registers", "Rules", 1975, "Tamil Nadu", scanned=True)
add("The Inter State Migrant Workmen-(RE&CS)Central-Rules-1980.pdf", "The Inter-State Migrant Workmen (Regulation of Employment and Conditions of Service) Central Rules, 1980", "Rules", 1980, scanned=True)
add("The-Bonded-Labour-System-Abolition-Act-1976.pdf", "The Bonded Labour System (Abolition) Act, 1976", "Act", 1976)
add("65005a6a8ca345.05636959.pdf", "The Child Labour (Prohibition and Regulation) Act, 1986", "Act", 1986)
add("Child-Labour-Act-Book.pdf", "The Child and Adolescent Labour (Prohibition and Regulation) Act, 1986", "Act", 1986)
add("The-Apprentices-Act-1961-1.pdf", "The Apprentices Act, 1961", "Act", 1961)
add("apprenticeship-rules-1992-updated-2015-amendment2422.pdf", "The Apprenticeship Rules, 1992", "Rules", 1992)
add("Apprenticeship(Amendment)Rules 2025.pdf", "The Apprenticeship (Amendment) Rules, 2025", "Rules", 2025)
add("Dock_Workers_1986.pdf", "The Dock Workers (Safety, Health and Welfare) Act, 1986", "Act", 1986)
add("DOCK WORKERS (SAFETY, HEALTH AND WELFARE) RULES, 1990.pdf", "The Dock Workers (Safety, Health and Welfare) Rules, 1990", "Rules", 1990)
add("Dock Workers (Safety, Health & Welfare) Regulations, 1990.pdf", "The Dock Workers (Safety, Health and Welfare) Regulations, 1990", "Regulations", 1990)
add("THE_BUILDING_AND_OTHER_CONSTRUCTION_WORKERS_WELFARE_CESS_ACT_1996.pdf", "The Building and Other Construction Workers' Welfare Cess Act, 1996", "Act", 1996)
add("TAMIL NADU BUILDING AND OTHER CONSTRUCTION WORKERS REGULATION OF EMPLOYMENT AND CONDITIONS OF SERVICE RULES 2006.pdf",
    "The Tamil Nadu Building and Other Construction Workers (Regulation of Employment and Conditions of Service) Rules, 2006", "Rules", 2006, "Tamil Nadu")
add("f7f5e011caa80da3f2dae679e1103599.pdf", "Handbook on Sexual Harassment of Women at Workplace (Prevention, Prohibition and Redressal) Act, 2013", "Handbook", 2013, book="posh",
    note="Handbook of the Ministry of Women and Child Development (2015) on the Sexual Harassment of Women at Workplace (Prevention, Prohibition and Redressal) Act, 2013: the Act, who is an aggrieved woman, prevention, the redress process step by step, monitoring and global practices.")
add("66816677c6a42fc6a5af1ba4d3d4c757.pdf", "The Sexual Harassment of Women at Workplace (Prevention, Prohibition and Redressal) Act, 2013", "Act", 2013)

# ── Factories welfare, fire, public health, electricity, motor vehicles, legal metrology ──────────
add("tn-state-rules-tnstate-the-tamilnadu-factories-welfare-officers-rules-1953-10-03-1975-f5e032.pdf", "The Tamil Nadu Factories (Welfare Officers) Rules, 1953", "Rules", 1953, "Tamil Nadu")
add("The Tamil Nadu Fire Service Act 1985.pdf", "The Tamil Nadu Fire Service Act, 1985", "Act", 1985, "Tamil Nadu")
add("The Tamil Nadu Fire and Rescue Services Act, 2025.pdf", "The Tamil Nadu Fire and Rescue Services Act, 2025", "Act", 2025, "Tamil Nadu")
add("The Tamil Nadu Public Health Act, 1939.pdf", "The Tamil Nadu Public Health Act, 1939", "Act", 1939, "Tamil Nadu")
add("THE ELECTRICITY ACT, 2003.pdf", "The Electricity Act, 2003", "Act", 2003)
add("cea-regulation-elec-safety2010a.pdf", "The Central Electricity Authority (Measures relating to Safety and Electric Supply) Regulations, 2010", "Regulations", 2010, scanned=True)
add("Motor Vehicles (Amendment) Act, 2019.pdf", "The Motor Vehicles (Amendment) Act, 2019", "Act", 2019)
add("Legal Metrology Genaral Rule 2011.pdf", "The Legal Metrology (General) Rules, 2011", "Rules", 2011, scanned=True, pages="318-655",
    note="Gazette notification G.S.R. 71(E) of 7 February 2011: pages 318 to 655 of the PDF are the English version; the Hindi version printed in front of it (pages 1 to 317) is not included.")
add("TAMIL NADU LEGAL METROLOGY (ENFORCEMENT) RULES 2011.pdf", "The Tamil Nadu Legal Metrology (Enforcement) Rules, 2011", "Rules", 2011, "Tamil Nadu")

# ── Environment ────────────────────────────────────────────────────────────────────────────────
add("the water prevention and control of pollution act 1974.pdf", "The Water (Prevention and Control of Pollution) Act, 1974", "Act", 1974)
add("AirAct.pdf", "The Air (Prevention and Control of Pollution) Act, 1981", "Act", 1981)
add("Noise Poolution (Control and Regulations) Rules 1999.pdf", "The Noise Pollution (Regulation and Control) Rules, 2000", "Rules", 2000, scanned=True,
    note="The client's caption is 'Noise Pollution (Regulation and Control) Rules 1999'.")
add("EIA_Notification_2006.pdf", "The Environmental Impact Assessment Notification, 2006", "Notification", 2006, scanned=True)
add("ind72611.pdf", "The Manufacture, Storage and Import of Hazardous Chemical (Amendment) Rules, 2000", "Rules", 2000)
add("MANUFACTURE, STORAGE AND IMPORT OF HAZARDOUS CHEMICAL RULES, 1989.pdf", "The Manufacture, Storage and Import of Hazardous Chemical Rules, 1989", "Rules", 1989)
add("Chemicals (Management and Safety ) Rules 2020.pdf", "The Chemicals (Management and Safety) Rules, 2020", "Rules", 2020, scanned=True)
add("ca(eppr)rules_1996_67ed75c566c31.pdf", "The Chemical Accidents (Emergency Planning, Preparedness and Response) Rules, 1996", "Rules", 1996)
add("tn-state-rules-tnstate-the-tamil-nadu-control-of-industrial-major-accident-hazards-rules-1994-21-11-1995-32a9b2.pdf",
    "The Tamil Nadu Control of Industrial Major Accident Hazards Rules, 1994", "Rules", 1994, "Tamil Nadu")
add("The Solid Waste Management Rules 2015.pdf", "The Solid Waste Management Rules, 2016", "Rules", 2016, note="The client's caption is 'The Solid Waste Management Rules, 2016'; the file is named 2015.")
add("Solid Waste Management Rules 2026.pdf", "The Solid Waste Management Rules, 2026", "Rules", 2026)
add("HWM Rules (2).pdf", "The Hazardous and Other Wastes (Management and Transboundary Movement) Rules, 2016", "Rules", 2016, note="The client's caption says 2015 (the draft rules); the notification in the file is G.S.R. 395(E) of 4 April 2016.")
add("Construction and Demolition Waste Management Rules, 2016.pdf", "The Construction and Demolition Waste Management Rules, 2016", "Rules", 2016, note="The file carries the amending notification G.S.R. 219(E) of 2 April 2025.")
add("cd-waste-rules-2025.pdf", "The Construction and Demolition Waste Management Rules, 2025", "Rules", 2025)
add("plastic-waste-rules-2016-amended-2018.pdf", "The Plastic Waste Management Rules, 2016 (as amended in 2018)", "Rules", 2016, note="The client's caption is 'Plastic Waste Management (Amendment) Rules, 2018'.")
add("biomedical-waste-rules-2016.pdf", "The Bio-Medical Waste Management Rules, 2016", "Rules", 2016)
add("e-waste-rules-2022.pdf", "The E-Waste (Management) Rules, 2022", "Rules", 2022)
add("battery-waste-rules-2022.pdf", "The Battery Waste Management Rules, 2022", "Rules", 2022)
add("end-of-life-vehicles-rules-2025.pdf", "The End-of-Life Vehicles (Management) Rules, 2025", "Rules", 2025, note="The client's caption is 'End-of-Life Vehicles (Management) Rules, 2024'; the Gazette in the file is dated 6 January 2025.")
add("waste-tyre-epr-rules-2022.pdf", "The Environment Protection (Management of Waste Tyre) Rules, 2022 (Waste Tyre EPR)", "Rules", 2022, note="The client's caption is 'Waste Tyre ERP Rules 2022'.")
add("used-oil-epr-rules-2023.pdf", "The Environment Protection (Used Oil Management) Rules, 2023 (Used Oil EPR)", "Rules", 2023, note="The client's caption is 'Used Oil ERP Rules 2023'.")
add("Pollution Control Law Series 2021 (1).pdf", "Environmental - Pollution Control Law Hand Book", "Handbook", 2021, book="pcls",
    note="Pollution Control Law Series PCLS/02/2021-2022 of the Central Pollution Control Board (seventh edition, April 2021, amendments up to 31 March 2021): the Water, Air and Environment (Protection) Acts with their rules and notifications, the CRZ and EIA notifications, the waste, noise and ozone rules, the Public Liability Insurance, Biological Diversity and National Green Tribunal Acts. 1,270 pages.")

# ── Explosives, petroleum, gas cylinders, pressure vessels, boilers ─────────────────────────────
add("ExplosiveRules2008.pdf", "The Explosives Rules, 2008", "Rules", 2008, columns=True)
add("The Petroleum Rules 2001.pdf", "The Petroleum Rules, 2001", "Rules", 2001)
add("the Petroleum Act 1934.pdf", "The Petroleum Act, 1934", "Act", 1934)
add("4_GSR 384(E)-29.05.2019.pdf", "The Petroleum (Amendment) Rules, 2019", "Rules", 2019)
add("the Gas Cylinders Rules 2016.pdf", "The Gas Cylinders Rules, 2016", "Rules", 2016)
add("Gas_Cylinders_Third_Amendment_Rules_2018.pdf", "The Gas Cylinders (Third Amendment) Rules, 2018", "Rules", 2018)
add("Gazette Notification GCR 2024 Draft Hydrogen.pdf", "The Gas Cylinders (Amendment) Rules, 2024 (draft)", "Rules", 2024, status="draft")
add("Draft GCR Third Amendment 2026.pdf", "The Gas Cylinders (Amendment) Rules, 2026 (draft)", "Rules", 2026, status="draft", note="The client's caption is 'the Gas Cylinders Rules, 2016 (Amendment)'.")
add("0ff99366dd6f004557b1915d60c02c53.pdf", "The Gas Cylinders (Third Amendment) Rules, 2026", "Rules", 2026, note="The client's caption is 'The Gas Cylinder Third Amendment Rules 2026'.")
add("Ammonium_Nitrate_Rules_2012_English_Version.pdf", "The Ammonium Nitrate Rules, 2012", "Rules", 2012, scanned=True)
add("calcium_carbide_rules_1987.pdf", "The Calcium Carbide Rules, 1987", "Rules", 1987)
add("SMPV RULES 2016.pdf", "The Static and Mobile Pressure Vessels (Unfired) Rules, 2016", "Rules", 2016)
add("SMPV Amendment Rules, 2024.pdf", "The Static and Mobile Pressure Vessels (Unfired) (Amendment) Rules, 2024", "Rules", 2024)
add("The_Boilers_Act,_2025 (1).pdf", "The Boilers Act, 2025", "Act", 2025)
add("INDIAN-BOILER-REGULATION.pdf", "The Indian Boiler Regulations (Indian Boilers Act, 1923)", "Regulations", 1923, scanned=True,
    note="The client's caption is 'Indian Boiler Registration and the Boilers Act, 1923'.")
add("725cec5be61bfbeba77a86c211f31d08.pdf", "The Boiler Attendants' Rules, 2025", "Rules", 2025)
add("2abedeef6ca07e23fe319af738d250a4.pdf", "The Boiler Attendants' (Amendment) Rules, 2026", "Rules", 2026)

# ── Safety audit standard (reference + the Safety Audit form) ──────────────────────────────────
add("IS14489_2018.pdf", "IS 14489:2018 - Occupational Health and Safety Audit - Code of Practice (First Revision)", "Standard", 2018, book="is14489", note="Bureau of Indian Standards, October 2018. The client sent it as 'Safety Audit'; its annexures are the base of the Safety Audit Report form.")

# the same instrument that the Acts register already holds (from the client's poster list) under a slightly different name: the library fills that entry, it does not add a second one
REGISTER_ALIASES = [
    ("The Code on Social Security, 2020", "Social Security Code, 2020"),
    ("The Gas Cylinders Rules, 2016", "Gas Cylinder Rules, 2016"),
    ("The Textiles Committee Act, 1963", "Textile Committee Act, 1963"),
    ("The Tamil Nadu Tax on Professions, Trades, Callings and Employments Act, 1992", "Tamil Nadu Tax on Professions, Trades, Callings and Employments Act, 1992 (Profession Tax)"),
    ("The Chemicals (Management and Safety) Rules, 2020", "Indian Chemical (Management and Safety) Rules, 2020"),
    ("The Hazardous and Other Wastes (Management and Transboundary Movement) Rules, 2016", "Hazardous Waste Management Rules, 2016"),
    ("The Plastic Waste Management Rules, 2016 (as amended in 2018)", "Plastic Waste Management Rules, 2016"),
    ("The Manufacture, Storage and Import of Hazardous Chemical (Amendment) Rules, 2000", "Manufacture, Storage and Import of Hazardous Chemicals Act / Rules, 2000"),
    ("The Motor Vehicles (Amendment) Act, 2019", "Motor Vehicles Act, 1988 (Amendment Act, 2019)"),
]

BY_FILE = {}
for e in E:
    BY_FILE.setdefault(e["file"], []).append(e)

# Things the client's chat lists that are not in the zip (to be asked for again)
MISSING = [
    "THE EMPLOYMENT EXCHANGES (COMPULSORY NOTIFICATION OF VACANCIES) AMENDMENT 2013 (Bill Text_8.pdf, 10 pages)",
    "THE CODE ON WAGES, 2019 (c328da14bbb15fc4ad571dc33e7a4ab3 (1).pdf, 29 pages)",
    "THE UNORGANISED WORKERS' SOCIAL SECURITY ACT, 2008 (the-unorganised-workers-social-security-act,-2008 (1).pdf, 8 pages)",
    "The Payment of Wages (Procedure) Rules, 1937 (8 pages)",
    "THE PAYMENT OF WAGES (AMENDMENT) ACT, 2005 (7 pages)",
    "THE PAYMENT OF BONUS (AMENDMENT) ACT, 2015 (2 pages)",
    "Industrial Employment (Standing Orders) Tamil Nadu Amendment Act, 2016 (16egg153.pdf, 6 pages)",
    "Explosives Act 1884 (Explosive_Act_1884.pdf, 10 pages)",
    "THE INDIAN BOILERS (AMENDMENT) ACT, 2007 (the-indian-boilers-amendment-act-2007 (1).pdf, 13 pages)",
    "the Indian Boiler (Second Amendment) Regulations, 2006 (13 pages)",
    "RULES FOR TAMIL NADU BOILER SERVICE (PWD_boiler_Servicerules.pdf, 6 pages)",
    "The Bureau of Indian Standards Rules, 1987 (bureau-of-indian-standard-act-1986.pdf, 13 pages)",
    "The Bureau of Indian Standards Act, 1986 (bureau-of-indian-standard-act-1986.pdf, 13 pages)",
    "THE MOTOR VEHICLES (AMENDMENT) ACT, 2025 (the Motor Vehicles (Amendment) Act, 2025..pdf, 12 pages)",
    "The Sales Promotion Employees (Conditions of Service) Act, 1976 (sales-promotion-employees-act-1976.pdf)",
    "THE TAMIL NADU LIFTS RULES, 1997 (16 pages)",
    "Environmental Impact Assessment Notification (EIA Notification.pdf, 68 pages: the zip only has the 72-page EIA_Notification_2006.pdf)",
]
