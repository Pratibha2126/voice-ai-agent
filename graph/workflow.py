"""LangGraph orchestration: details -> decision -> persistence -> response."""
from typing import TypedDict
from agents.detail_agent import DetailAgent
from agents.decision_agent import DecisionAgent


class AgentState(TypedDict, total=False):
    request: dict
    details: dict
    decision: dict
    booking: dict
    response: str
    urgent: bool
    missing: list


def build_graph(bookings, logger):
    detail_agent = DetailAgent()
    decision_agent = DecisionAgent()

    def collect(state: AgentState):
        req = state.get("request", {})
        answers = {
            "customer_name": req.get("customer_name", ""),
            "phone": req.get("phone", ""),
            **req.get("details", {}),
        }
        details = detail_agent.collect(answers, req.get("language", "en"))
        missing = detail_agent.missing_fields(details)
        logger.log("details_collected", {
            "details": detail_agent.as_dict(details),
            "missing": missing,
        })
        return {"details": detail_agent.as_dict(details), "missing": missing}

    def route(state: AgentState):
        return "clarify" if state.get("missing") else "decide"

    def clarify(state: AgentState):
        return {"response": "Please provide: " + ", ".join(state.get("missing", [])) + "."}

    def decide(state: AgentState):
        details = state["details"]
        decision = decision_agent.decide(
            details["appliance"],
            details["problem"],
            state.get("urgent", False),
        )
        return {"decision": decision.__dict__}

    def persist(state: AgentState):
        details = state["details"]
        decision = dict(state["decision"])
        request = state.get("request", {})
        slot = details["preferred_slot"]

        if decision["status"] == "assigned" and bookings.is_slot_full(slot):
            decision["status"] = "waitlisted"
            decision["technician_id"] = None
            decision["reason"] = (
                "The requested appointment slot is full. "
                "The booking has been added for coordinator follow-up."
            )

        booking = bookings.create({
            "customer_name": request.get("customer_name", ""),
            "phone": request.get("phone", ""),
            "appliance": details["appliance"],
            "problem": details["problem"],
            "address": details["address"],
            "landmark": details.get("landmark", ""),
            "preferred_slot": slot,
            "status": decision["status"],
            "technician_id": decision.get("technician_id"),
        })
        logger.log("decision", {"decision": decision, "booking_id": booking["id"]})
        return {"decision": decision, "booking": booking}

    def respond(state: AgentState):
        decision = state["decision"]
        booking = state["booking"]

        if decision["status"] == "assigned":
            message = (
                f"Booking #{booking['id']} created. "
                f"Technician {decision['technician_id']} is assigned."
            )
        elif decision["status"] == "waitlisted":
            message = (
                f"Booking #{booking['id']} added to the waiting list. "
                f"{decision['reason']}"
            )
        else:
            message = (
                f"Booking #{booking['id']} needs coordinator review: "
                f"{decision['reason']}"
            )
        return {"response": message}

    try:
        from langgraph.graph import StateGraph, END
        graph = StateGraph(AgentState)
        graph.add_node("collect", collect)
        graph.add_node("clarify", clarify)
        graph.add_node("decide", decide)
        graph.add_node("persist", persist)
        graph.add_node("respond", respond)
        graph.set_entry_point("collect")
        graph.add_conditional_edges(
            "collect", route, {"clarify": "clarify", "decide": "decide"}
        )
        graph.add_edge("clarify", END)
        graph.add_edge("decide", "persist")
        graph.add_edge("persist", "respond")
        graph.add_edge("respond", END)
        return graph.compile()
    except ImportError as exc:
        raise RuntimeError(
            "Install dependencies with: pip install -r requirements.txt"
        ) from exc
