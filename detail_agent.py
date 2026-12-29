"""Bilingual collection and validation of repair-request details."""
from dataclasses import dataclass, asdict

@dataclass
class RepairDetails:
    appliance: str = ""
    problem: str = ""
    address: str = ""
    landmark: str = ""
    preferred_slot: str = ""
    language: str = "en"

class DetailAgent:
    PROMPTS = {
        "en": ["Which appliance needs repair?", "Please describe the problem.",
               "What is your complete address?", "Any nearby landmark?",
               "Which time slot do you prefer?"],
        "hi": ["किस उपकरण की मरम्मत करवानी है?", "कृपया समस्या बताइए।",
               "आपका पूरा पता क्या है?", "पास में कोई पहचान की जगह?",
               "आप कौन-सा समय पसंद करेंगे?"]
    }

    def collect(self, answers: dict, language: str = "en") -> RepairDetails:
        lang = "hi" if language.lower().startswith("hi") else "en"
        normalized = {k: str(v).strip() for k, v in answers.items() if v is not None}
        return RepairDetails(
            appliance=normalized.get("appliance", ""),
            problem=normalized.get("problem", ""),
            address=normalized.get("address", ""),
            landmark=normalized.get("landmark", ""),
            preferred_slot=normalized.get("preferred_slot", ""),
            language=lang,
        )

    def missing_fields(self, details: RepairDetails) -> list[str]:
        return [key for key in ("appliance", "problem", "address", "preferred_slot")
                if not getattr(details, key).strip()]

    def as_dict(self, details: RepairDetails) -> dict:
        return asdict(details)
