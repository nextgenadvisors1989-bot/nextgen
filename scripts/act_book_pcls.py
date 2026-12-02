"""Pollution Control Law Series (the 'Green Book' of the Central Pollution Control Board, seventh edition, 2021): the Acts, Rules and notifications of the book, in the order of
the book, one chapter for each instrument (the pages of each come from the title pages of the book)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import act_books as B  # noqa: E402
import act_parser_generic as P  # noqa: E402

# (first page, last page, title, how: act = an Act or Rules with sections, notify = notifications, schedules and schemes without sections, unit of the instrument)
PARTS = [
    (18, 53, "THE WATER (PREVENTION AND CONTROL OF POLLUTION) ACT, 1974 [Act No. 6 of 1974] (as amended to date)", "act", "Section"),
    (54, 87, "THE WATER (PREVENTION AND CONTROL OF POLLUTION) RULES, 1975 (as amended to date)", "act", "Rule"),
    (88, 93, "THE CENTRAL BOARD FOR THE PREVENTION AND CONTROL OF WATER POLLUTION (PROCEDURE FOR TRANSACTION OF BUSINESS) RULES, 1975", "act", "Rule"),
    (94, 123, "NOTIFICATIONS UNDER THE WATER (PREVENTION AND CONTROL OF POLLUTION) ACT, 1974", "notify", None),
    (124, 151, "THE AIR (PREVENTION AND CONTROL OF POLLUTION) ACT, 1981 [Act No. 14 of 1981] (as amended to date)", "act", "Section"),
    (152, 167, "THE AIR (PREVENTION AND CONTROL OF POLLUTION) RULES, 1982 (as amended to date)", "act", "Rule"),
    (168, 191, "THE AIR (PREVENTION AND CONTROL OF POLLUTION) (UNION TERRITORIES) RULES, 1983 (as amended to date)", "act", "Rule"),
    (192, 199, "NOTIFICATIONS UNDER THE AIR (PREVENTION AND CONTROL OF POLLUTION) ACT, 1981", "notify", None),
    (200, 213, "THE ENVIRONMENT (PROTECTION) ACT, 1986 (as amended to date)", "act", "Section"),
    (214, 295, "NOTIFICATIONS UNDER THE ENVIRONMENT (PROTECTION) ACT, 1986 (as amended to date)", "notify", None),
    (296, 455, "THE ENVIRONMENT (PROTECTION) RULES, 1986 (as amended to date)", "act", "Rule"),
    (456, 523, "NOTIFICATIONS UNDER THE ENVIRONMENT (PROTECTION) RULES, 1986 (as amended to date)", "notify", None),
    (524, 585, "COASTAL REGULATION ZONE (CRZ) NOTIFICATION (as amended to date)", "notify", None),
    (586, 685, "ENVIRONMENT IMPACT ASSESSMENT NOTIFICATION, 2006 (as amended to date)", "notify", None),
    (686, 747, "THE HAZARDOUS AND OTHER WASTES (MANAGEMENT AND TRANSBOUNDARY MOVEMENT) RULES, 2016 (as amended to date)", "act", "Rule"),
    (748, 773, "THE MANUFACTURE, USE, IMPORT, EXPORT AND STORAGE OF HAZARDOUS MICRO-ORGANISMS GENETICALLY ENGINEERED ORGANISMS OR CELLS RULES, 1989 (as amended to date)", "act", "Rule"),
    (774, 821, "THE MANUFACTURE, STORAGE AND IMPORT OF HAZARDOUS CHEMICAL RULES, 1989 (as amended to date)", "act", "Rule"),
    (822, 861, "THE BIO-MEDICAL WASTE MANAGEMENT RULES, 2016 (as amended to date)", "act", "Rule"),
    (862, 903, "THE SOLID WASTE MANAGEMENT RULES, 2016 (as amended to date)", "act", "Rule"),
    (904, 925, "THE BATTERIES (MANAGEMENT AND HANDLING) RULES, 2001 (as amended to date)", "act", "Rule"),
    (926, 961, "E-WASTE (MANAGEMENT) RULES, 2016 (as amended to date)", "act", "Rule"),
    (962, 979, "THE PLASTIC WASTE MANAGEMENT RULES, 2016 (as amended to date)", "act", "Rule"),
    (980, 995, "THE CONSTRUCTION AND DEMOLITION WASTE MANAGEMENT RULES, 2016", "act", "Rule"),
    (996, 1003, "THE NOISE POLLUTION (REGULATION AND CONTROL) RULES, 2000 (as amended to date)", "act", "Rule"),
    (1004, 1065, "THE OZONE DEPLETING SUBSTANCES (REGULATION AND CONTROL) RULES, 2000 (as amended to date)", "act", "Rule"),
    (1066, 1101, "THE CHEMICAL ACCIDENTS (EMERGENCY PLANNING, PREPAREDNESS AND RESPONSE) RULES, 1996 (as amended to date)", "act", "Rule"),
    (1102, 1111, "SCHEME ON LABELLING OF ENVIRONMENT FRIENDLY PRODUCTS (ECO MARK)", "notify", None),
    (1112, 1115, "THE REGULATION OF LEAD CONTENTS IN HOUSEHOLD AND DECORATIVE PAINTS RULES, 2016", "act", "Rule"),
    (1116, 1123, "THE REGULATION OF POLYCHLORINATED BIPHENYLS ORDER, 2016", "act", "Rule"),
    (1124, 1135, "WETLANDS (CONSERVATION AND MANAGEMENT) RULES, 2017", "act", "Rule"),
    (1136, 1141, "THE REGULATION OF PERSISTENT ORGANIC POLLUTANTS RULES, 2018", "act", "Rule"),
    (1142, 1170, "THE PUBLIC LIABILITY INSURANCE ACT, 1991 [No. 6 of 1991] (as amended to date)", "act", "Section"),
    (1171, 1178, "THE PUBLIC LIABILITY INSURANCE RULES, 1991 (as amended to date)", "act", "Rule"),
    (1179, 1204, "THE BIOLOGICAL DIVERSITY ACT, 2002 (as amended to date)", "act", "Section"),
    (1205, 1228, "THE BIOLOGICAL DIVERSITY RULES, 2004 (as amended to date)", "act", "Rule"),
    (1229, 1250, "THE NATIONAL GREEN TRIBUNAL ACT, 2010", "act", "Section"),
    (1251, 1270, "THE NATIONAL GREEN TRIBUNAL (PRACTICE AND PROCEDURE) RULES, 2011 (as amended to date)", "act", "Rule"),
]


def build(pages, meta):
    """pages: the page texts of the whole PDF -> (result dict)."""
    T = pages.texts
    nodes, used, qa_parts = [], [], {}
    front = T[1:9]
    used.extend(front)
    body, _ = B.layout_html(front)
    nodes.append(B.node("Chapter", None, "Title page, forewords of the editions and introduction", body))
    for k, (a, b, title, how, unit) in enumerate(PARTS, 1):
        part = T[a - 1:b]
        used.extend(part)
        if how == "act":
            chapter, qa, res = B.act_chapter(part, str(k), title, unit)
            cov = P.coverage(part, res)
            found = qa.get("sections_found", 0)
            if found < 3 or cov["alpha_pct"] < 97.0:
                chapter = B.text_chapter(part, str(k), title, split=False)
                used_as = f"text (only {found} sections found, coverage {cov['alpha_pct']}%)"
            else:
                used_as = f"{found} sections, {qa.get('schedules_found', 0)} schedules/forms, {qa.get('chapters_found', 0)} chapters, coverage {cov['alpha_pct']}%"
        else:
            chapter = B.text_chapter(part, str(k), title, split=True)
            used_as = f"notifications: {len(chapter['children'])} parts"
        qa_parts[title[:80]] = {"pages": f"{a}-{b}", "read as": used_as}
        nodes.append(chapter)
        print(f"   {a:5d}-{b:<5d} {title[:68]:68s} {used_as}")
    notes = ["left out: page 1 (cover), pages 10-17 (the index of the book: the tree is the index)"]
    result = {"act": meta, "nodes": nodes, "book": True, "qa": {"structure": "book", "pages": len(T), "parts": qa_parts, "notes": notes + pages.notes}}
    result["qa"]["coverage"] = P.coverage(used, {"nodes": nodes, "qa": {"toc_lines": []}})
    return result
