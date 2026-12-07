"""12 preloaded sample tickets: 2 per component, varied severities.

`expected_component` / `expected_severity` are the "answer key" used by the
Validation page to score live AI results against the success criteria.
"""
from datetime import datetime, timedelta

from classifier import TEAM_MAP, build_ticket

# (title, description, component, severity, confidence, summary, reasoning, status, hours_ago)
_RAW = [
    ("Cannot log in after password reset",
     "I reset my password this morning but the new one is rejected on my laptop. I can still use my phone. Only affects me.",
     "Authentication", "Medium", 94, "User cannot log in on laptop after a password reset.",
     ["Credential problem after reset", "Single user affected", "Workaround exists via phone"], "Open", 70),
    ("MFA codes not arriving for Sales team",
     "Since noon none of the sales reps (about 15 people) receive their MFA text codes. They cannot sign in to the CRM and have calls booked all afternoon.",
     "Authentication", "High", 90, "MFA codes not delivered to the sales team, blocking CRM access.",
     ["MFA delivery failure blocks sign-in", "Roughly 15 users affected", "No workaround and client calls at risk"], "In Progress", 52),
    ("Duplicate charge on March invoice",
     "We were billed twice for our March subscription (invoice #4471). Please refund the duplicate payment.",
     "Billing", "Medium", 91, "Customer double-charged on the March subscription invoice.",
     ["Duplicate payment on a single invoice", "Financial impact limited to one account", "Refund request"], "Open", 48),
    ("Request copy of last year's invoices",
     "Could someone send me PDF copies of all 2025 invoices for our audit next month? No rush.",
     "Billing", "Low", 96, "Request for copies of 2025 invoices for an audit.",
     ["Routine information request", "No urgency stated", "No business impact"], "Resolved", 120),
    ("VPN outage affecting accounting department",
     "Nobody in accounting can connect to the VPN since 8am. They cannot reach the finance server and month-end close is today.",
     "Network and Connectivity", "Critical", 92, "VPN outage affecting the accounting department.",
     ["VPN access unavailable", "Multiple users affected", "Business operations impacted"], "In Progress", 6),
    ("Wi-Fi seems slow sometimes",
     "The internet is slow now and then, mostly in the afternoons. Not sure if it's the Wi-Fi or something else.",
     "Network and Connectivity", "Medium", 74, "Intermittent slowness reported, cause unclear.",
     ["Symptoms are intermittent and vague", "Unclear whether Wi-Fi or upstream", "Scope and users affected unknown"], "Needs Review", 30),
    ("Ransom note on file server, files encrypted",
     "A text file demanding Bitcoin appeared on the shared file server and documents now have strange extensions and won't open. Several departments use this share.",
     "Security", "Critical", 97, "Probable ransomware infection encrypting files on the shared file server.",
     ["Active security incident", "Multiple departments depend on the server", "Immediate containment needed"], "In Progress", 3),
    ("Employee clicked a phishing link and entered password",
     "A user in HR received an email pretending to be payroll, clicked the link and typed in their password. They have already changed it.",
     "Security", "High", 88, "Employee entered credentials on a phishing page.",
     ["Possible credential compromise", "Single user but potential for lateral access", "Needs investigation by security"], "Open", 20),
    ("Laptop screen cracked",
     "I dropped my laptop and the screen is cracked in the corner. It still works but the crack is spreading. I can use a spare monitor for now.",
     "Hardware", "Medium", 93, "Laptop screen physically damaged but device still usable.",
     ["Physical damage to a single device", "Device usable with an external monitor", "Replacement or repair needed"], "Open", 40),
    ("Request for a second monitor",
     "Would it be possible to get a second monitor for my desk? It would help with my spreadsheets.",
     "Hardware", "Low", 95, "Request for an additional monitor.",
     ["Equipment request, not a fault", "No operational impact", "No urgency"], "Resolved", 100),
    ("ERP system down for all warehouse staff",
     "The ERP application shows a 500 error for everyone at the warehouse and shipping dock. Orders cannot be picked or shipped.",
     "Software", "Critical", 90, "ERP outage preventing warehouse operations.",
     ["Business-critical application unavailable", "All warehouse staff affected", "Shipping and order fulfillment halted"], "In Progress", 2),
    ("App is acting weird since the update",
     "Ever since the update last night the app is acting weird and sometimes doesn't do what I click.",
     "Software", "Medium", 68, "Application behaving unexpectedly after an update.",
     ["Application and symptoms not specified", "Appears tied to a recent update", "Impact and scope unclear"], "Needs Review", 12),
]


def get_sample_tickets() -> list[dict]:
    now = datetime.now()
    tickets = []
    for i, (title, desc, comp, sev, conf, summary, reasoning, status, hours) in enumerate(_RAW, start=1):
        result = {
            "summary": summary, "component": comp, "severity": sev,
            "routing_team": TEAM_MAP[comp], "confidence": conf,
            "reasoning": reasoning, "needs_clarification": False,
            "clarification_questions": [],
        }
        t = build_ticket(f"TF-{1000 + i}", title, desc, result,
                         created_at=now - timedelta(hours=hours), source="sample",
                         engine="sample data")
        # A flagged ticket stays in review regardless of the sample status.
        if not t["review_reason"]:
            t["status"] = status
        t["expected_component"], t["expected_severity"] = comp, sev
        tickets.append(t)
    return tickets
