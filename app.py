import sys, uuid, json
from pathlib import Path
import streamlit as st
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from support_triage.workflow import build_graph, new_ticket, start_ticket, approve_ticket

st.set_page_config(page_title="Customer Support Ticket Triage", page_icon="🎫", layout="wide")
st.title("🎫 Customer Support Ticket Triage Agent")
st.caption("Four specialized agents • tools • shared workflow state • logs • human approval")

if "graph" not in st.session_state:
    st.session_state.graph = build_graph()
if "pending_thread" not in st.session_state:
    st.session_state.pending_thread = None
if "pending_state" not in st.session_state:
    st.session_state.pending_state = None

with st.sidebar:
    st.header("Workflow")
    st.write("1. Classify ticket")
    st.write("2. Retrieve knowledge")
    st.write("3. Draft resolution")
    st.write("4. Decide escalation")
    st.write("5. Human approval")
    st.write("6. Save / escalate only after approval")
    st.warning("Demo mode uses local synthetic policy data and local SQLite/JSONL tools.")

message = st.text_area("Customer ticket", placeholder="Example: My package is two days late...", height=130)
if st.button("Run triage", type="primary", disabled=not message.strip()):
    thread_id = str(uuid.uuid4())
    state = new_ticket(message.strip())
    result = start_ticket(st.session_state.graph, state, thread_id)
    st.session_state.pending_thread = thread_id
    st.session_state.pending_state = result
    st.rerun()

result = st.session_state.pending_state
if result:
    st.subheader("Agent results")
    c1, c2, c3 = st.columns(3)
    c1.metric("Category", result.get("category", "—"))
    c2.metric("Priority", result.get("priority", "—"))
    c3.metric("Escalation", "Required" if result.get("requires_escalation") else "Not required")
    st.write("**Knowledge articles retrieved**")
    st.json(result.get("retrieved_articles", []))
    st.write("**Draft response**")
    edited = st.text_area("Review/edit before approval", value=result.get("draft_response", ""), height=140)
    st.write("**Tool-call and agent logs**")
    st.json(result.get("tool_logs", []))
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Approve and continue", type="primary"):
            final = approve_ticket(st.session_state.graph, st.session_state.pending_thread, True, edited)
            st.session_state.pending_state = final
            st.session_state.pending_thread = None
            st.rerun()
    with col2:
        if st.button("Reject draft"):
            final = approve_ticket(st.session_state.graph, st.session_state.pending_thread, False, edited)
            st.session_state.pending_state = final
            st.session_state.pending_thread = None
            st.rerun()
    if result.get("final_status"):
        st.success(f"Workflow finished: {result['final_status']}")
        st.json({k: result.get(k) for k in ["ticket_id","category","priority","approval_status","final_status","error"]})
