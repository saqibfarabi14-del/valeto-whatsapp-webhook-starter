import hashlib
import hmac
from worker import verify_meta_signature, ValetoIntakeStore


def run_tests():
    secret = "test_meta_secret"
    body = b'{"entry":[{"changes":[{"value":{"messages":[{"id":"wamid.123"}]}}]}]}'
    good_sig = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()

    # 1. HMAC verification
    assert verify_meta_signature(body, good_sig, secret) is True
    assert verify_meta_signature(body, "sha256=deadbeef", secret) is False

    store = ValetoIntakeStore(":memory:")

    # 2. wamid dedupe drops retries cleanly
    assert store.dedupe_wamid("wamid.123", "example-tenant-a", "fixture-sender-a", now=1000.0) is True
    assert store.dedupe_wamid("wamid.123", "example-tenant-a", "fixture-sender-a", now=1002.0) is False

    # 3. Atomic slot lock prevents concurrent double-booking
    assert store.acquire_slot_lock("example-tenant-b", "2026-12-07T17:00Z", "REF-01", "fixture-sender-b", ttl_sec=90, now=1000.0) is True
    assert store.acquire_slot_lock("example-tenant-b", "2026-12-07T17:00Z", "REF-02", "fixture-sender-c", ttl_sec=90, now=1010.0) is False

    # 4. Expired unconfirmed lock is logged to reconciliation_audit and released
    findings = store.sweep_expired_locks(now=1100.0)
    assert len(findings) == 1 and findings[0]["booking_ref"] == "REF-01"
    audit_count = store.conn.execute("SELECT COUNT(*) FROM reconciliation_audit").fetchone()[0]
    assert audit_count == 1

    # 5. Confirmed slot is never expired by sweep
    assert store.acquire_slot_lock("example-tenant-b", "2026-12-07T17:00Z", "REF-02", "fixture-sender-c", ttl_sec=90, now=1101.0) is True
    assert store.confirm_slot("example-tenant-b", "2026-12-07T17:00Z", "REF-02") is True
    assert len(store.sweep_expired_locks(now=2000.0)) == 0

    print("ALL 5/5 VALETO STARTER TESTS PASSED.")


if __name__ == "__main__":
    run_tests()
