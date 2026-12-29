"""Technician assignment, wait-list management, and escalation."""
from dataclasses import dataclass

@dataclass
class Decision:
    status: str
    technician: str | None
    reason: str
    escalated: bool = False

class DecisionAgent:
    def __init__(self):
        self.technicians = [
            {"id": "TECH-01", "name": "Aarav", "skills": {"ac", "refrigerator", "fridge"}, "available": True},
            {"id": "TECH-02", "name": "Meera", "skills": {"washing machine", "washer", "microwave"}, "available": True},
        ]
        self.waiting_list = []

    def decide(self, appliance: str, problem: str, urgent: bool = False) -> Decision:
        if urgent:
            return Decision("escalated", None, "Urgent safety/repair issue requires human coordinator review.", True)
        if not appliance.strip() or not problem.strip():
            return Decision("escalated", None, "Appliance or problem is unclear; coordinator review required.", True)
        key = appliance.lower().strip()
        for tech in self.technicians:
            if tech["available"] and (key in tech["skills"] or any(key in s or s in key for s in tech["skills"])):
                tech["available"] = False
                return Decision("assigned", tech["id"], f"Assigned to {tech['name']} based on appliance skill.")
        item = {"appliance": appliance, "problem": problem, "position": len(self.waiting_list) + 1}
        self.waiting_list.append(item)
        return Decision("waitlisted", None, "No matching technician is currently available.")
