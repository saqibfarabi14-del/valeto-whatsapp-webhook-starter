import hashlib
import hmac
import sqlite3
import time
from typing import Dict, Any, Optional, List


def verify_meta_signature(raw_body: bytes, signature_header: str, app_secret: str) -> bool:
    if not signature_header or not signature_header.startswith("sha256="):
        return False
    expected = "sha256=" + hmac.new(app_secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature_header)


class ValetoIntakeStore:
    """SQLite-backed reference implementation mirroring schema.sql semantics for instant local testing."""

    def __init__(self, db_path: str = ":memory:"):
        self.conn = sqlite3.connect(db_path)
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS inbound_messages (
                wamid TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                wa_id TEXT NOT NULL,
                received_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS slot_locks (
                tenant_id TEXT NOT NULL,
                slot_ts TEXT NOT NULL,
                booking_ref TEXT NOT NULL,
                wa_id TEXT NOT NULL,
                expires_at REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'locked',
                PRIMARY KEY (tenant_id, slot_ts)
            );
            CREATE TABLE IF NOT EXISTS reconciliation_audit (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tenant_id TEXT NOT NULL,
                booking_ref TEXT NOT NULL,
                slot_ts TEXT NOT NULL,
                reason TEXT NOT NULL,
                created_at REAL NOT NULL
            );
        """)
        self.conn.commit()

    def dedupe_wamid(self, wamid: str, tenant_id: str, wa_id: str, now: Optional[float] = None) -> bool:
        """Returns True if this is a NEW message; False if it is a duplicate Meta retry."""
        now = now if now is not None else time.time()
        cur = self.conn.execute(
            "INSERT OR IGNORE INTO inbound_messages (wamid, tenant_id, wa_id, received_at) VALUES (?, ?, ?, ?)",
            (wamid, tenant_id, wa_id, now),
        )
        self.conn.commit()
        return cur.rowcount == 1

    def acquire_slot_lock(
        self, tenant_id: str, slot_ts: str, booking_ref: str, wa_id: str, ttl_sec: int = 90, now: Optional[float] = None
    ) -> bool:
        """Atomically claims a slot unless an active lock or confirmed booking exists."""
        now = now if now is not None else time.time()
        self.sweep_expired_locks(now=now)
        cur = self.conn.execute(
            """INSERT OR IGNORE INTO slot_locks (tenant_id, slot_ts, booking_ref, wa_id, expires_at, status)
               VALUES (?, ?, ?, ?, ?, 'locked')""",
            (tenant_id, slot_ts, booking_ref, wa_id, now + ttl_sec),
        )
        self.conn.commit()
        return cur.rowcount == 1

    def confirm_slot(self, tenant_id: str, slot_ts: str, booking_ref: str) -> bool:
        cur = self.conn.execute(
            "UPDATE slot_locks SET status = 'confirmed' WHERE tenant_id = ? AND slot_ts = ? AND booking_ref = ?",
            (tenant_id, slot_ts, booking_ref),
        )
        self.conn.commit()
        return cur.rowcount == 1

    def sweep_expired_locks(self, now: Optional[float] = None) -> List[Dict[str, Any]]:
        """Moves expired unconfirmed locks into reconciliation_audit before clearing them."""
        now = now if now is not None else time.time()
        rows = self.conn.execute(
            "SELECT tenant_id, slot_ts, booking_ref FROM slot_locks WHERE status = 'locked' AND expires_at <= ?",
            (now,),
        ).fetchall()
        findings = []
        for tenant_id, slot_ts, booking_ref in rows:
            self.conn.execute(
                "INSERT INTO reconciliation_audit (tenant_id, booking_ref, slot_ts, reason, created_at) VALUES (?, ?, ?, 'expired_lock', ?)",
                (tenant_id, booking_ref, slot_ts, now),
            )
            self.conn.execute(
                "DELETE FROM slot_locks WHERE tenant_id = ? AND slot_ts = ? AND status = 'locked'",
                (tenant_id, slot_ts),
            )
            findings.append({"tenant_id": tenant_id, "slot_ts": slot_ts, "booking_ref": booking_ref})
        self.conn.commit()
        return findings
