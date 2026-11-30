import sys, csv
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from support_triage.workflow import classification_agent, retrieval_agent, resolution_agent, escalation_agent, new_ticket
cases = [
("My package is late","delivery",False),
("I want a refund","refund",False),
("I need to return an item","return",False),
("The item arrived broken","damaged item",True),
("I was charged twice","payment",True),
("Someone hacked my account","account security",True),
("I am upset nobody replied","complaint",False),
("Where is my tracking package","delivery",False),
("I forgot my password","account security",True),
("My payment failed","payment",True),
]
rows=[]
for i,(msg,expected,expected_escalation) in enumerate(cases,1):
    state=new_ticket(msg, f"EV{i:02}")
    for fn in [classification_agent,retrieval_agent,resolution_agent,escalation_agent]:
        fn(state)
    ok=state["category"]==expected and bool(state["requires_escalation"])==expected_escalation
    rows.append({"case":i,"message":msg,"expected_category":expected,"predicted_category":state["category"],
                 "expected_escalation":expected_escalation,"predicted_escalation":state["requires_escalation"],
                 "pass":ok,"draft_response":state["draft_response"]})
out=ROOT/"results"/"evaluation_results.csv"
with out.open("w",newline="",encoding="utf-8") as f:
    writer=csv.DictWriter(f,fieldnames=rows[0].keys()); writer.writeheader(); writer.writerows(rows)
print(f"Tested {len(rows)} scenarios. Pass: {sum(r['pass'] for r in rows)}/{len(rows)}")
print(f"Saved actual run results to {out}")
