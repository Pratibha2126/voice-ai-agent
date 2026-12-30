"""Calling-agent logic for confirmation, retry, escalation and opt-out."""
from dataclasses import dataclass


@dataclass
class CallResult:
    status: str
    message: str
    action: str = "none"


class CallingAgent:
    YES = {"yes", "haan", "हाँ", "जी", "confirm", "1"}
    NO = {"no", "nahi", "नहीं", "ना", "cancel", "2"}
    RESCHEDULE = {"reschedule", "change", "बदलना", "समय बदलें", "3"}
    COORDINATOR = {"7", "agent", "human", "coordinator", "speak to someone"}

    def handle(self, response: str | None) -> CallResult:
        if response is None or not response.strip():
            return CallResult("no_answer", "No response received. Please try calling again.", "retry")

        value = response.strip().lower()

        if any(x in value for x in ("do not call", "don't call", "stop calling",
                                     "never call", "no more calls", "कॉल मत करना")):
            return CallResult("do_not_call", "Your number has been marked as do not call.", "opt_out")

        if value in self.COORDINATOR:
            return CallResult("escalated", "I will connect you with a human service coordinator.", "escalate")

        if value in self.YES:
            return CallResult("confirmed", "Your appointment is confirmed.", "confirm")
        if value in self.NO:
            return CallResult("cancelled", "Your appointment has been cancelled.", "cancel")
        if value in self.RESCHEDULE:
            return CallResult("reschedule_requested", "Please share a preferred new time.", "reschedule")

        return CallResult(
            "invalid_input",
            "Sorry, I did not understand. Please say yes, no, reschedule, or press 7 for a coordinator.",
            "reprompt",
        )


class MockCallingAdapter:
    """Safe stand-in for a phone provider; does not place real calls."""
    def call(self, phone_number: str, message: str) -> dict:
        return {"mode": "mock", "to": phone_number, "message": message, "placed": False}
