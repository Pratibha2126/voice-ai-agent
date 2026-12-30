"""PostgreSQL booking repository with an in-memory demo fallback."""
import os
from datetime import datetime, timezone


class BookingRepository:
    def __init__(self, database_url=None):
        self.database_url = database_url or os.getenv("DATABASE_URL")
        self._memory = []
        self._do_not_call = set()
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
                    id SERIAL PRIMARY KEY,
                    customer_name TEXT NOT NULL,
                    phone TEXT NOT NULL,
                    appliance TEXT NOT NULL,
                    problem TEXT NOT NULL,
                    address TEXT NOT NULL,
                    landmark TEXT,
                    preferred_slot TEXT NOT NULL,
                    status TEXT NOT NULL,
                    technician_id TEXT,
                    created_at TIMESTAMPTZ
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS do_not_call (
                    phone TEXT PRIMARY KEY,
                    created_at TIMESTAMPTZ NOT NULL
                )
            """)
        self._connection.commit()

    def create(self, booking: dict) -> dict:
        record = dict(booking)
        record.setdefault("status", "pending")
        record.setdefault("created_at", datetime.now(timezone.utc).isoformat())

        if self._connection:
            fields = [
                "customer_name", "phone", "appliance", "problem", "address",
                "landmark", "preferred_slot", "status", "technician_id",
            ]
            values = [record.get(field, "") for field in fields]
            with self._connection.cursor() as cur:
                cur.execute(
                    "INSERT INTO bookings (" + ", ".join(fields) + ") VALUES (" +
                    ", ".join(["%s"] * len(fields)) + ") RETURNING id",
                    values,
                )
                record["id"] = cur.fetchone()[0]
            self._connection.commit()
        else:
            record["id"] = len(self._memory) + 1
            self._memory.append(record)

        return record

    def is_slot_full(self, preferred_slot: str, capacity: int = 1) -> bool:
        if self._connection:
            with self._connection.cursor() as cur:
                cur.execute("""
                    SELECT COUNT(*) FROM bookings
                    WHERE lower(trim(preferred_slot)) = lower(trim(%s))
                    AND status IN ('pending', 'confirmed', 'reschedule_requested')
                """, (preferred_slot,))
                count = cur.fetchone()[0]
        else:
            slot = preferred_slot.strip().lower()
            count = sum(
                1 for item in self._memory
                if item.get("preferred_slot", "").strip().lower() == slot
                and item.get("status") in ("pending", "confirmed", "reschedule_requested")
            )
        return count >= capacity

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

    def update_preferred_slot(self, booking_id: int, preferred_slot: str) -> bool:
        if self._connection:
            with self._connection.cursor() as cur:
                cur.execute(
                    "UPDATE bookings SET preferred_slot=%s, status=%s WHERE id=%s",
                    (preferred_slot, "reschedule_requested", booking_id),
                )
                changed = cur.rowcount > 0
            self._connection.commit()
            return changed

        for item in self._memory:
            if item["id"] == booking_id:
                item["preferred_slot"] = preferred_slot
                item["status"] = "reschedule_requested"
                return True
        return False

    def add_do_not_call(self, phone: str) -> None:
        phone = phone.strip()
        if not phone:
            return
        if self._connection:
            with self._connection.cursor() as cur:
                cur.execute(
                    "INSERT INTO do_not_call (phone, created_at) VALUES (%s, %s) "
                    "ON CONFLICT (phone) DO NOTHING",
                    (phone, datetime.now(timezone.utc)),
                )
            self._connection.commit()
        else:
            self._do_not_call.add(phone)

    def is_do_not_call(self, phone: str) -> bool:
        phone = phone.strip()
        if not phone:
            return False
        if self._connection:
            with self._connection.cursor() as cur:
                cur.execute("SELECT 1 FROM do_not_call WHERE phone=%s", (phone,))
                return cur.fetchone() is not None
        return phone in self._do_not_call

    def list_all(self):
        if self._connection:
            with self._connection.cursor() as cur:
                cur.execute("""
                    SELECT id, customer_name, phone, appliance, problem, address,
                    landmark, preferred_slot, status, technician_id
                    FROM bookings ORDER BY id
                """)
                cols = [desc.name for desc in cur.description]
                return [dict(zip(cols, row)) for row in cur.fetchall()]
        return list(self._memory)
