"""LangGraph orchestration: details -> decision -> persistence -> response."""
from typing import TypedDict, Any
from agents.detail_agent import DetailAgent
from agents.decision_agent import DecisionAgent
from agents.rag_agent import RepairRAG

class AgentState(TypedDict, total=False):
    request: dict
    details: dict
    decision: dict
    booking: dict
    response: str
    urgent: bool

def build_graph(bookings, logger):
    detail_agent, decision_agent, rag = DetailAgent(), DecisionAgent(), RepairRAG()

    def collect(state: AgentState):
        req = state.get("request", {})
        details = detail_agent.collect(req.get("details", {}), req.get("language", "en"))
        missing = detail_agent.missing_fields(details)
        logger.log("details_collected", {"details": detail_agent.as_dict(details), "missing": missing})
        return {"details": detail_agent.as_dict(details), "missing": missing}

    def route(state: AgentState):
        if state.get("missing"):
            return "clarify"
        return "decide"

    def clarify(state: AgentState):
        missing = state.get("missing", [])
        return {"response": "Please provide: " + ", ".join(missing) + "."}

    def decide(state: AgentState):
        d = state["details"]
        decision = decision_agent.decide(d["appliance"], d["problem"], state.get("urgent", False))
        return {"decision": decision.__dict__}

    def persist(state: AgentState):
        d, dec, req = state["details"], state["decision"], state.get("request", {})
        booking = bookings.create({
            "customer_name": req.get("customer_name", "Demo Customer"),
            "phone": req.get("phone", "0000000000"),
            "appliance": d["appliance"], "problem": d["problem"],
            "address": d["address"], "landmark": d.get("landmark", ""),
            "preferred_slot": d["preferred_slot"], "status": dec["status"],
            "technician_id": dec.get("technician")
        })
        logger.log("decision", {"decision": dec, "booking_id": booking["id"]})
        return {"booking": booking}

    def respond(state: AgentState):
        dec, booking = state["decision"], state["booking"]
        if dec["status"] == "assigned":
            msg = f"Booking #{booking['id']} created. Technician {dec['technician']} is assigned."
        elif dec["status"] == "waitlisted":
            msg = f"Booking #{booking['id']} added to the technician waiting list."
        else:
            msg = f"Booking #{booking['id']} needs coordinator review: {dec['reason']}"
        return {"response": msg}

    try:
        from langgraph.graph import StateGraph, END
        graph = StateGraph(AgentState)
        graph.add_node("collect", collect)
        graph.add_node("clarify", clarify)
        graph.add_node("decide", decide)
        graph.add_node("persist", persist)
        graph.add_node("respond", respond)
        graph.set_entry_point("collect")
        graph.add_conditional_edges("collect", route, {"clarify": "clarify", "decide": "decide"})
        graph.add_edge("clarify", END)
        graph.add_edge("decide", "persist")
        graph.add_edge("persist", "respond")
        graph.add_edge("respond", END)
        return graph.compile()
    except ImportError as exc:
        raise RuntimeError("Install dependencies with: pip install -r requirements.txt") from exc
