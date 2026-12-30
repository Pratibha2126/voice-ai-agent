"""Bilingual collection and validation of repair-request details."""
from dataclasses import dataclass, asdict
import re


@dataclass
class RepairDetails:
    customer_name: str = ""
    phone: str = ""
    appliance: str = ""
    problem: str = ""
    address: str = ""
    landmark: str = ""
    preferred_slot: str = ""
    language: str = "en"


class DetailAgent:
    PROMPTS = {
        "en": [
            "May I know your full name?",
            "Please share your 10-digit mobile number.",
            "Which appliance needs repair?",
            "Please describe the problem.",
            "What is your complete address?",
            "Any nearby landmark?",
            "Which time slot do you prefer?"
        ],
        "hi": [
            "कृपया अपना पूरा नाम बताएं।",
            "कृपया अपना 10 अंकों का मोबाइल नंबर बताएं।",
            "किस उपकरण को मरम्मत की ज़रूरत है?",
            "कृपया समस्या बताएं।",
            "आपका पूरा पता क्या है?",
            "पास में कोई पहचान की जगह?",
            "आप कौन-सा समय पसंद करेंगे?"
        ]
    }

    def collect(self, answers: dict, language: str = "en") -> RepairDetails:
        lang = "hi" if language.lower().startswith("hi") else "en"
        normalized = {
            k: str(v).strip()
            for k, v in answers.items()
            if v is not None
        }

        return RepairDetails(
            customer_name=normalized.get("customer_name", ""),
            phone=normalized.get("phone", ""),
            appliance=normalized.get("appliance", ""),
            problem=normalized.get("problem", ""),
            address=normalized.get("address", ""),
            landmark=normalized.get("landmark", ""),
            preferred_slot=normalized.get("preferred_slot", ""),
            language=lang
        )

    def missing_fields(self, details: RepairDetails) -> list[str]:
        missing = []

        for key in (
            "customer_name",
            "phone",
            "appliance",
            "problem",
            "address",
            "preferred_slot"
        ):
            value = getattr(details, key).strip()

            if not value:
                missing.append(key)
            elif key == "phone":
                digits = re.sub(r"\D", "", value)
                if len(digits) != 10:
                    missing.append(key)

        return missing

    def as_dict(self, details: RepairDetails) -> dict:
        return asdict(details)
