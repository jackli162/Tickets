"""TicketFlows - AI-assisted service desk ticket routing (proof of concept)."""
import html
import os
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import pandas as pd
import streamlit as st

import storage
from classifier import (COMPONENTS, CONFIDENCE_THRESHOLD, DEFAULT_MODEL, MANUAL_REVIEW,
                        SEVERITIES, SEVERITY_RANK, TEAMS, build_ticket, classify_ticket)
from sample_data import get_sample_tickets

st.set_page_config(page_title="TicketFlows", page_icon="🎫", layout="wide")

# --------------------------------------------------------------------------
# Styling
# --------------------------------------------------------------------------
st.markdown("""
<style>
:root { --navy:#0b1f4d; --navy2:#16327a; --line:#dbe4f3; }
.block-container { padding-top: 2rem; max-width: 1300px; }
[data-testid="stSidebar"] { background: var(--navy); }
[data-testid="stSidebar"] * { color: #e8eefb; }
[data-testid="stSidebar"] input { color: #0b1f4d !important; }
h1, h2, h3 { color: var(--navy); }
.tf-brand { font-size: 1.5rem; font-weight: 800; letter-spacing: .3px; }
.tf-sub { font-size: .8rem; opacity: .75; margin-bottom: 1rem; }
.tf-card { background:#fff; border:1px solid var(--line); border-left:6px solid var(--navy2);
  border-radius:10px; padding:16px 18px; margin-bottom:14px; box-shadow:0 1px 3px rgba(11,31,77,.06); }
.tf-card .label { font-size:.78rem; text-transform:uppercase; letter-spacing:.6px; color:#5b6b8c; }
.tf-card .value { font-size:2rem; font-weight:800; color:var(--navy); line-height:1.2; }
.tf-card.critical { border-left-color:#dc2626; } .tf-card.high { border-left-color:#f97316; }
.tf-card.medium { border-left-color:#eab308; }   .tf-card.low { border-left-color:#16a34a; }
.tf-card.review { border-left-color:#7c3aed; }
.badge { display:inline-block; padding:2px 10px; border-radius:999px; font-size:.78rem; font-weight:700; color:#fff; }
.badge-critical { background:#dc2626; } .badge-high { background:#f97316; }
.badge-medium { background:#eab308; color:#3b2f00; } .badge-low { background:#16a34a; }
.tf-wrap { overflow-x:auto; border:1px solid var(--line); border-radius:10px; background:#fff; margin-bottom:1rem; }
table.tf { border-collapse:collapse; width:100%; font-size:.9rem; }
table.tf th { background:var(--navy); color:#fff; text-align:left; padding:10px 12px; white-space:nowrap; }
table.tf td { padding:9px 12px; border-top:1px solid #edf1f9; vertical-align:top; color:#0f1f3d; }
table.tf tr:nth-child(even) td { background:#f7f9fd; }
.tf-result { background:#fff; border:1px solid var(--line); border-radius:12px; padding:20px 22px; }
.tf-result .k { font-size:.75rem; text-transform:uppercase; letter-spacing:.6px; color:#5b6b8c; margin-top:12px; }
.tf-result .v { font-size:1.05rem; font-weight:600; color:var(--navy); }
.tf-banner { background:#f3e8ff; border:1px solid #c4b5fd; border-radius:10px; padding:12px 16px; color:#4c1d95; margin-top:12px; }
</style>
""", unsafe_allow_html=True)

# --------------------------------------------------------------------------
# State
# --------------------------------------------------------------------------
if "tickets" not in st.session_state:
    st.session_state.tickets = storage.load_tickets()
if "last_ticket_id" not in st.session_state:
    st.session_state.last_ticket_id = None

tickets: list[dict] = st.session_state.tickets


def get_api_key(sidebar_value: str) -> str:
    if sidebar_value:
        return sidebar_value.strip()
    key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or ""
    if not key:
        try:
            key = st.secrets.get("GEMINI_API_KEY", "")
        except Exception:
            key = ""
    return key


# --------------------------------------------------------------------------
# UI helpers
# --------------------------------------------------------------------------
def esc(x) -> str:
    return html.escape(str(x if x is not None else ""))


def badge(sev: str) -> str:
    return f'<span class="badge badge-{esc(sev).lower()}">{esc(sev)}</span>'


def html_table(rows: list[dict], columns: list[tuple[str, str]], empty="No tickets to show."):
    """columns = [(header, key)]; the 'severity' key renders as a colored badge."""
    if not rows:
        st.info(empty)
        return
    head = "".join(f"<th>{esc(h)}</th>" for h, _ in columns)
    body = ""
    for r in rows:
        cells = ""
        for _, key in columns:
            val = r.get(key, "")
            cells += f"<td>{badge(val) if key == 'severity' else esc(val)}</td>"
        body += f"<tr>{cells}</tr>"
    st.markdown(f'<div class="tf-wrap"><table class="tf"><tr>{head}</tr>{body}</table></div>',
                unsafe_allow_html=True)


def metric_card(label: str, value, css: str = ""):
    st.markdown(f'<div class="tf-card {css}"><div class="label">{esc(label)}</div>'
                f'<div class="value">{esc(value)}</div></div>', unsafe_allow_html=True)


def sort_by_severity(rows):
    return sorted(rows, key=lambda t: (SEVERITY_RANK.get(t["severity"], 9), t["created_at"]))


def in_review(t) -> bool:
    return bool(t.get("review_reason"))


def render_result(t: dict):
    bullets = "".join(f"<li>{esc(r)}</li>" for r in t["reasoning"])
    st.markdown(f"""
<div class="tf-result">
  <div class="k" style="margin-top:0">Ticket</div><div class="v">{esc(t['ticket_id'])} &mdash; {esc(t['title'])}</div>
  <div class="k">Summary</div><div class="v">{esc(t['summary'])}</div>
  <div class="k">Component</div><div class="v">{esc(t['component'])}</div>
  <div class="k">Severity</div><div class="v">{badge(t['severity'])}</div>
  <div class="k">Routing Team</div><div class="v">{esc(t['routing_team'])}</div>
  <div class="k">Confidence</div><div class="v">{t['confidence']}%</div>
  <div class="k">Justification</div><ul style="margin:4px 0 0 18px">{bullets}</ul>
</div>""", unsafe_allow_html=True)
    st.progress(t["confidence"] / 100)
    if t["review_reason"]:
        qs = ""
        if t["needs_clarification"]:
            qs = "<br><b>Questions for the requester:</b><ul>" + "".join(
                f"<li>{esc(q)}</li>" for q in t["clarification_questions"]) + "</ul>"
        st.markdown(f'<div class="tf-banner"><b>Sent to Manual Review.</b> {esc(t["review_reason"])}{qs}</div>',
                    unsafe_allow_html=True)


def tickets_df(rows) -> pd.DataFrame:
    cols = ["ticket_id", "title", "severity", "component", "routing_team", "assigned_team",
            "confidence", "status", "review_reason", "created_at", "source"]
    return pd.DataFrame(rows, columns=cols)


# --------------------------------------------------------------------------
# Sidebar
# --------------------------------------------------------------------------
PAGES = ["Dashboard", "Submit Ticket", "Classification Results", "Team Queues",
         "Human Review Queue", "All Tickets", "Validation"]

with st.sidebar:
    st.markdown('<div class="tf-brand">🎫 TicketFlows</div>'
                '<div class="tf-sub">AI-assisted ticket routing &middot; PoC</div>', unsafe_allow_html=True)
    page = st.radio("Navigation", PAGES, label_visibility="collapsed")
    st.divider()
    key_input = st.text_input("Gemini API key", type="password",
                              help="Or set the GEMINI_API_KEY environment variable.")
    model_name = st.text_input("Model", value=DEFAULT_MODEL)
    api_key = get_api_key(key_input)
    if api_key:
        st.success("Gemini connected")
    else:
        st.warning("No API key: using offline demo mode (keyword heuristic, not AI).")
    if st.button("Reset to sample data"):
        st.session_state.tickets = storage.reset_tickets()
        st.session_state.last_ticket_id = None
        st.rerun()

# --------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------
if page == "Dashboard":
    st.title("Dashboard")
    counts = {s: sum(t["severity"] == s for t in tickets) for s in SEVERITIES}
    c = st.columns(3)
    with c[0]: metric_card("Total tickets", len(tickets))
    with c[1]: metric_card("Critical tickets", counts["Critical"], "critical")
    with c[2]: metric_card("High tickets", counts["High"], "high")
    c = st.columns(3)
    with c[0]: metric_card("Medium tickets", counts["Medium"], "medium")
    with c[1]: metric_card("Low tickets", counts["Low"], "low")
    with c[2]: metric_card("Routed for manual review", sum(in_review(t) for t in tickets), "review")

    if tickets:
        df = tickets_df(tickets)
        left, right = st.columns(2)
        with left:
            st.subheader("Ticket volume by component")
            st.bar_chart(df["component"].value_counts().reindex(COMPONENTS, fill_value=0), color="#16327a")
        with right:
            st.subheader("Confidence trend")
            trend = df.sort_values("created_at").set_index("created_at")["confidence"]
            st.line_chart(trend, color="#1d4ed8")
        st.subheader("Most urgent open tickets")
        urgent = [t for t in sort_by_severity(tickets) if t["status"] != "Resolved"][:6]
        html_table(urgent, [("Ticket ID", "ticket_id"), ("Title", "title"), ("Severity", "severity"),
                            ("Component", "component"), ("Team", "assigned_team"), ("Status", "status")])

elif page == "Submit Ticket":
    st.title("Submit Ticket")
    st.caption("Describe the issue and TicketFlows will classify, prioritize, and route it.")

    def load_example(title, desc):
        st.session_state.title_in, st.session_state.desc_in = title, desc

    ex1, ex2, _ = st.columns([1, 1, 3])
    ex1.button("Try: detailed ticket", on_click=load_example, args=(
        "Printer jammed for entire finance floor",
        "The shared printer on floor 3 has a paper jam error and now shows offline for all 25 finance staff. "
        "Payroll checks must be printed today."))
    ex2.button("Try: vague ticket", on_click=load_example, args=("Computer broken", "It's not working."))

    with st.form("ticket_form"):
        title = st.text_input("Ticket Title", key="title_in")
        description = st.text_area("Ticket Description", key="desc_in", height=160)
        submitted = st.form_submit_button("Analyze Ticket", type="primary")

    if submitted:
        if not title.strip() or not description.strip():
            st.error("Please enter both a title and a description.")
        else:
            try:
                with st.spinner("Analyzing ticket..."):
                    result, latency, engine = classify_ticket(title, description, api_key, model_name)
                t = build_ticket(storage.next_ticket_id(tickets), title, description, result,
                                 latency=latency, engine=engine, source="live")
                tickets.append(t)
                storage.save_tickets(tickets)
                st.session_state.last_ticket_id = t["ticket_id"]
                st.success(f"{t['ticket_id']} analyzed in {latency}s using {engine}.")
                render_result(t)
            except Exception as e:  # network, bad key, bad JSON...
                st.error(f"Classification failed: {e}")

elif page == "Classification Results":
    st.title("Classification Results")
    if not tickets:
        st.info("No tickets yet.")
    else:
        ids = [t["ticket_id"] for t in tickets][::-1]
        default = ids.index(st.session_state.last_ticket_id) if st.session_state.last_ticket_id in ids else 0
        chosen = st.selectbox("Ticket", ids, index=default,
                              format_func=lambda i: f"{i} - {next(t['title'] for t in tickets if t['ticket_id'] == i)}")
        t = next(t for t in tickets if t["ticket_id"] == chosen)
        with st.expander("Original ticket description"):
            st.write(t["description"])
        render_result(t)

elif page == "Team Queues":
    st.title("Team Queues")
    team = st.selectbox("Select Team", TEAMS)
    rows = sort_by_severity([t for t in tickets if t["assigned_team"] == team])
    st.markdown(f"**{len(rows)}** ticket(s) assigned to **{esc(team)}**")
    cols = [("Ticket ID", "ticket_id"), ("Title", "title"), ("Severity", "severity"),
            ("Component", "component"), ("Status", "status")]
    if team == MANUAL_REVIEW:
        cols.insert(4, ("Recommended Team", "routing_team"))
    html_table(rows, cols, empty="Queue is empty.")

elif page == "Human Review Queue":
    st.title("Human Review Queue")
    st.caption(f"Tickets with confidence below {CONFIDENCE_THRESHOLD}% or insufficient information.")
    rows = sort_by_severity([t for t in tickets if in_review(t)])
    st.markdown(f"**{len(rows)}** ticket(s) awaiting human review")
    html_table(rows, [("Ticket ID", "ticket_id"), ("Title", "title"), ("Reason for Review", "review_reason"),
                      ("Confidence", "confidence"), ("Recommended Team", "routing_team")],
               empty="Nothing needs review.")
    for t in rows:
        if t["needs_clarification"]:
            with st.expander(f"{t['ticket_id']}: questions for the requester"):
                for q in t["clarification_questions"]:
                    st.markdown(f"- {q}")

elif page == "All Tickets":
    st.title("All Tickets & Classification History")
    f1, f2, f3 = st.columns([2, 2, 2])
    query = f1.text_input("Search", placeholder="ID, title, description...")
    sev_f = f2.multiselect("Severity", SEVERITIES, default=SEVERITIES)
    comp_f = f3.multiselect("Component", COMPONENTS, default=COMPONENTS)
    q = query.lower().strip()
    rows = [t for t in tickets if t["severity"] in sev_f and t["component"] in comp_f
            and (not q or q in f"{t['ticket_id']} {t['title']} {t['description']}".lower())]
    rows = sorted(rows, key=lambda t: t["created_at"], reverse=True)
    st.markdown(f"**{len(rows)}** ticket(s)")
    html_table(rows, [("Ticket ID", "ticket_id"), ("Title", "title"), ("Severity", "severity"),
                      ("Component", "component"), ("Team", "assigned_team"),
                      ("Confidence", "confidence"), ("Status", "status"), ("Created", "created_at")])
    st.download_button("Export to CSV", tickets_df(rows).to_csv(index=False).encode("utf-8"),
                       file_name="ticketflows_tickets.csv", mime="text/csv")

elif page == "Validation":
    st.title("Validation: Success Criteria")
    st.caption("Runs the 12 sample tickets through the classifier in parallel and scores the results "
               "against the expected answer key. Dashboard data is not modified.")
    if not api_key:
        st.warning("No Gemini API key set. This run would use the offline keyword heuristic, not the AI model.")
    if st.button("Run validation on 12 test tickets", type="primary"):
        samples = get_sample_tickets()

        def run(t):
            try:
                res, _, _ = classify_ticket(t["title"], t["description"], api_key, model_name)
                return res, None
            except Exception as e:
                return None, str(e)

        with st.spinner("Classifying 12 tickets..."):
            start = time.perf_counter()
            with ThreadPoolExecutor(max_workers=12) as pool:
                outcomes = list(pool.map(run, samples))
            elapsed = time.perf_counter() - start

        rows, correct = [], 0
        for t, (res, err) in zip(samples, outcomes):
            if res is None:
                rows.append({"ticket_id": t["ticket_id"], "title": t["title"], "severity": "",
                             "expected": f"{t['expected_component']} / {t['expected_severity']}",
                             "predicted": f"ERROR: {err}", "result": "✗"})
                continue
            ok = res["component"] == t["expected_component"] and res["severity"] == t["expected_severity"]
            correct += ok
            rows.append({"ticket_id": t["ticket_id"], "title": t["title"], "severity": res["severity"],
                         "expected": f"{t['expected_component']} / {t['expected_severity']}",
                         "predicted": f"{res['component']} / {res['severity']} ({res['confidence']}%)",
                         "result": "✓" if ok else "✗"})
        c = st.columns(3)
        with c[0]: metric_card("Correct (target ≥ 10 of 12)", f"{correct} / 12", "low" if correct >= 10 else "critical")
        with c[1]: metric_card("Total time (target < 20 s)", f"{elapsed:.1f} s", "low" if elapsed < 20 else "critical")
        with c[2]: metric_card("Criteria", "PASS" if correct >= 10 and elapsed < 20 else "NOT MET",
                               "low" if correct >= 10 and elapsed < 20 else "critical")
        html_table(rows, [("Ticket ID", "ticket_id"), ("Title", "title"), ("Expected (component / severity)", "expected"),
                          ("Predicted", "predicted"), ("Match", "result")])
