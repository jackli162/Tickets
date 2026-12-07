"""Classification engine: Gemini call -> JSON -> validated ticket record."""
from __future__ import annotations

import json
import re
import time
from datetime import datetime

from prompt_template import build_prompt

COMPONENTS = [
    "Authentication", "Billing", "Network and Connectivity",
    "Security", "Hardware", "Software", "Other",
]
SEVERITIES = ["Critical", "High", "Medium", "Low"]
SEVERITY_RANK = {s: i for i, s in enumerate(SEVERITIES)}

TEAM_MAP = {
    "Authentication": "Identity/Authentication Support",
    "Billing": "Billing Support",
    "Network and Connectivity": "Network Support",
    "Security": "Security Operations",
    "Hardware": "Hardware/Endpoint Support",
    "Software": "Application/Software Support",
    "Other": "Manual Review",
}
TEAMS = list(TEAM_MAP.values())
MANUAL_REVIEW = "Manual Review"
CONFIDENCE_THRESHOLD = 80
DEFAULT_MODEL = "gemini-3.5-flash-lite"
FALLBACK_MODELS = ["gemini-3.1-flash-lite", "gemini-3.6-flash"]

# --------------------------------------------------------------------------
# Gemini call
# --------------------------------------------------------------------------
def _extract_json(text: str) -> dict:
    """Parse JSON even if the model wrapped it in code fences."""
    text = (text or "").strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.I)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, flags=re.S)
        if match:
            return json.loads(match.group(0))
        raise


def call_gemini(title: str, description: str, api_key: str, model: str = DEFAULT_MODEL) -> dict:
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key)
    prompt = build_prompt(title, description)
    config = types.GenerateContentConfig(
        response_mime_type="application/json",
        temperature=0.1,
    )
    last_error = None
    for m in [model] + [x for x in FALLBACK_MODELS if x != model]:
        for attempt in range(2):          # retry once per model
            try:
                response = client.models.generate_content(model=m, contents=prompt, config=config)
                return _extract_json(response.text)
            except Exception as e:
                last_error = e
                msg = str(e)
                busy = any(c in msg for c in ("503", "429", "UNAVAILABLE", "RESOURCE_EXHAUSTED"))
                if busy and attempt == 0:
                    time.sleep(1.5)       # brief pause, then retry same model
                    continue
                break                     # not busy (e.g. 404) or retry used: try next model
    raise last_error


# --------------------------------------------------------------------------
# Offline fallback (only used when no API key is configured)
# --------------------------------------------------------------------------
_KEYWORDS = [
    ("Security", ["phish", "ransom", "malware", "breach", "virus", "compromised", "suspicious", "hacked", "encrypted"]),
    ("Authentication", ["password", "log in", "login", "locked out", "mfa", "2fa", "sso", "verification code", "sign in"]),
    ("Billing", ["invoice", "charge", "billing", "refund", "payment", "subscription", "receipt"]),
    ("Network and Connectivity", ["vpn", "wifi", "wi-fi", "internet", "network", "connectivity", "dns"]),
    ("Hardware", ["laptop", "monitor", "keyboard", "mouse", "printer", "screen", "battery", "docking", "hardware"]),
    ("Software", ["excel", "outlook", "crash", "install", "application", "software", "erp", "update", "error"]),
]


def call_offline(title: str, description: str) -> dict:
    """Very simple keyword heuristic so the UI can be demoed without an API key."""
    text = f"{title} {description}".lower()
    scores = {c: sum(k in text for k in kws) for c, kws in _KEYWORDS}
    best, hits = max(scores.items(), key=lambda kv: kv[1])
    if hits == 0 or len(text.split()) < 5:
        return {
            "summary": "Ticket lacks enough detail to classify.",
            "component": "Other", "severity": "Medium", "routing_team": MANUAL_REVIEW,
            "confidence": 30,
            "reasoning": ["No clear device, symptom, or error provided",
                          "Component cannot be determined", "Scope and urgency unknown"],
            "needs_clarification": True,
            "clarification_questions": ["What device is affected?", "What error message is displayed?",
                                       "When did the issue begin?"],
        }
    if any(w in text for w in ["outage", "ransom", "breach", "all users", "entire", "everyone", "down for"]):
        sev = "Critical"
    elif any(w in text for w in ["multiple", "several", "team", "department", "unable to work", "cannot work"]):
        sev = "High"
    elif any(w in text for w in ["request", "how do i", "copy of", "would like", "question"]):
        sev = "Low"
    else:
        sev = "Medium"
    return {
        "summary": title.strip() or "Support ticket",
        "component": best, "severity": sev, "routing_team": TEAM_MAP[best],
        "confidence": min(90, 70 + 6 * hits),
        "reasoning": [f"Keyword match for {best}", f"Impact wording suggests {sev} severity",
                      "Offline heuristic - not an AI result"],
        "needs_clarification": False, "clarification_questions": [],
    }


def classify_ticket(title: str, description: str, api_key: str | None = None,
                    model: str = DEFAULT_MODEL) -> tuple[dict, float, str]:
    """Return (normalized_result, latency_seconds, engine_label)."""
    start = time.perf_counter()
    if api_key:
        raw, engine = call_gemini(title, description, api_key, model), model
    else:
        raw, engine = call_offline(title, description), "offline-heuristic"
    return normalize(raw), round(time.perf_counter() - start, 2), engine


# --------------------------------------------------------------------------
# Normalization & routing rules
# --------------------------------------------------------------------------
def _match(value, options, default):
    v = str(value or "").strip().lower().replace("&", "and")
    for o in options:
        if o.lower() == v:
            return o
    return default


def normalize(raw: dict) -> dict:
    component = _match(raw.get("component"), COMPONENTS, "Other")
    severity = _match(raw.get("severity"), SEVERITIES, "")
    try:
        conf = float(raw.get("confidence", 0))
    except (TypeError, ValueError):
        conf = 0.0
    if 0 < conf <= 1:
        conf *= 100
    conf = int(max(0, min(100, round(conf))))
    if not severity:  # invalid severity -> safe default and low confidence
        severity, conf = "Medium", min(conf, 50)

    reasoning = raw.get("reasoning") or []
    if isinstance(reasoning, str):
        reasoning = [reasoning]
    questions = raw.get("clarification_questions") or []
    needs = bool(raw.get("needs_clarification", False))
    if needs and not questions:
        questions = ["Can you describe the problem in more detail?"]

    return {
        "summary": str(raw.get("summary") or "").strip() or "No summary provided.",
        "component": component,
        "severity": severity,
        # Team is always derived from the component so routing stays consistent.
        "routing_team": TEAM_MAP[component],
        "confidence": conf,
        "reasoning": [str(r) for r in reasoning],
        "needs_clarification": needs,
        "clarification_questions": [str(q) for q in questions],
    }


def review_reason(result: dict) -> str:
    """Empty string means no human review is needed."""
    reasons = []
    if result["needs_clarification"]:
        reasons.append("Insufficient information: " + "; ".join(result["clarification_questions"]))
    if result["confidence"] < CONFIDENCE_THRESHOLD:
        reasons.append(f"Low confidence ({result['confidence']}% < {CONFIDENCE_THRESHOLD}%)")
    if result["component"] == "Other":
        reasons.append("Component could not be determined")
    return " | ".join(reasons)


def build_ticket(ticket_id: str, title: str, description: str, result: dict,
                 created_at: datetime | None = None, latency: float | None = None,
                 engine: str = "", source: str = "live", status: str | None = None) -> dict:
    reason = review_reason(result)
    if status is None:
        if result["needs_clarification"]:
            status = "Pending Clarification"
        elif reason:
            status = "Needs Review"
        else:
            status = "Open"
    return {
        "ticket_id": ticket_id,
        "title": title.strip(),
        "description": description.strip(),
        **result,
        "assigned_team": MANUAL_REVIEW if reason else result["routing_team"],
        "review_reason": reason,
        "status": status,
        "created_at": (created_at or datetime.now()).isoformat(timespec="seconds"),
        "latency_s": latency,
        "engine": engine,
        "source": source,
    }
