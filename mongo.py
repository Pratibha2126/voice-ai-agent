"""MongoDB transcript/decision logger with in-memory demo fallback."""
import os
from datetime import datetime, timezone

class ConversationLogger:
    def __init__(self):
        self.records = []
        self.collection = None
        uri = os.getenv("MONGODB_URI")
        if uri and os.getenv("APP_MODE", "demo") == "production":
            try:
                from pymongo import MongoClient
                client = MongoClient(uri, serverSelectionTimeoutMS=2000)
                client.admin.command("ping")
                db = client[os.getenv("MONGODB_DATABASE", "shramii_voice_agent")]
                self.collection = db["conversation_logs"]
            except Exception as exc:
                raise RuntimeError(f"MongoDB connection failed: {exc}") from exc

    def log(self, kind: str, payload: dict):
        record = {"kind": kind, "payload": payload,
                  "created_at": datetime.now(timezone.utc).isoformat()}
        if self.collection is not None:
            self.collection.insert_one(record)
        else:
            self.records.append(record)
        return record
