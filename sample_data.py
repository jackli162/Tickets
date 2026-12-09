"""Preloaded sample tickets (24).

TF-1001 to TF-1012 are the original samples ("original" set); TF-1013 to TF-1024
are the team's test tickets ("team" set). Ticket IDs are assigned in list order.

HOW TO EDIT: change, add or delete entries in SAMPLES, save, then click
"Reset demo data" in the app sidebar.

Fields:
  title, description : the ticket text
  component          : Authentication, Billing, Network and Connectivity, Security, Hardware, Software, or Other
  severity           : Critical, High, Medium or Low
  confidence         : 0-100 (80+ = CLASSIFIED, 50-79 = CLARIFICATION, below 50 = MANUAL REVIEW)
  summary, reasoning : the preloaded AI summary and 3 justification bullets
  outcome            : "CLASSIFIED", "CLARIFICATION" or "MANUAL REVIEW"  (also the Validation answer key)
  questions          : clarification questions (only used when outcome is "CLARIFICATION")
  status             : Open, In Progress or Resolved (ignored for tickets that go to review)
  hours_ago          : how long ago the ticket was created
  test_set           : "original" or "team" (used by the Validation page)

For CLASSIFIED tickets, component and severity are also the Validation answer key.
For CLARIFICATION / MANUAL REVIEW tickets they are only a preliminary, unconfirmed guess.
"""
from datetime import datetime, timedelta

from classifier import TEAM_MAP, build_ticket

SAMPLES = [
    {
        'title': 'Cannot log in after password reset',
        'description': ('I reset my password this morning but the new one is rejected on my laptop. I can still use '
 'my phone. Only affects me.'),
        'component': 'Authentication',
        'severity': 'Medium',
        'confidence': 94,
        'summary': 'User cannot log in on laptop after a password reset.',
        'reasoning': ['Credential problem after reset', 'Single user affected', 'Workaround exists via phone'],
        'outcome': 'CLASSIFIED',
        'questions': [],
        'status': 'Open',
        'hours_ago': 70,
        'test_set': 'original',
    },
    {
        'title': 'MFA codes not arriving for Sales team',
        'description': ('Since noon none of the sales reps (about 15 people) receive their MFA text codes. They '
 'cannot sign in to the CRM and have calls booked all afternoon.'),
        'component': 'Authentication',
        'severity': 'High',
        'confidence': 90,
        'summary': 'MFA codes not delivered to the sales team, blocking CRM access.',
        'reasoning': ['MFA delivery failure blocks sign-in', 'Roughly 15 users affected',
 'No workaround and client calls at risk'],
        'outcome': 'CLASSIFIED',
        'questions': [],
        'status': 'In Progress',
        'hours_ago': 52,
        'test_set': 'original',
    },
    {
        'title': 'Duplicate charge on March invoice',
        'description': ('We were billed twice for our March subscription (invoice #4471). Please refund the duplicate '
 'payment.'),
        'component': 'Billing',
        'severity': 'Medium',
        'confidence': 91,
        'summary': 'Customer double-charged on the March subscription invoice.',
        'reasoning': ['Duplicate payment on a single invoice', 'Financial impact limited to one account',
 'Refund request'],
        'outcome': 'CLASSIFIED',
        'questions': [],
        'status': 'Open',
        'hours_ago': 48,
        'test_set': 'original',
    },
    {
        'title': "Request copy of last year's invoices",
        'description': 'Could someone send me PDF copies of all 2025 invoices for our audit next month? No rush.',
        'component': 'Billing',
        'severity': 'Low',
        'confidence': 96,
        'summary': 'Request for copies of 2025 invoices for an audit.',
        'reasoning': ['Routine information request', 'No urgency stated', 'No business impact'],
        'outcome': 'CLASSIFIED',
        'questions': [],
        'status': 'Resolved',
        'hours_ago': 120,
        'test_set': 'original',
    },
    {
        'title': 'VPN outage affecting accounting department',
        'description': ('Nobody in accounting can connect to the VPN since 8am. They cannot reach the finance server '
 'and month-end close is today.'),
        'component': 'Network and Connectivity',
        'severity': 'Critical',
        'confidence': 92,
        'summary': 'VPN outage affecting the accounting department.',
        'reasoning': ['VPN access unavailable', 'Multiple users affected', 'Business operations impacted'],
        'outcome': 'CLASSIFIED',
        'questions': [],
        'status': 'In Progress',
        'hours_ago': 6,
        'test_set': 'original',
    },
    {
        'title': 'Wi-Fi seems slow sometimes',
        'description': ("The internet is slow now and then, mostly in the afternoons. Not sure if it's the Wi-Fi or "
 'something else.'),
        'component': 'Network and Connectivity',
        'severity': 'Medium',
        'confidence': 74,
        'summary': 'Intermittent slowness reported, cause unclear.',
        'reasoning': ['Symptoms are intermittent and vague', 'Unclear whether Wi-Fi or upstream',
 'Scope and users affected unknown'],
        'outcome': 'CLARIFICATION',
        'questions': ['Is the slowness on Wi-Fi, a wired connection, or both?',
 'Which sites or systems are slow, and at what times of day?',
 'Are coworkers experiencing the same slowness?'],
        'status': 'Needs Review',
        'hours_ago': 30,
        'test_set': 'original',
    },
    {
        'title': 'Ransom note on file server, files encrypted',
        'description': ('A text file demanding Bitcoin appeared on the shared file server and documents now have '
 "strange extensions and won't open. Several departments use this share."),
        'component': 'Security',
        'severity': 'Critical',
        'confidence': 97,
        'summary': 'Probable ransomware infection encrypting files on the shared file server.',
        'reasoning': ['Active security incident', 'Multiple departments depend on the server',
 'Immediate containment needed'],
        'outcome': 'CLASSIFIED',
        'questions': [],
        'status': 'In Progress',
        'hours_ago': 3,
        'test_set': 'original',
    },
    {
        'title': 'Employee clicked a phishing link and entered password',
        'description': ('A user in HR received an email pretending to be payroll, clicked the link and typed in their '
 'password. They have already changed it.'),
        'component': 'Security',
        'severity': 'High',
        'confidence': 88,
        'summary': 'Employee entered credentials on a phishing page.',
        'reasoning': ['Possible credential compromise', 'Single user but potential for lateral access',
 'Needs investigation by security'],
        'outcome': 'CLASSIFIED',
        'questions': [],
        'status': 'Open',
        'hours_ago': 20,
        'test_set': 'original',
    },
    {
        'title': 'Laptop screen cracked',
        'description': ('I dropped my laptop and the screen is cracked in the corner. It still works but the crack is '
 'spreading. I can use a spare monitor for now.'),
        'component': 'Hardware',
        'severity': 'Medium',
        'confidence': 93,
        'summary': 'Laptop screen physically damaged but device still usable.',
        'reasoning': ['Physical damage to a single device', 'Device usable with an external monitor',
 'Replacement or repair needed'],
        'outcome': 'CLASSIFIED',
        'questions': [],
        'status': 'Open',
        'hours_ago': 40,
        'test_set': 'original',
    },
    {
        'title': 'Request for a second monitor',
        'description': 'Would it be possible to get a second monitor for my desk? It would help with my spreadsheets.',
        'component': 'Hardware',
        'severity': 'Low',
        'confidence': 95,
        'summary': 'Request for an additional monitor.',
        'reasoning': ['Equipment request, not a fault', 'No operational impact', 'No urgency'],
        'outcome': 'CLASSIFIED',
        'questions': [],
        'status': 'Resolved',
        'hours_ago': 100,
        'test_set': 'original',
    },
    {
        'title': 'ERP system down for all warehouse staff',
        'description': ('The ERP application shows a 500 error for everyone at the warehouse and shipping dock. '
 'Orders cannot be picked or shipped.'),
        'component': 'Software',
        'severity': 'Critical',
        'confidence': 90,
        'summary': 'ERP outage preventing warehouse operations.',
        'reasoning': ['Business-critical application unavailable', 'All warehouse staff affected',
 'Shipping and order fulfillment halted'],
        'outcome': 'CLASSIFIED',
        'questions': [],
        'status': 'In Progress',
        'hours_ago': 2,
        'test_set': 'original',
    },
    {
        'title': 'App is acting weird since the update',
        'description': ("Ever since the update last night the app is acting weird and sometimes doesn't do what I "
 'click.'),
        'component': 'Software',
        'severity': 'Medium',
        'confidence': 68,
        'summary': 'Application behaving unexpectedly after an update.',
        'reasoning': ['Application and symptoms not specified', 'Appears tied to a recent update',
 'Impact and scope unclear'],
        'outcome': 'CLARIFICATION',
        'questions': ['Which application is affected?', 'What does the app do (or fail to do) when you click?',
 'Are other people using the app having the same issue?'],
        'status': 'Needs Review',
        'hours_ago': 12,
        'test_set': 'original',
    },
    {
        'title': 'Unexpected extra charge on monthly invoice',
        'description': ("I noticed an extra charge on our latest monthly invoice that doesn't match what we agreed to "
 'pay.'),
        'component': 'Billing',
        'severity': 'Medium',
        'confidence': 86,
        'summary': ('Customer reports an extra charge on the latest monthly invoice that differs from the agreed '
 'price.'),
        'reasoning': ['Incorrect charge on a billing record points to Billing',
 "Limited to one account's invoice; operations continue",
 'Needs billing review but no urgent business risk'],
        'outcome': 'CLASSIFIED',
        'questions': [],
        'status': 'Open',
        'hours_ago': 18,
        'test_set': 'team',
    },
    {
        'title': 'Entire office lost network access',
        'description': ('Our entire office has lost network access, and employees cannot access shared drives or '
 'online systems.'),
        'component': 'Network and Connectivity',
        'severity': 'Critical',
        'confidence': 95,
        'summary': 'Office-wide network outage preventing access to shared drives and online systems.',
        'reasoning': ['Network outage affecting the whole office',
 'All employees are blocked from shared drives and online systems',
 'Critical business operations cannot continue'],
        'outcome': 'CLASSIFIED',
        'questions': [],
        'status': 'In Progress',
        'hours_ago': 1,
        'test_set': 'team',
    },
    {
        'title': 'Cannot sign in to work account',
        'description': ("I'm having trouble accessing my work account. It was working before, but now it won't let me "
 'sign in.'),
        'component': 'Authentication',
        'severity': 'Medium',
        'confidence': 65,
        'summary': 'Requester can no longer sign in to their work account; cause and scope unknown.',
        'reasoning': ['Sign-in failure suggests Authentication, but no error or application is given',
 'Number of affected users and impact are not stated',
 'Clarification needed before a reliable recommendation'],
        'outcome': 'CLARIFICATION',
        'questions': ['What error message appears when you try to sign in?',
 'Which account or application are you trying to access?', 'Is anyone else unable to sign in?'],
        'status': 'Open',
        'hours_ago': 9,
        'test_set': 'team',
    },
    {
        'title': 'Invoice amount looks different than usual',
        'description': ("Something doesn't look right with our latest invoice. The amount seems different than usual, "
 "but I'm not sure what changed."),
        'component': 'Billing',
        'severity': 'Medium',
        'confidence': 55,
        'summary': 'Requester believes the latest invoice amount differs from usual but cannot say why.',
        'reasoning': ['Invoice discrepancy suggests Billing', 'No invoice, amount or expected value is identified',
 'Impact cannot be judged without more detail'],
        'outcome': 'CLARIFICATION',
        'questions': ['Which invoice (number or date) looks different?',
 'What amount did you expect, and what amount is shown?'],
        'status': 'Open',
        'hours_ago': 15,
        'test_set': 'team',
    },
    {
        'title': 'Slow connection and intermittent access problems',
        'description': ("I've been having some connection problems at work. Things are loading slowly, and sometimes "
 "I can't access what I need."),
        'component': 'Network and Connectivity',
        'severity': 'Medium',
        'confidence': 60,
        'summary': 'Requester reports slow loading and intermittent access with no further detail.',
        'reasoning': ['Slow loading and dropped access suggest a network issue',
 'Could also be a device or application problem',
 'Scope, affected systems and connection type are unknown'],
        'outcome': 'CLARIFICATION',
        'questions': ['Are you on Wi-Fi or a wired connection?', 'Which sites or systems are slow or unreachable?',
 'Are coworkers having the same problem?'],
        'status': 'Open',
        'hours_ago': 8,
        'test_set': 'team',
    },
    {
        'title': 'Suspicious email asking to verify account via link',
        'description': ("I received an email asking me to verify my work account through a link. The sender's email "
 "address looks unusual, and I don't recognize the company. I haven't clicked the link."),
        'component': 'Security',
        'severity': 'Medium',
        'confidence': 90,
        'summary': 'Requester received a suspected phishing email and did not click the link.',
        'reasoning': ['Unfamiliar sender and a verification link indicate phishing',
 'No link was clicked, so no confirmed compromise',
 'Security should review and block the sender, but there is no immediate impact'],
        'outcome': 'CLASSIFIED',
        'questions': [],
        'status': 'Open',
        'hours_ago': 5,
        'test_set': 'team',
    },
    {
        'title': 'Unusual activity on work account',
        'description': ("I've noticed some unusual activity on my work account recently. I'm not sure if it's "
 'something I should be concerned about.'),
        'component': 'Security',
        'severity': 'High',
        'confidence': 45,
        'summary': 'Requester reports unexplained activity on their work account with no details.',
        'reasoning': ['Possible unauthorized access, but no evidence or details are given',
 'Could involve Security or Authentication, and the scope is unknown',
 'Suspected security issue with unclear scope needs immediate technician attention'],
        'outcome': 'MANUAL REVIEW',
        'questions': [],
        'status': 'Open',
        'hours_ago': 4,
        'test_set': 'team',
    },
    {
        'title': 'Laptop overheating with loud fan and slow performance',
        'description': ('My work laptop has been getting unusually hot, and the fan is running loudly even when I '
 'only have a few programs open. It has also started running slower than normal.'),
        'component': 'Hardware',
        'severity': 'Medium',
        'confidence': 82,
        'summary': 'Work laptop runs hot with a loud fan and reduced performance.',
        'reasoning': ['Excess heat and constant fan noise point to overheating hardware',
 'Single user; work can continue but performance is degraded',
 'A software cause is possible but is not indicated by the ticket'],
        'outcome': 'CLASSIFIED',
        'questions': [],
        'status': 'Open',
        'hours_ago': 26,
        'test_set': 'team',
    },
    {
        'title': 'Work program not responding properly',
        'description': ("The program I use for work hasn't been working properly lately. Some features don't seem to "
 "respond, and I'm not sure what's causing the problem."),
        'component': 'Software',
        'severity': 'Medium',
        'confidence': 60,
        'summary': 'Requester reports a work program with unresponsive features and an unknown cause.',
        'reasoning': ['Unresponsive features suggest a Software issue',
 'Program name, error and recent changes are not given',
 'Number of affected users and impact are unknown'],
        'outcome': 'CLARIFICATION',
        'questions': ['Which program is affected?',
 'What happens when you use the features that do not respond? Is any error shown?',
 'Are other people having the same problem?'],
        'status': 'Open',
        'hours_ago': 7,
        'test_set': 'team',
    },
    {
        'title': 'Verification code not received at sign-in',
        'description': ("I can enter my work password successfully, but I'm not receiving the verification code "
 'needed to finish signing in. This has been happening since this morning.'),
        'component': 'Authentication',
        'severity': 'Medium',
        'confidence': 90,
        'summary': 'Requester cannot finish signing in because verification codes are not arriving.',
        'reasoning': ['Verification code failure is a multi-factor authentication issue',
 'Single user blocked from signing in since this morning',
 'No workaround is mentioned, but only one user is affected'],
        'outcome': 'CLASSIFIED',
        'questions': [],
        'status': 'Open',
        'hours_ago': 3,
        'test_set': 'team',
    },
    {
        'title': 'External monitor flickering on and off',
        'description': ('My external monitor has been flickering on and off recently. Sometimes the screen goes back '
 'to normal, but it keeps happening.'),
        'component': 'Hardware',
        'severity': 'Low',
        'confidence': 82,
        'summary': 'External monitor flickers intermittently but recovers.',
        'reasoning': ['Flickering display points to a defective peripheral or cable',
 'Single user, and the screen recovers on its own', 'Minor disruption with no urgency'],
        'outcome': 'CLASSIFIED',
        'questions': [],
        'status': 'Open',
        'hours_ago': 30,
        'test_set': 'team',
    },
    {
        'title': 'Saved schedules freeze after application update',
        'description': ('I can no longer open saved schedules after updating our scheduling application yesterday. '
 'The application opens normally but when I select a saved schedule, it freezes and stops '
 'responding. The other employees in my department are also experiencing the same problem.'),
        'component': 'Software',
        'severity': 'High',
        'confidence': 94,
        'summary': ("Saved schedules freeze the scheduling application for a whole department after yesterday's "
 'update.'),
        'reasoning': ['The failure began after a software update',
 'Multiple employees in the department are affected',
 'A core function is unusable, causing significant disruption'],
        'outcome': 'CLASSIFIED',
        'questions': [],
        'status': 'In Progress',
        'hours_ago': 2,
        'test_set': 'team',
    },
]


def get_sample_tickets() -> list[dict]:
    now = datetime.now()
    tickets = []
    for i, s in enumerate(SAMPLES, start=1):
        result = {
            "summary": s["summary"], "component": s["component"], "severity": s["severity"],
            "routing_team": TEAM_MAP[s["component"]], "confidence": s["confidence"],
            "reasoning": s["reasoning"],
            "needs_clarification": s["outcome"] == "CLARIFICATION",
            "clarification_questions": s["questions"] if s["outcome"] == "CLARIFICATION" else [],
        }
        t = build_ticket(f"TF-{1000 + i}", s["title"], s["description"], result,
                         created_at=now - timedelta(hours=s["hours_ago"]), source="sample",
                         engine="sample data")
        if s["outcome"] == "MANUAL REVIEW" and not t["review_reason"]:
            t["review_reason"], t["assigned_team"], t["status"] = "Manual review required", "Manual Review", "Needs Review"
        if not t["review_reason"]:
            t["status"] = s["status"]
        t["expected_component"], t["expected_severity"] = s["component"], s["severity"]
        t["expected_outcome"], t["test_set"] = s["outcome"], s["test_set"]
        tickets.append(t)
    return tickets