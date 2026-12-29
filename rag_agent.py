"""Small local retrieval-augmented FAQ/pricing helper; no paid model required."""
from pathlib import Path
import re

class RepairRAG:
    def __init__(self, data_dir="data"):
        self.data_dir = Path(data_dir)
        self.documents = []
        for path in sorted(self.data_dir.glob("*.md")):
            self.documents.append((path.name, path.read_text(encoding="utf-8")))

    @staticmethod
    def _tokens(text):
        return set(re.findall(r"[a-zA-Z0-9₹]+", text.lower()))

    def retrieve(self, question: str, k: int = 2) -> list[dict]:
        query = self._tokens(question)
        ranked = []
        for name, content in self.documents:
            score = len(query & self._tokens(content))
            if score:
                ranked.append({"source": name, "score": score, "content": content})
        return sorted(ranked, key=lambda x: x["score"], reverse=True)[:k]

    def answer(self, question: str) -> str:
        hits = self.retrieve(question)
        if not hits:
            return "I could not find a verified answer. A service coordinator will confirm the details."
        excerpts = [h["content"].strip() for h in hits]
        return "\n\n".join(excerpts) + "\n\nPlease treat estimates as indicative; final charges require technician inspection."
