"""Local retrieval-augmented FAQ helper with safe pricing fallback."""
from pathlib import Path
import re


class RepairRAG:
    def __init__(self, data_dir="data"):
        self.data_dir = Path(data_dir)
        self.documents = []
        for path in sorted(self.data_dir.glob("*.md")):
            self.documents.append({
                "path": path.name,
                "content": path.read_text(encoding="utf-8"),
            })

    @staticmethod
    def _tokens(text):
        return set(re.findall(r"[a-zA-Z0-9₹]+", text.lower()))

    def retrieve(self, question: str, k: int = 2) -> list[dict]:
        query = self._tokens(question)
        ranked = []

        for doc in self.documents:
            name = doc["path"]
            content = doc["content"]
            score = len(query & self._tokens(content))
            if score:
                ranked.append({
                    "source": name,
                    "score": score,
                    "content": content,
                })

        return sorted(ranked, key=lambda x: x["score"], reverse=True)[:k]

    def answer(self, question: str) -> str:
        value = question.lower()
        price_question = any(
            term in value for term in
            ("price", "cost", "charge", "fee", " कितना", "कीमत", "खर्च")
        )

        hits = self.retrieve(question)

        if price_question:
            verified_price = any(
                re.search(r"(₹\s?\d+|rs\.?\s?\d+|inr\s?\d+)", hit["content"], re.I)
                for hit in hits
            )
            if not verified_price:
                return (
                    "I don't have a verified price for that repair. "
                    "A service coordinator will confirm the estimate after "
                    "checking the appliance and the issue."
                )

        if not hits:
            return (
                "I could not find a verified answer. "
                "A service coordinator will confirm the details."
            )

        excerpts = [hit["content"].strip() for hit in hits]
        return "\n\n".join(excerpts) + (
            "\n\nPlease treat estimates as indicative; final charges require technician inspection."
        )
