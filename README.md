# Customer Support Ticket Triage Agent

## 1. Project Overview

The Customer Support Ticket Triage Agent is an Agentic AI project that automates the initial handling of customer support tickets. It classifies tickets, retrieves relevant knowledge-base information, generates suitable responses, and identifies tickets that require human escalation.

The system uses LangGraph to coordinate specialized agents through a shared workflow state. Human approval is required before a ticket is saved or an escalation is created.

## 2. Problem Statement

Customer support teams receive tickets involving delivery delays, refunds, returns, damaged products, payment issues, and account security. Manually handling every ticket can be time-consuming and may result in inconsistent responses.

This project provides an automated triage workflow to improve ticket organization, response consistency, and escalation handling while maintaining human oversight.

## 3. Objectives

- Develop at least four specialized agents with separate responsibilities.
- Implement functional tools for knowledge retrieval, ticket storage, and escalation.
- Use LangGraph for controlled agent orchestration.
- Maintain shared workflow state.
- Record agent decisions, tool calls, outputs, and failures.
- Require human approval before consequential actions.
- Evaluate the system using at least 10 representative scenarios.

## 4. Domain and Dataset

**Domain:** Customer Service

The project uses synthetic sample tickets and a locally created knowledge base stored in the `data/` directory. No real customer information is used.

## 5. Technologies Used

- Python
- LangGraph
- Streamlit
- SQLite
- JSON and CSV
- Pytest

## 6. System Architecture

The system follows a sequential agent workflow with a human approval checkpoint.

```mermaid
flowchart TD
 A[Customer Ticket] --> B[Classification Agent]
 B --> C[Knowledge Retrieval Agent]
 C --> D[Resolution Agent]
 D --> E[Escalation Agent]
 E --> F{Human Approval}
 F -->|Approve| G[Save Ticket in SQLite]
 F -->|Reject| H[Stop External Actions]
 G --> I{Escalation Required?}
 I -->|Yes| J[Create Escalation Record]
 I -->|No| K[Ticket Saved]
```

## 7. Specialized Agents

### 7.1 Ticket Classification Agent
Identifies the ticket category, priority, and sentiment from the customer's message.

### 7.2 Knowledge Retrieval Agent
Searches the local knowledge base and retrieves relevant policy information.

### 7.3 Resolution Agent
Uses the ticket details and retrieved information to prepare an appropriate draft response.

### 7.4 Escalation Agent
Determines whether a ticket requires escalation based on its category, priority, and risk.

## 8. Tools Implemented

| Tool | Purpose |
|---|---|
| Knowledge Base Search | Retrieves relevant support articles |
| SQLite Ticket Storage | Saves approved tickets |
| Escalation Record Tool | Creates approved escalation records |
| Logging Mechanism | Records tool calls and workflow activity |

## 9. Workflow and Human Approval

LangGraph manages the complete workflow using shared state.

The workflow performs classification, knowledge retrieval, response generation, and escalation assessment.

Before saving a ticket or creating an escalation, the workflow pauses for human review.

- **Approve:** The ticket is saved and an escalation record is created if required.
- **Reject:** No consequential action is performed.

## 10. Installation and Execution

### Requirements
Python 3.11 is recommended.

### Create a virtual environment

```bash
python -m venv .venv
```

### Install dependencies

Windows:

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Run the Streamlit application

```powershell
.venv\Scripts\python.exe -m streamlit run app.py
```

### Run automated tests

```powershell
.venv\Scripts\python.exe -m pytest -q
```

### Run the evaluation

```powershell
.venv\Scripts\python.exe scripts/run_evaluation.py
```

## 11. Testing and Evaluation

The system was evaluated using 10 predefined representative ticket scenarios.

| Evaluation Metric | Result |
|---|---:|
| Total scenarios | 10 |
| Correct classifications | 10 |
| Correct escalation predictions | 10 |
| Passed scenarios | 10 |
| Failed scenarios | 0 |

**Observed test pass rate: 100% (10/10).**

These results apply only to the predefined synthetic test scenarios and do not represent real-world accuracy.

The automated test suite also completed successfully with 2 passed tests.

Detailed evaluation results are available in:

`results/evaluation_results.csv`

## 12. Logs and Generated Outputs

- `results/tool_calls.jsonl` – Agent and tool invocation logs.
- `results/tickets.sqlite3` – Approved ticket records.
- `results/escalations.jsonl` – Approved escalation records.
- `results/evaluation_results.csv` – Evaluation results.

## 13. Screenshots and Evidence

Add screenshots showing:

1. Streamlit application interface.
2. Ticket classification results.
3. Retrieved knowledge-base articles.
4. Generated draft response.
5. Human approval checkpoint.
6. Successful normal ticket completion.
7. Successful escalation workflow.
8. Evaluation results.

## 14. Limitations

- The project uses rule-based agents and a small synthetic knowledge base.
- It does not connect to a real CRM or customer database.
- It does not perform actual refunds, payments, or customer notifications.
- The system requires human verification for policy-sensitive and consequential actions.
- The current implementation is an academic MVP, not a production-ready customer support system.

## 15. Future Scope

- Integrate an LLM for more flexible ticket understanding.
- Connect to an authorized CRM system.
- Expand the knowledge base with approved support policies.
- Add authentication and role-based approval.
- Improve classification and evaluation using larger datasets.

## 16. References

- LangGraph Documentation: https://docs.langchain.com/oss/python/langgraph/overview
- Streamlit Documentation: https://docs.streamlit.io/
- Python SQLite Documentation: https://docs.python.org/3/library/sqlite3.html
- Pytest Documentation: https://docs.pytest.org/

**Data acknowledgement:** Synthetic knowledge-base content and sample tickets were created for this academic demonstration.
