"""PostgreSQL booking repository with a zero-service in-memory demo fallback."""
import os
from datetime import datetime, timezone

class BookingRepository:
    def __init__(self, database_url=None):
        self.database_url = database_url or os.getenv("DATABASE_URL")
        self._memory = []
        self._connection = None
        if self.database_url and os.getenv("APP_MODE", "demo") == "production":
            try:
                import psycopg
                self._connection = psycopg.connect(self.database_url)
                self._init_schema()
            except Exception as exc:
                raise RuntimeError(f"PostgreSQL connection failed: {exc}") from exc

    def _init_schema(self):
        with self._connection.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS bookings (
                    id SERIAL PRIMARY KEY, customer_name TEXT NOT NULL,
                    phone TEXT NOT NULL, appliance TEXT NOT NULL, problem TEXT NOT NULL,
                    address TEXT NOT NULL, landmark TEXT, preferred_slot TEXT NOT NULL,
                    status TEXT NOT NULL, technician_id TEXT, created_at TIMESTAMPTZ NOT NULL
                )
            """)
        self._connection.commit()

    def create(self, booking: dict) -> dict:
        record = dict(booking)
        record.setdefault("status", "pending")
        record.setdefault("created_at", datetime.now(timezone.utc).isoformat())
        if self._connection:
            fields = ["customer_name","phone","appliance","problem","address","landmark","preferred_slot","status","technician_id"]
            values = [record.get(f, "") for f in fields]
            with self._connection.cursor() as cur:
                cur.execute("INSERT INTO bookings (" + ",".join(fields) + ") VALUES (" +
                            ",".join(["%s"]*len(fields)) + ") RETURNING id", values)
                record["id"] = cur.fetchone()[0]
            self._connection.commit()
        else:
            record["id"] = len(self._memory) + 1
            self._memory.append(record)
        return record

    def update_status(self, booking_id: int, status: str) -> bool:
        if self._connection:
            with self._connection.cursor() as cur:
                cur.execute("UPDATE bookings SET status=%s WHERE id=%s", (status, booking_id))
                changed = cur.rowcount > 0
            self._connection.commit()
            return changed
        for item in self._memory:
            if item["id"] == booking_id:
                item["status"] = status
                return True
        return False

    def list_all(self):
        if self._connection:
            with self._connection.cursor() as cur:
                cur.execute("SELECT id, customer_name, phone, appliance, problem, address, landmark, preferred_slot, status, technician_id FROM bookings ORDER BY id")
                cols = [d.name for d in cur.description]
                return [dict(zip(cols, row)) for row in cur.fetchall()]
        return list(self._memory)
