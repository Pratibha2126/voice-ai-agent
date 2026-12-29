"""Calling-agent logic. Telephony is intentionally abstracted behind an optional adapter."""
from dataclasses import dataclass

@dataclass
class CallResult:
    status: str
    message: str
    action: str = "none"

class CallingAgent:
    YES = {"yes", "haan", "हाँ", "जी", "confirm", "1"}
    NO = {"no", "nahi", "नहीं", "ना", "cancel", "2"}
    RESCHEDULE = {"reschedule", "change", "बदलना", "समय बदलो", "3"}

    def handle(self, response: str | None) -> CallResult:
        if response is None or not response.strip():
            return CallResult("no_answer", "No response received. Please try calling again.", "retry")
        value = response.strip().lower()
        if value in self.YES:
            return CallResult("confirmed", "Your appointment is confirmed.", "confirm")
        if value in self.NO:
            return CallResult("cancelled", "Your appointment has been cancelled.", "cancel")
        if value in self.RESCHEDULE:
            return CallResult("reschedule_requested", "Please share a preferred new time.", "reschedule")
        return CallResult("invalid_input", "Sorry, I did not understand. Please say yes, no, or reschedule.", "reprompt")

class MockCallingAdapter:
    """A safe stand-in for a phone provider; never places real calls."""
    def call(self, phone_number: str, message: str) -> dict:
        return {"mode": "mock", "to": phone_number, "message": message, "placed": False}
