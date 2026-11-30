from __future__ import annotations
import json, logging, os, sqlite3, uuid
from pathlib import Path
from typing import TypedDict, Any
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import interrupt, Command

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"
RESULTS_DIR = BASE_DIR / "results"
RESULTS_DIR.mkdir(exist_ok=True)
LOG_PATH = RESULTS_DIR / "tool_calls.jsonl"
DB_PATH = RESULTS_DIR / "tickets.sqlite3"

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("support_triage")

class TicketState(TypedDict, total=False):
    ticket_id: str
    message: str
    category: str
    priority: str
    sentiment: str
    requires_escalation: bool
    retrieved_articles: list[dict]
    draft_response: str
    approval_status: str
    tool_logs: list[dict]
    error: str
    final_status: str

def log_event(state: TicketState, tool: str, inputs: dict, output: Any, status="success"):
    event = {"event_id": str(uuid.uuid4()), "ticket_id": state.get("ticket_id"),
             "tool": tool, "inputs": inputs, "output": output, "status": status}
    state.setdefault("tool_logs", []).append(event)
    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")
    return event


def search_knowledge_base(query: str, state: TicketState) -> list[dict]:
    """Search the knowledge base and prioritize matching topics."""
    try:
        docs = json.loads(
            (DATA_DIR / "knowledge_base.json").read_text(encoding="utf-8")
        )

        query_words = set(query.lower().split())
        scored = []

        for doc in docs:
            topic = doc["topic"].lower()
            text = doc["text"].lower()

            # Give a higher score to an exact topic match
            if topic in query.lower():
                score = 10
            else:
                topic_words = set(topic.split())
                text_words = set(text.split())
                score = (
                    2 * len(query_words & topic_words)
                    + len(query_words & text_words)
                )

            if score > 0:
                scored.append((score, doc))

        scored.sort(key=lambda x: x[0], reverse=True)
        results = [doc for score, doc in scored[:3]]

        log_event(
            state,
            "search_knowledge_base",
            {"query": query},
            results
        )
        return results

    except Exception as exc:
        log_event(
            state,
            "search_knowledge_base",
            {"query": query},
            str(exc),
            "failure"
        )
        state["error"] = f"Knowledge base search failed: {exc}"
        return []


def save_ticket(state: TicketState) -> dict:
    """Tool 2: persist approved ticket status and response in a local SQLite database."""
    try:
        with sqlite3.connect(DB_PATH) as con:
            con.execute("""CREATE TABLE IF NOT EXISTS tickets
                (ticket_id TEXT PRIMARY KEY, message TEXT, category TEXT,
                 priority TEXT, response TEXT, status TEXT)""")
            con.execute("""INSERT OR REPLACE INTO tickets
                VALUES (?, ?, ?, ?, ?, ?)""",
                (state["ticket_id"], state["message"], state.get("category","other"),
                 state.get("priority","normal"), state.get("draft_response",""),
                 state.get("final_status","approved")))
        result = {"saved": True, "ticket_id": state["ticket_id"]}
        log_event(state, "save_ticket_sqlite", {"ticket_id": state["ticket_id"]}, result)
        return result
    except Exception as exc:
        log_event(state, "save_ticket_sqlite", {"ticket_id": state.get("ticket_id")}, str(exc), "failure")
        state["error"] = f"Ticket database failed: {exc}"
        return {"saved": False, "error": str(exc)}

def create_escalation(state: TicketState) -> dict:
    """Tool 3: create a local escalation record after approval."""
    try:
        path = RESULTS_DIR / "escalations.jsonl"
        record = {"ticket_id": state["ticket_id"], "category": state.get("category"),
                  "priority": state.get("priority"), "reason": "Agent detected human review is needed"}
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        log_event(state, "create_escalation_record", {"ticket_id": state["ticket_id"]}, record)
        return record
    except Exception as exc:
        log_event(state, "create_escalation_record", {"ticket_id": state.get("ticket_id")}, str(exc), "failure")
        state["error"] = f"Escalation tool failed: {exc}"
        return {"error": str(exc)}

def classification_agent(state: TicketState) -> TicketState:
    """Agent 1: classify ticket category, urgency and sentiment."""
    text = state["message"].lower()
    rules = [
        (["refund", "money back"], "refund"),
        (["return", "send back"], "return"),
        (["broken", "damaged", "cracked"], "damaged item"),
        (["late", "delayed", "delivery", "tracking", "package"], "delivery"),
        (["charged", "payment", "billing"], "payment"),
        (["account", "password", "hacked", "security", "one-time"], "account security"),
        (["angry", "upset", "complaint", "nobody replied"], "complaint")
    ]
    category = "general"
    for keywords, label in rules:
        if any(k in text for k in keywords):
            category = label
            break
    urgent = any(k in text for k in ["hacked", "someone got into", "security", "charged twice"])
    sentiment = "negative" if any(k in text for k in ["upset", "angry", "broken", "charged twice", "nobody"]) else "neutral"
    state.update(category=category, priority="high" if urgent else "normal",
                 sentiment=sentiment,
                 requires_escalation=urgent or category in ["damaged item", "payment", "account security"])
    log_event(state, "classification_agent", {"message": state["message"]},
              {"category": category, "priority": state["priority"], "sentiment": sentiment})
    return state

def retrieval_agent(state: TicketState) -> TicketState:
    """Agent 2: retrieve policy/support guidance."""
    state["retrieved_articles"] = search_knowledge_base(
        state.get("category", "general") + " " + state["message"], state)
    return state

def resolution_agent(state: TicketState) -> TicketState:
    """Agent 3: draft a response grounded in retrieved policy text."""
    articles = state.get("retrieved_articles", [])
    evidence = " ".join(a["text"] for a in articles)
    category = state.get("category", "general")
    if category == "account security":
        draft = "I'm sorry this happened. Please do not share your password or one-time code. I am routing this to a security specialist for urgent review."
    elif category == "damaged item":
        draft = "I'm sorry your item arrived damaged. Please share your order reference and a photo of the damage so our team can review the next step. I won't promise a replacement before verification."
    elif category == "refund":
        draft = "I can help with your refund request. Please provide your order reference so eligibility can be checked. Approved refunds are returned to the original payment method; I can't promise an exact processing date."
    elif category == "return":
        draft = "You may be able to request a return within 30 days of delivery if the item is unused and in its original packaging. Please share your order reference so eligibility can be checked."
    elif category == "delivery":
        draft = "I'm sorry for the delivery delay. Please share your order reference so we can check tracking and the estimated delivery date."
    elif category == "payment":
        draft = "I'm sorry about the payment issue. Please share your order reference and the payment status shown by your bank. Do not send your full card number, password, or security code."
    else:
        draft = "Thanks for contacting support. Please share your order reference and a few details about the issue so I can guide you to the right next step."
    if not evidence:
        draft += " I couldn't find a matching policy article, so this request needs a support specialist to verify the guidance."
        state["requires_escalation"] = True
    state["draft_response"] = draft
    log_event(state, "resolution_agent", {"category": category, "article_count": len(articles)}, {"draft": draft})
    return state

def escalation_agent(state: TicketState) -> TicketState:
    """Agent 4: decide whether human review is required."""
    msg = state.get("message", "").lower()
    if any(k in msg for k in ["hacked", "someone got into", "security", "charged twice"]):
        state["requires_escalation"] = True
        state["priority"] = "high"
    if state.get("category") in ["damaged item", "payment", "account security"]:
        state["requires_escalation"] = True
    state["approval_status"] = "pending"
    log_event(state, "escalation_agent", {"category": state.get("category")},
              {"requires_escalation": state.get("requires_escalation"), "priority": state.get("priority")})
    return state


def approval_node(state: TicketState) -> dict:
    """Pause execution until a human approves or rejects."""
    decision = interrupt({
        "type": "human_approval_required",
        "ticket_id": state["ticket_id"],
        "draft_response": state.get("draft_response"),
        "requires_escalation": state.get("requires_escalation", False),
        "message": "Review the draft before approving."
    })

    approved = bool(decision.get("approved", False))
    edited_response = decision.get("edited_response", "")

    state["approval_status"] = "approved" if approved else "rejected"

    if edited_response:
        state["draft_response"] = edited_response

    log_event(
        state,
        "human_approval",
        {"approved": approved},
        {"approval_status": state["approval_status"]}
    )

    return {
        "approval_status": state["approval_status"],
        "draft_response": state["draft_response"],
        "tool_logs": state["tool_logs"]
    }



def finalize_node(state: TicketState) -> dict:
    if state.get("approval_status") != "approved":
        state["final_status"] = "rejected_by_human"

        log_event(state, "finalize", {}, {
            "status": state["final_status"]
        })

    else:
        save_ticket(state)

        if state.get("requires_escalation"):
            create_escalation(state)
            state["final_status"] = "approved_and_escalated"
        else:
            state["final_status"] = "approved_and_saved"

        log_event(state, "finalize", {}, {
            "status": state["final_status"]
        })

    return {
        "final_status": state["final_status"],
        "tool_logs": state["tool_logs"],
        "error": state.get("error")
    }


def build_graph():
    graph = StateGraph(TicketState)
    graph.add_node("classification", classification_agent)
    graph.add_node("retrieval", retrieval_agent)
    graph.add_node("resolution", resolution_agent)
    graph.add_node("escalation", escalation_agent)
    graph.add_node("human_approval", approval_node)
    graph.add_node("finalize", finalize_node)
    graph.add_edge(START, "classification")
    graph.add_edge("classification", "retrieval")
    graph.add_edge("retrieval", "resolution")
    graph.add_edge("resolution", "escalation")
    graph.add_edge("escalation", "human_approval")
    graph.add_edge("human_approval", "finalize")
    graph.add_edge("finalize", END)
    return graph.compile(checkpointer=MemorySaver())

def new_ticket(message: str, ticket_id: str | None = None) -> TicketState:
    return {"ticket_id": ticket_id or "T-" + uuid.uuid4().hex[:8].upper(),
            "message": message, "tool_logs": [], "approval_status": "pending"}

def start_ticket(graph, state: TicketState, thread_id: str):
    return graph.invoke(state, config={"configurable": {"thread_id": thread_id}})

def approve_ticket(graph, thread_id: str, approved: bool, edited_response: str = ""):
    return graph.invoke(Command(resume={"approved": approved, "edited_response": edited_response}),
                       config={"configurable": {"thread_id": thread_id}})
