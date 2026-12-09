"""Ticket Routing and Prioritization Dashboard - AI-assisted service desk ticket routing (proof of concept)."""
import html
import os
from datetime import datetime

import pandas as pd
import streamlit as st
from streamlit.components.v1 import html as components_html

import storage
from classifier import (COMPONENTS, CONFIDENCE_THRESHOLD, DEFAULT_MODEL, MANUAL_REVIEW,
                        SEVERITIES, SEVERITY_RANK, TEAM_MAP, TEAMS, build_ticket, classify_batch,
                        classify_ticket)
from sample_data import get_sample_tickets

st.set_page_config(page_title="Ticket Routing and Prioritization Dashboard", layout="wide")

# --------------------------------------------------------------------------
# Styling
# --------------------------------------------------------------------------
st.markdown("""
<style>
:root { --navy:#0b1f4d; --navy2:#16327a; --line:#dbe4f3; }
.block-container { padding-top: 2rem; max-width: 1300px; }
[data-testid="stSidebar"] { background: linear-gradient(180deg, #0b1f4d 0%, #14337f 100%); }
[data-testid="stSidebar"] * { color: #e8eefb; }
[data-testid="stSidebar"] [role="radiogroup"] { gap: 4px; }
[data-testid="stSidebar"] [role="radiogroup"] label { width: 100%; padding: 9px 12px; border-radius: 8px; cursor: pointer; }
[data-testid="stSidebar"] [role="radiogroup"] label:hover { background: rgba(255,255,255,.10); }
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) { background: #1d4ed8; }
[data-testid="stSidebar"] [role="radiogroup"] label > div:first-child:not(:has([data-testid="stMarkdownContainer"])) { display: none; }
[data-testid="stSidebar"] .stButton button { background: rgba(255,255,255,.10); border: 1px solid rgba(255,255,255,.35); border-radius: 8px; width: 100%; }
[data-testid="stSidebar"] .stButton button:hover { background: rgba(255,255,255,.22); border-color: #fff; }
[data-testid="stSidebar"] .stButton button p { color: #fff; font-weight: 600; }
[data-testid="stSidebar"] [data-testid="stExpander"] { border: 1px solid rgba(255,255,255,.30); border-radius: 8px; background: rgba(255,255,255,.06); }
[data-testid="stSidebar"] [data-testid="stExpander"] details, [data-testid="stSidebar"] [data-testid="stExpander"] summary { background: transparent !important; }
[data-testid="stSidebar"] [data-testid="stExpander"] summary:hover { background: rgba(255,255,255,.08) !important; }
[data-testid="stSidebar"] [data-baseweb="select"] > div { background: rgba(255,255,255,.14) !important; border: 1px solid rgba(255,255,255,.45) !important; }
[data-testid="stSidebar"] [data-baseweb="select"] * { color: #ffffff !important; opacity: 1 !important; }
[data-testid="stSidebar"] [data-baseweb="select"] svg { fill: #ffffff !important; }
.sb-status { display:flex; align-items:center; gap:8px; background:rgba(255,255,255,.08); border-radius:8px; padding:8px 12px; font-size:.85rem; margin:10px 0; }
.sb-label { font-size:.72rem; text-transform:uppercase; letter-spacing:.8px; opacity:.7; margin:6px 0 2px 2px; }
.sb-dot { width:9px; height:9px; border-radius:50%; display:inline-block; }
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


def get_api_key() -> str:
    """Key comes from Streamlit secrets or an environment variable (never typed into the UI)."""
    key = ""
    try:
        key = st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        pass
    return key or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or ""


# --------------------------------------------------------------------------
# UI helpers
# --------------------------------------------------------------------------
def esc(x) -> str:
    return html.escape(str(x if x is not None else ""))


def badge(sev: str) -> str:
    return f'<span class="badge badge-{esc(sev).lower()}">{esc(sev)}</span>'


_TABLE_CSS = """
body{margin:0;font-family:"Source Sans Pro",system-ui,sans-serif;font-size:14px;color:#0f1f3d;background:transparent}
.wrap{border:1px solid #dbe4f3;border-radius:10px;background:#fff;overflow-x:auto}
table{border-collapse:collapse;width:100%}
th{background:#0b1f4d;color:#fff;text-align:left;padding:10px 12px;white-space:nowrap;cursor:pointer;user-select:none;position:sticky;top:0}
th:hover{background:#16327a}
th.asc::after{content:" \\25B2";font-size:10px}
th.desc::after{content:" \\25BC";font-size:10px}
td{padding:9px 12px;border-top:1px solid #edf1f9;vertical-align:top}
tr:nth-child(even) td{background:#f7f9fd}
.badge{display:inline-block;padding:2px 10px;border-radius:999px;font-size:12px;font-weight:700;color:#fff}
.badge-critical{background:#dc2626}.badge-high{background:#f97316}
.badge-medium{background:#eab308;color:#3b2f00}.badge-low{background:#16a34a}
"""
_TABLE_JS = """
document.querySelectorAll('th').forEach(function(th){
  th.addEventListener('click', function(){
    var i = +th.dataset.i, tb = document.querySelector('tbody');
    var asc = !th.classList.contains('asc');
    document.querySelectorAll('th').forEach(function(h){h.classList.remove('asc','desc');});
    th.classList.add(asc ? 'asc' : 'desc');
    var rows = Array.from(tb.rows);
    rows.sort(function(a,b){
      var c = a.cells[i].dataset.s.localeCompare(b.cells[i].dataset.s, undefined, {numeric:true});
      return asc ? c : -c;
    });
    rows.forEach(function(r){tb.appendChild(r);});
  });
});
"""


def html_table(rows: list[dict], columns: list[tuple[str, str]], empty="No tickets to show."):
    """Sortable table: click any column header. columns = [(header, key)]; 'severity' renders as a badge."""
    if not rows:
        st.info(empty)
        return
    head = "".join(f'<th data-i="{i}" title="Click to sort">{esc(h)}</th>' for i, (h, _) in enumerate(columns))
    body, height = "", 48
    for r in rows:
        cells, longest = "", 0
        for _, key in columns:
            val = r.get(key, "")
            sort_val = SEVERITY_RANK.get(val, 9) if key == "severity" else str(val if val is not None else "").lower()
            shown = badge(val) if key == "severity" else esc(val)
            longest = max(longest, len(str(val)))
            cells += f'<td data-s="{esc(sort_val)}">{shown}</td>'
        body += f"<tr>{cells}</tr>"
        height += 38 + 19 * (longest // 60)
    doc = (f"<style>{_TABLE_CSS}</style><div class='wrap'><table><thead><tr>{head}</tr></thead>"
           f"<tbody>{body}</tbody></table></div><script>{_TABLE_JS}</script>")
    h = min(height, 620)
    if hasattr(st, "iframe"):          # newer Streamlit
        st.iframe(doc, height=h)
    else:                              # older Streamlit
        components_html(doc, height=h, scrolling=True)


def metric_card(label: str, value, css: str = ""):
    st.markdown(f'<div class="tf-card {css}"><div class="label">{esc(label)}</div>'
                f'<div class="value">{esc(value)}</div></div>', unsafe_allow_html=True)


def sort_by_severity(rows):
    return sorted(rows, key=lambda t: (SEVERITY_RANK.get(t["severity"], 9), t["created_at"]))


STATUSES = ["Open", "In Progress", "Resolved"]


def in_review(t) -> bool:
    """Flagged for a human and not yet closed out."""
    return bool(t.get("review_reason")) and t.get("status") != "Resolved"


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
    if t.get("human_routed"):
        st.info(f"Routed by a technician. The AI had suggested {t.get('ai_component')} / {t.get('ai_severity')}.")
    if t["review_reason"]:
        qs = ""
        if t["needs_clarification"]:
            qs = "<br><b>Questions for the requester:</b><ul>" + "".join(
                f"<li>{esc(q)}</li>" for q in t["clarification_questions"]) + "</ul>"
        head = "Waiting for more information." if t["needs_clarification"] else "Sent to Manual Review."
        st.markdown(f'<div class="tf-banner"><b>{head}</b> {esc(t["review_reason"])}{qs}</div>',
                    unsafe_allow_html=True)
    for h in t.get("clarification_history", []):
        st.markdown(f"**Clarification provided ({esc(h['at'])}):** {esc(h['reply'])}")


def tickets_df(rows) -> pd.DataFrame:
    cols = ["ticket_id", "title", "severity", "component", "routing_team", "assigned_team",
            "confidence", "status", "review_reason", "created_at", "source"]
    return pd.DataFrame(rows, columns=cols)



def outcome_of(res: dict) -> str:
    """Decision outcome (KB-03.1) implied by a classification result."""
    if res["needs_clarification"]:
        return "CLARIFICATION"
    if res["confidence"] < CONFIDENCE_THRESHOLD or res["component"] == "Other":
        return "MANUAL REVIEW"
    return "CLASSIFIED"


def reassess(t: dict, reply: str):
    """Re-run the AI on the original ticket plus the requester's answers (KB-03.1 workflow)."""
    questions = "\n".join(f"- {q}" for q in t["clarification_questions"])
    combined = (f"{t['description']}\n\n--- Clarification ---\nQuestions asked:\n{questions}\n"
                f"Requester reply: {reply.strip()}")
    result, latency, engine = classify_ticket(t["title"], combined, api_key, model_name)
    still_unclear = result["needs_clarification"]
    if still_unclear:  # one round only: unresolved after clarification -> manual review
        result["needs_clarification"], result["clarification_questions"] = False, []
        result["confidence"] = min(result["confidence"], 49)
    new = build_ticket(t["ticket_id"], t["title"], t["description"], result,
                       created_at=datetime.fromisoformat(t["created_at"]), latency=latency,
                       engine=engine, source=t["source"])
    if still_unclear:
        new["review_reason"] = "Still unclear after clarification: technician review required"
        new["status"] = "Needs Review"
    for k in ("summary", "component", "severity", "routing_team", "confidence", "reasoning",
              "needs_clarification", "clarification_questions", "assigned_team", "review_reason",
              "status", "latency_s", "engine"):
        t[k] = new[k]
    t.setdefault("clarification_history", []).append(
        {"reply": reply.strip(), "at": datetime.now().strftime("%Y-%m-%d %H:%M")})
    storage.save_tickets(st.session_state.tickets)
    st.session_state.flash = (f"{t['ticket_id']} re-analyzed with the additional information: "
                              + ("still unclear, sent to Manual Review." if still_unclear
                                 else "result updated."))


def clarification_form(t: dict, ctx: str):
    """Text box where the requester (or technician) supplies the missing information."""
    if not t["needs_clarification"]:
        return
    st.markdown("**Provide the missing information**")
    reply = st.text_area("Your answers to the questions above", key=f"cr_{ctx}_{t['ticket_id']}",
                         placeholder="Answer the questions in a sentence or two. Never include passwords or codes.")
    if st.button("Submit clarification", key=f"cb_{ctx}_{t['ticket_id']}", type="primary"):
        if not reply.strip():
            st.warning("Please enter some information first.")
        else:
            try:
                with st.spinner("Re-analyzing with the additional information..."):
                    reassess(t, reply)
                st.rerun()
            except Exception as e:
                st.error(f"Re-analysis failed: {e}")


def update_status(tid: str):
    t = next(x for x in st.session_state.tickets if x["ticket_id"] == tid)
    t["status"] = st.session_state[f"status_new_{tid}"]
    storage.save_tickets(st.session_state.tickets)
    st.toast(f"{tid} status set to {t['status']}")


def route_ticket(tid: str):
    """Technician decision from the Human Review Queue."""
    t = next(x for x in st.session_state.tickets if x["ticket_id"] == tid)
    comp, sev = st.session_state[f"rc_{tid}"], st.session_state[f"rs_{tid}"]
    t["ai_component"], t["ai_severity"] = t["component"], t["severity"]
    t["review_reason_original"] = t["review_reason"]
    t.update(component=comp, severity=sev, routing_team=TEAM_MAP[comp], assigned_team=TEAM_MAP[comp],
             review_reason="", needs_clarification=False, status="Routed by Technician",
             human_routed=True, routed_at=datetime.now().isoformat(timespec="seconds"))
    storage.save_tickets(st.session_state.tickets)
    st.toast(f"{tid} routed to {TEAM_MAP[comp]}")


# --------------------------------------------------------------------------
# Sidebar
# --------------------------------------------------------------------------
PAGES = ["Dashboard", "Submit Ticket", "Classification Results", "Team Queues",
         "Human Review Queue", "All Tickets", "Validation"]
ROUTABLE = [c for c in COMPONENTS if c != "Other"]
api_key = get_api_key()


def get_model_name() -> str:
    """Optional override: GEMINI_MODEL in secrets or the environment; otherwise DEFAULT_MODEL."""
    name = ""
    try:
        name = st.secrets.get("GEMINI_MODEL", "")
    except Exception:
        pass
    return name or os.getenv("GEMINI_MODEL") or DEFAULT_MODEL


MODELS = list(dict.fromkeys([get_model_name(), "gemini-3.5-flash", "gemini-3.6-flash",
                             "gemini-3.7-flash", "gemini-3.1-flash-lite"]))

with st.sidebar:
    st.markdown('<div class="tf-brand">Ticket Routing and Prioritization Dashboard</div>'
                '<div class="tf-sub">AI-assisted ticket routing</div>', unsafe_allow_html=True)
    page = st.radio("Navigation", PAGES, label_visibility="collapsed")
    st.divider()
    dot, text = ("#22c55e", "Gemini connected") if api_key else ("#f59e0b", "Offline demo mode")
    st.markdown(f'<div class="sb-status"><span class="sb-dot" style="background:{dot}"></span>{text}</div>',
                unsafe_allow_html=True)
    st.markdown('<div class="sb-label">AI model</div>', unsafe_allow_html=True)
    model_name = st.radio("AI model", MODELS, label_visibility="collapsed", key="model_choice")
    if st.button("Reset demo data"):
        st.session_state.tickets = storage.reset_tickets()
        st.session_state.last_ticket_id = None
        st.session_state.pop("validation", None)
        st.rerun()

# --------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------
if page != "Submit Ticket":
    st.session_state.pop("submit_panel", None)
    st.session_state.pop("submit_note", None)
flash = st.session_state.pop("flash", None)
if flash:
    st.success(flash)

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
    st.caption("Describe the issue and Ticket Routing and Prioritization Dashboard will classify, prioritize, and route it.")

    def load_example(title, desc):
        st.session_state.title_in, st.session_state.desc_in = title, desc

    st.markdown("**Load an example**")
    ex = st.columns(4)
    ex[0].button("Detailed ticket", on_click=load_example, args=(
        "Printer jammed for entire finance floor",
        "The shared printer on floor 3 has a paper jam error and now shows offline for all 25 finance staff. "
        "Payroll checks must be printed today."), use_container_width=True)
    ex[1].button("Office outage", on_click=load_example, args=(
        "Entire office lost network access",
        "Our entire office has lost network access, and employees cannot access shared drives or online systems."),
        use_container_width=True)
    ex[2].button("Unclear program issue", on_click=load_example, args=(
        "Work program not working properly",
        "The program I use for work hasn't been working properly lately. Some features don't seem to respond, "
        "and I'm not sure what's causing the problem."), use_container_width=True)
    ex[3].button("Vague ticket", on_click=load_example, args=("Computer broken", "It's not working."),
                 use_container_width=True)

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
                st.session_state.submit_panel = t["ticket_id"]
                st.session_state.submit_note = f"{t['ticket_id']} analyzed in {latency}s using {engine}."
            except Exception as e:  # network, bad key, bad JSON...
                st.error(f"Classification failed: {e}")

    pid = st.session_state.get("submit_panel")
    panel = next((x for x in tickets if x["ticket_id"] == pid), None) if pid else None
    if panel:
        st.success(st.session_state.get("submit_note", ""))
        render_result(panel)
        clarification_form(panel, "sub")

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
        clarification_form(t, "res")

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
    if rows:
        st.subheader("Update ticket status")
        c1, c2, c3 = st.columns([3, 2, 1])
        tid = c1.selectbox("Ticket", [t["ticket_id"] for t in rows], key=f"status_tkt_{team}",
                           format_func=lambda i: f"{i} - {next(t['title'] for t in rows if t['ticket_id'] == i)}")
        cur = next(t for t in rows if t["ticket_id"] == tid)["status"]
        options = STATUSES + ([cur] if cur not in STATUSES else [])
        c2.selectbox("New status", options, index=options.index(cur), key=f"status_new_{tid}")
        c3.write("")
        c3.write("")
        c3.button("Update status", key=f"status_btn_{tid}", type="primary", on_click=update_status, args=(tid,))

elif page == "Human Review Queue":
    st.title("Human Review Queue")
    st.caption(f"Tickets with confidence below {CONFIDENCE_THRESHOLD}% or insufficient information. "
               "Open a ticket, review the AI's notes, then route it to the right component.")
    pending = sort_by_severity([t for t in tickets if in_review(t)])
    done = [t for t in tickets if t.get("human_routed")]
    st.markdown(f"**{len(pending)}** awaiting review &nbsp;&middot;&nbsp; **{len(done)}** routed by technicians")
    if not pending:
        st.success("The review queue is clear.")
    for t in pending:
        tid = t["ticket_id"]
        with st.expander(f"{tid}  ·  {t['title']}  ·  {t['severity']}  ·  AI confidence {t['confidence']}%"):
            st.markdown("**Ticket description**")
            st.write(t["description"])
            st.markdown(f'<div class="tf-banner"><b>Why it is here:</b> {esc(t["review_reason"])}</div>',
                        unsafe_allow_html=True)
            st.markdown(f"**AI suggestion:** {esc(t['component'])} / {esc(t['severity'])} "
                        f"&rarr; {esc(t['routing_team'])}")
            for r in t["reasoning"]:
                st.markdown(f"- {r}")
            if t["needs_clarification"]:
                st.markdown("**Questions for the requester:**")
                for q in t["clarification_questions"]:
                    st.markdown(f"- {q}")
                clarification_form(t, "rev")
            for h in t.get("clarification_history", []):
                st.markdown(f"**Clarification provided ({esc(h['at'])}):** {esc(h['reply'])}")
            st.markdown("---")
            c1, c2, c3 = st.columns([2, 2, 1])
            default = ROUTABLE.index(t["component"]) if t["component"] in ROUTABLE else 0
            comp = c1.selectbox("Route to component", ROUTABLE, index=default, key=f"rc_{tid}")
            c2.selectbox("Severity", SEVERITIES, index=SEVERITIES.index(t["severity"]), key=f"rs_{tid}")
            c3.write("")
            c3.write("")
            c3.button("Route ticket", key=f"route_{tid}", type="primary", on_click=route_ticket, args=(tid,))
            st.caption(f"Will be assigned to: **{TEAM_MAP[comp]}**")
    if done:
        st.subheader("Routed by technicians")
        rows = [{**t, "ai_suggestion": f"{t.get('ai_component')} / {t.get('ai_severity')}"} for t in done]
        html_table(rows, [("Ticket ID", "ticket_id"), ("Title", "title"), ("AI suggested", "ai_suggestion"),
                          ("Routed to", "component"), ("Severity", "severity"), ("Team", "assigned_team")])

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
    st.title("Validation")
    all_samples = get_sample_tickets()
    SETS = {"Team test tickets (TF-1013 to TF-1024)": "team",
            "Original samples (TF-1001 to TF-1012)": "original",
            "All tickets": None}
    set_label = st.radio("Test set", list(SETS), horizontal=True)
    samples = [t for t in all_samples if SETS[set_label] in (None, t["test_set"])]
    total = len(samples)
    st.caption(f"Sends the {total} selected tickets to the AI in a single request and checks the decision "
               "outcome (classified, clarification or manual review) against the answer key. For classified "
               "tickets the component and severity must also match. Dashboard data is not modified.")
    if not api_key:
        st.warning("No Gemini key configured: this would use the offline keyword heuristic, not the AI model.")

    b1, b2, _ = st.columns([2, 1, 3])
    if b1.button(f"Run validation on {total} tickets", type="primary"):
        payload = [{"ticket_id": t["ticket_id"], "title": t["title"], "description": t["description"]} for t in samples]
        try:
            with st.spinner("Classifying all tickets in one request..."):
                by_id, elapsed = classify_batch(payload, api_key, model_name)
            st.session_state.validation = {"by_id": by_id, "elapsed": elapsed, "set": set_label}
        except Exception as e:
            st.session_state.pop("validation", None)
            st.error(f"Validation failed: {str(e)[:300]}")
    if b2.button("Clear"):
        st.session_state.pop("validation", None)
        st.rerun()

    v = st.session_state.get("validation")
    if v and v.get("set") != set_label:
        st.info("Results shown are for a different test set. Click Run validation to test this one.")
    elif v:
        def label(outcome, comp=None, sev=None, conf=None):
            text = f"CLASSIFIED: {comp} / {sev}" if outcome == "CLASSIFIED" else outcome
            return f"{text} ({conf}%)" if conf is not None else text

        rows, correct, outcome_ok = [], 0, 0
        for t in samples:
            res = v["by_id"].get(t["ticket_id"])
            exp = label(t["expected_outcome"], t["expected_component"], t["expected_severity"])
            if res is None:
                rows.append({"ticket_id": t["ticket_id"], "title": t["title"], "expected": exp,
                             "predicted": "No result returned", "result": "✗"})
                continue
            got = outcome_of(res)
            same_outcome = got == t["expected_outcome"]
            ok = same_outcome and (got != "CLASSIFIED" or (res["component"] == t["expected_component"]
                                                           and res["severity"] == t["expected_severity"]))
            outcome_ok += same_outcome
            correct += ok
            rows.append({"ticket_id": t["ticket_id"], "title": t["title"], "expected": exp,
                         "predicted": label(got, res["component"], res["severity"], res["confidence"]),
                         "result": "✓" if ok else "✗"})
        target = round(total * 10 / 12)
        passed = correct >= target and v["elapsed"] < 40
        c = st.columns(4)
        with c[0]: metric_card(f"Fully correct (target {target}+)", f"{correct} / {total}", "low" if correct >= target else "critical")
        with c[1]: metric_card("Outcome correct", f"{outcome_ok} / {total}")
        with c[2]: metric_card("Total time (target under 40 s)", f"{v['elapsed']:.1f} s", "low" if v["elapsed"] < 40 else "critical")
        with c[3]: metric_card("Success criteria", "MET" if passed else "NOT MET", "low" if passed else "critical")
        html_table(rows, [("Ticket ID", "ticket_id"), ("Title", "title"), ("Expected", "expected"),
                          ("AI result", "predicted"), ("Match", "result")])