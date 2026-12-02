"""The sample unit of the Water Audit Report front page: M/s. Sample Knitting Private Limited, Tiruppur (made up for the demo and for scripts/verify-water-audit-front-page.py).

VALUES are the form's fields by key, TABLES its table rows by table key; both are what the auditor's submission API takes (`PUT /api/auditor/submissions/<id>` with
{"values": VALUES, "table_rows": TABLES}). The figures are the ones of the client's one-page dashboard, so the front page of the PDF reads like the client's sample.
"""

YEAR_ROWS = [("FY 21-22", 280), ("FY 22-23", 300), ("FY 23-24", 315), ("FY 24-25", 320)]
VALUES = {
    "report_title": "Water Audit Report", "period": "March 2025", "prepared_by": "NextGen Socio and Enviro Advisors", "guidelines": "CGWA, Ministry of Jal Shakti",
    "facility_unit_name": "Sample Knitting Private Limited", "audit_date": "2025-03-20", "project_name": "Sample Knitting Private Limited", "district_state": "Tiruppur, Tamil Nadu",
    "audit_period": "Apr 2024 - Mar 2025", "audit_team": "Water audit team",
    "summary": "<p>The water audit identifies current water usage, recycling practices and conservation opportunities. The focus is on improving water use efficiency, reducing losses and ensuring regulatory compliance.</p>",
    "industry_profile": "<p>The plant manufactures knitted fabrics using yarn, dyeing and finishing processes. The water is used for process, utilities, cooling and domestic purposes.</p>",
    "total_consumption": 116800, "recycled": 65700, "saving_potential": 17520, "water_cost": 115,
    "scope": ["Water sources and their metering", "Water balance (inflow and outflow)", "Pump performance evaluation", "Implementation plan"],
}
TABLES = {
    "process_steps": [{"step": s} for s in ("Yarn", "Knitting", "Dyeing", "Finishing", "Packing")],
    "instruments": [{"instrument": "Flow meter", "model": "Ultrasonic", "parameter": "Flow", "calibrated": "Yes"}, {"instrument": "Pressure gauge", "parameter": "Pressure", "calibrated": "Yes"},
                    {"instrument": "Water quality meter", "parameter": "pH, TDS", "calibrated": "Yes"}],
    "trends": [{"year": y, "month": "", "domestic": 0, "industrial": kld * 365, "dust": 0} for y, kld in YEAR_ROWS],
    "sources": [{"source": "Groundwater", "kind": "Ground water (bore well / tube well)", "capacity": 150, "used": 120, "metered": "Yes"}, {"source": "Municipal supply", "kind": "Municipal supply", "capacity": 100, "used": 100, "metered": "Yes"},
                {"source": "Treated reuse", "kind": "Treated waste water", "capacity": 80, "used": 80, "metered": "Yes"}, {"source": "Rainwater harvesting", "kind": "Rain water", "capacity": 20, "used": 20, "metered": "No"}],
    "balance": [{"item": "Inflow - ground water", "quantity": 120}, {"item": "Inflow - other", "quantity": 200}, {"item": "Outflow - process", "quantity": 180}, {"item": "Outflow - plantation", "quantity": 60},
                {"item": "Outflow - domestic", "quantity": 20}, {"item": "Outflow - evaporation", "quantity": 36}],
    "water_recommendations": [{"recommendation": "Repair leaks", "saving": 4380, "saving_value": 450000, "cost": 300000, "priority": "High"},
                              {"recommendation": "Upgrade to high efficiency pumps", "saving": 2920, "saving_value": 300000, "cost": 250000, "priority": "Medium"},
                              {"recommendation": "Optimise cooling tower cycles", "saving": 3650, "saving_value": 380000, "cost": 280000, "priority": "Medium"},
                              {"recommendation": "Increase treated water reuse", "saving": 6570, "saving_value": 670000, "cost": 800000, "priority": "High"},
                              {"recommendation": "Rainwater harvesting", "saving": 2190, "saving_value": 220000, "cost": 310000, "priority": "Low"}],
    "treatment_units": [{"unit": "ETP", "capacity": 100, "treated": 100}, {"unit": "STP", "capacity": 50, "treated": 50}, {"unit": "RO plant", "capacity": 30, "treated": 30}],
    "reuse": [{"use": "Process reuse", "quantity": 100}, {"use": "Gardening and greenbelt", "quantity": 40}, {"use": "Cooling tower make-up", "quantity": 40}],
    "specific": [{"year": "FY 24-25", "production": 5200, "water": 116800}],
    "implementation": [{"action": "Flow meter calibration", "owner": "Maintenance", "timeline": "30 Jun 2025", "status": "In progress"}, {"action": "Install groundwater level monitoring", "owner": "Environment", "timeline": "31 Jul 2025", "status": "Open"},
                       {"action": "Repair distribution leaks", "owner": "Maintenance", "timeline": "15 Aug 2025", "status": "Open"}],
}
