"""Technician assignment, wait-list management, and escalation."""
from dataclasses import dataclass
from typing import Optional


@dataclass
class Decision:
    status: str
    technician_id: Optional[str] = None
    reason: str = ""
    escalated: bool = False


class DecisionAgent:
    def __init__(self):
        self.technicians = [
            {"id": "TECH-01", "name": "Aarav",
             "skills": {"ac", "refrigerator", "fridge"}, "available": True},
            {"id": "TECH-02", "name": "Meera",
             "skills": {"washing machine", "washer", "microwave"}, "available": True},
        ]
        self.waiting_list = []

    def decide(self, appliance: str, problem: str, urgent: bool = False) -> Decision:
        if urgent:
            return Decision(
                status="escalated",
                reason="Urgent safety issue requires immediate human coordinator review.",
                escalated=True,
            )

        if not appliance.strip() or not problem.strip():
            return Decision(
                status="escalated",
                reason="Appliance or problem is unclear; coordinator review required.",
                escalated=True,
            )

        key = appliance.lower().strip()
        aliases = {
            "washer": "washing machine",
            "fridge": "refrigerator",
            "air conditioner": "ac",
        }
        key = aliases.get(key, key)

        for tech in self.technicians:
            if tech["available"] and key in tech["skills"]:
                tech["available"] = False
                return Decision(
                    status="assigned",
                    technician_id=tech["id"],
                    reason=f"Assigned to {tech['name']} based on appliance skill.",
                )

        self.waiting_list.append({
            "appliance": appliance,
            "problem": problem,
            "position": len(self.waiting_list) + 1,
        })
        return Decision(
            status="waitlisted",
            reason="No matching technician is currently available.",
        )
