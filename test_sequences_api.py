"""
Backend API tests for Email Sequences / Drip Campaigns feature
Covers: sequence CRUD, enrollments (single/bulk/pause/resume/cancel),
auto-enrollment on lead create + funnel_stage update, scheduler processing,
duplicate prevention, placeholder substitution, email-history linkage.
"""
import os
import time
import uuid
import pytest
import requests

BASE_URL = os.environ.get(
    "REACT_APP_BACKEND_URL",
    "https://crm-brand-hub.preview.emergentagent.com",
).rstrip("/")
API = f"{BASE_URL}/api"

# Verified Resend test email (only verified address in testing mode)
VERIFIED_EMAIL = "onyrion1@gmail.com"
VERIFIED_LEAD_ID = "547c3964-1add-44ee-ad33-e484b59e96cb"


@pytest.fixture(scope="session")
def client():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    s.timeout = 30
    return s


def _new_seq_payload(trigger_stage=None, name_prefix="TEST_Seq"):
    return {
        "brand_id": "taskgo",
        "brand_name": "TaskGo",
        "name": f"{name_prefix}_{uuid.uuid4().hex[:6]}",
        "description": "Created by pytest",
        "trigger_stage": trigger_stage,
        "active": True,
        "steps": [
            {
                "step_number": 1,
                "name": "Welcome",
                "subject": "Hi {{name}}, welcome to {{brand}}",
                "html_content": "<p>Hello {{name}} - thanks for joining {{brand}}!</p>",
                "delay_days": 0,
            },
            {
                "step_number": 2,
                "name": "Follow-up",
                "subject": "Following up {{name}}",
                "html_content": "<p>{{name}}, just checking in.</p>",
                "delay_days": 1,
            },
        ],
    }


# ------------------ Sequences CRUD ------------------
class TestSequenceCRUD:
    created_id = None

    def test_create_sequence(self, client):
        r = client.post(f"{API}/sequences", json=_new_seq_payload())
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["brand_id"] == "taskgo"
        assert data["name"].startswith("TEST_Seq_")
        assert len(data["steps"]) == 2
        assert "id" in data
        TestSequenceCRUD.created_id = data["id"]

    def test_get_sequences_by_brand(self, client):
        r = client.get(f"{API}/sequences", params={"brand_id": "taskgo"})
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data, list)
        assert all(s["brand_id"] == "taskgo" for s in data)
        assert any(s["id"] == TestSequenceCRUD.created_id for s in data)

    def test_get_sequence_by_id(self, client):
        r = client.get(f"{API}/sequences/{TestSequenceCRUD.created_id}")
        assert r.status_code == 200
        assert r.json()["id"] == TestSequenceCRUD.created_id

    def test_get_sequence_404(self, client):
        r = client.get(f"{API}/sequences/does-not-exist-{uuid.uuid4().hex}")
        assert r.status_code == 404

    def test_update_sequence(self, client):
        payload = _new_seq_payload()
        payload["name"] = "TEST_Seq_Updated"
        payload["description"] = "updated description"
        r = client.put(f"{API}/sequences/{TestSequenceCRUD.created_id}", json=payload)
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["name"] == "TEST_Seq_Updated"
        assert data["description"] == "updated description"
        # Verify persistence
        r2 = client.get(f"{API}/sequences/{TestSequenceCRUD.created_id}")
        assert r2.json()["name"] == "TEST_Seq_Updated"

    def test_delete_sequence_cancels_enrollments(self, client):
        # Create a sequence + enroll a lead, then delete -> enrollment should be cancelled
        seq_r = client.post(f"{API}/sequences", json=_new_seq_payload())
        seq_id = seq_r.json()["id"]

        enr_r = client.post(
            f"{API}/enrollments/enroll",
            json={"lead_id": VERIFIED_LEAD_ID, "sequence_id": seq_id},
        )
        # might already be enrolled or not - accept 200 only
        assert enr_r.status_code == 200, enr_r.text
        enrollment_id = enr_r.json()["id"]

        del_r = client.delete(f"{API}/sequences/{seq_id}")
        assert del_r.status_code == 200

        # GET sequence -> 404
        assert client.get(f"{API}/sequences/{seq_id}").status_code == 404

        # Enrollment should be cancelled
        enrs = client.get(f"{API}/enrollments/lead/{VERIFIED_LEAD_ID}").json()
        match = next((e for e in enrs if e["id"] == enrollment_id), None)
        assert match is not None, "Enrollment not found after sequence delete"
        assert match["status"] == "cancelled", f"Expected cancelled, got {match['status']}"

    def test_delete_sequence_404(self, client):
        r = client.delete(f"{API}/sequences/no-such-{uuid.uuid4().hex}")
        assert r.status_code == 404


# ------------------ Enrollments ------------------
@pytest.fixture(scope="class")
def seq_for_enroll(client):
    r = client.post(f"{API}/sequences", json=_new_seq_payload())
    assert r.status_code == 200
    seq = r.json()
    yield seq
    client.delete(f"{API}/sequences/{seq['id']}")


@pytest.fixture(scope="class")
def temp_lead(client):
    """Create a temp lead in 'Inquiry' stage (no auto-enroll trigger)."""
    payload = {
        "brand_id": "taskgo",
        "brand_name": "TaskGo",
        "funnel_stage": "Inquiry",
        "name": "TEST_EnrollLead",
        "email": f"test_{uuid.uuid4().hex[:6]}@example.com",
        "phone": "+15550009999",
    }
    r = client.post(f"{API}/leads", json=payload)
    assert r.status_code == 200, r.text
    lead = r.json()
    yield lead
    client.delete(f"{API}/leads/{lead['id']}")


class TestEnrollments:
    def test_enroll_single(self, client, seq_for_enroll, temp_lead):
        r = client.post(
            f"{API}/enrollments/enroll",
            json={"lead_id": temp_lead["id"], "sequence_id": seq_for_enroll["id"]},
        )
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["lead_id"] == temp_lead["id"]
        assert data["sequence_id"] == seq_for_enroll["id"]
        assert data["current_step"] == 0
        assert data["status"] == "active"
        assert data["next_send_at"] is not None  # should be set to ~now

    def test_duplicate_enrollment_prevented(self, client, seq_for_enroll, temp_lead):
        r = client.post(
            f"{API}/enrollments/enroll",
            json={"lead_id": temp_lead["id"], "sequence_id": seq_for_enroll["id"]},
        )
        assert r.status_code == 400, f"Expected 400, got {r.status_code}: {r.text}"

    def test_get_enrollments_for_lead_includes_metadata(self, client, seq_for_enroll, temp_lead):
        r = client.get(f"{API}/enrollments/lead/{temp_lead['id']}")
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data, list) and len(data) >= 1
        match = next((e for e in data if e["sequence_id"] == seq_for_enroll["id"]), None)
        assert match is not None
        assert match.get("sequence_name", "").startswith("TEST_Seq_")
        assert match.get("total_steps") == 2

    def test_get_enrollments_for_sequence(self, client, seq_for_enroll, temp_lead):
        r = client.get(f"{API}/enrollments/sequence/{seq_for_enroll['id']}")
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data, list)
        assert any(e["lead_id"] == temp_lead["id"] for e in data)

    def test_pause_and_resume(self, client, seq_for_enroll, temp_lead):
        enrs = client.get(f"{API}/enrollments/lead/{temp_lead['id']}").json()
        enr_id = next(e["id"] for e in enrs if e["sequence_id"] == seq_for_enroll["id"])

        r = client.put(f"{API}/enrollments/{enr_id}/pause")
        assert r.status_code == 200
        after = client.get(f"{API}/enrollments/lead/{temp_lead['id']}").json()
        assert next(e for e in after if e["id"] == enr_id)["status"] == "paused"

        r = client.put(f"{API}/enrollments/{enr_id}/resume")
        assert r.status_code == 200
        after = client.get(f"{API}/enrollments/lead/{temp_lead['id']}").json()
        assert next(e for e in after if e["id"] == enr_id)["status"] == "active"

    def test_pause_404(self, client):
        assert client.put(f"{API}/enrollments/nope-{uuid.uuid4().hex}/pause").status_code == 404

    def test_cancel_enrollment(self, client, seq_for_enroll, temp_lead):
        enrs = client.get(f"{API}/enrollments/lead/{temp_lead['id']}").json()
        enr_id = next(e["id"] for e in enrs if e["sequence_id"] == seq_for_enroll["id"])
        r = client.delete(f"{API}/enrollments/{enr_id}")
        assert r.status_code == 200
        after = client.get(f"{API}/enrollments/lead/{temp_lead['id']}").json()
        assert next(e for e in after if e["id"] == enr_id)["status"] == "cancelled"


# ------------------ Bulk Enroll ------------------
class TestBulkEnroll:
    def test_bulk_enroll(self, client):
        # Create 2 fresh leads + a sequence
        seq_r = client.post(f"{API}/sequences", json=_new_seq_payload())
        seq_id = seq_r.json()["id"]
        try:
            lead_ids = []
            for _ in range(2):
                lr = client.post(f"{API}/leads", json={
                    "brand_id": "taskgo", "brand_name": "TaskGo",
                    "funnel_stage": "Inquiry",
                    "name": f"TEST_Bulk_{uuid.uuid4().hex[:5]}",
                    "email": f"bulk_{uuid.uuid4().hex[:6]}@example.com",
                    "phone": "+15550000000",
                })
                assert lr.status_code == 200
                lead_ids.append(lr.json()["id"])

            try:
                # Bulk enroll
                r = client.post(f"{API}/enrollments/bulk-enroll",
                                json={"lead_ids": lead_ids, "sequence_id": seq_id})
                assert r.status_code == 200, r.text
                data = r.json()
                assert data["enrolled_count"] == 2
                assert data["skipped_count"] == 0

                # Re-run -> should all be skipped (already enrolled)
                r2 = client.post(f"{API}/enrollments/bulk-enroll",
                                 json={"lead_ids": lead_ids, "sequence_id": seq_id})
                assert r2.status_code == 200
                assert r2.json()["skipped_count"] == 2
                assert r2.json()["enrolled_count"] == 0
            finally:
                for lid in lead_ids:
                    client.delete(f"{API}/leads/{lid}")
        finally:
            client.delete(f"{API}/sequences/{seq_id}")


# ------------------ Auto-enrollment on lead create / stage change ------------------
class TestAutoEnroll:
    def test_auto_enroll_on_create(self, client):
        # Sequence with trigger_stage = "AutoTrigger_<rand>"
        trigger = f"AutoTrigStage_{uuid.uuid4().hex[:5]}"
        seq_r = client.post(f"{API}/sequences", json=_new_seq_payload(trigger_stage=trigger))
        seq_id = seq_r.json()["id"]
        try:
            # Create a lead directly in that trigger stage
            lr = client.post(f"{API}/leads", json={
                "brand_id": "taskgo", "brand_name": "TaskGo",
                "funnel_stage": trigger,
                "name": "TEST_AutoCreate",
                "email": f"auto_{uuid.uuid4().hex[:6]}@example.com",
                "phone": "+15550001111",
            })
            assert lr.status_code == 200
            lead_id = lr.json()["id"]
            try:
                # Verify auto-enrollment
                enrs = client.get(f"{API}/enrollments/lead/{lead_id}").json()
                assert any(e["sequence_id"] == seq_id and e["status"] == "active"
                           for e in enrs), \
                    f"Lead not auto-enrolled on create. Enrollments: {enrs}"
            finally:
                client.delete(f"{API}/leads/{lead_id}")
        finally:
            client.delete(f"{API}/sequences/{seq_id}")

    def test_auto_enroll_on_stage_update(self, client):
        trigger = f"AutoTrigUpd_{uuid.uuid4().hex[:5]}"
        seq_r = client.post(f"{API}/sequences", json=_new_seq_payload(trigger_stage=trigger))
        seq_id = seq_r.json()["id"]
        try:
            lr = client.post(f"{API}/leads", json={
                "brand_id": "taskgo", "brand_name": "TaskGo",
                "funnel_stage": "Inquiry",
                "name": "TEST_AutoUpd",
                "email": f"upd_{uuid.uuid4().hex[:6]}@example.com",
                "phone": "+15550002222",
            })
            assert lr.status_code == 200
            lead_id = lr.json()["id"]
            try:
                # Sanity: no enrollment yet for that sequence
                pre = client.get(f"{API}/enrollments/lead/{lead_id}").json()
                assert not any(e["sequence_id"] == seq_id for e in pre)

                # Update stage to trigger
                u = client.put(f"{API}/leads/{lead_id}", json={"funnel_stage": trigger})
                assert u.status_code == 200

                post = client.get(f"{API}/enrollments/lead/{lead_id}").json()
                assert any(e["sequence_id"] == seq_id and e["status"] == "active"
                           for e in post), \
                    f"Lead not auto-enrolled after stage update: {post}"
            finally:
                client.delete(f"{API}/leads/{lead_id}")
        finally:
            client.delete(f"{API}/sequences/{seq_id}")


# ------------------ Scheduler / process-now ------------------
class TestSchedulerProcessing:
    def test_process_now_advances_step_and_logs_history(self, client):
        # Create sequence with 2 steps; enroll the verified-email lead
        seq_r = client.post(f"{API}/sequences", json=_new_seq_payload())
        seq_id = seq_r.json()["id"]
        try:
            # Make sure there is no active enrollment of this lead in this new seq
            enr_r = client.post(f"{API}/enrollments/enroll",
                                json={"lead_id": VERIFIED_LEAD_ID, "sequence_id": seq_id})
            assert enr_r.status_code == 200, enr_r.text
            enr_id = enr_r.json()["id"]

            # Trigger the scheduler
            t = client.post(f"{API}/sequences/process-now")
            assert t.status_code == 200, t.text

            # Give a moment for the resend send -> history write
            time.sleep(2)

            # Enrollment should advance to step 1 (i.e., current_step == 1)
            enrs = client.get(f"{API}/enrollments/lead/{VERIFIED_LEAD_ID}").json()
            match = next(e for e in enrs if e["id"] == enr_id)
            assert match["current_step"] == 1, (
                f"Expected current_step=1 after processing, got {match['current_step']}"
            )
            # next_send_at should be ~1 day in future (step 2 delay_days=1) and status active
            assert match["status"] == "active"
            assert match["next_send_at"] is not None

            # Email history should contain entry with sequence_id and sequence_step=1
            hist = client.get(f"{API}/emails/history/{VERIFIED_LEAD_ID}").json()
            seq_entries = [h for h in hist if h.get("sequence_id") == seq_id]
            assert seq_entries, f"No email_history entry tagged with sequence_id {seq_id}"
            first = seq_entries[0]
            assert first.get("sequence_step") == 1
            # Placeholder substitution check - {{name}} must have been replaced
            # Verified lead's name should appear (not the literal {{name}})
            assert "{{name}}" not in first["subject"]
            assert "{{name}}" not in first["html_content"]
            # Status should be one of sent/failed/pending (verified email -> usually sent)
            assert first["status"] in ("sent", "failed", "pending")
        finally:
            # Cleanup: delete sequence (cancels enrollments)
            client.delete(f"{API}/sequences/{seq_id}")

    def test_process_now_idempotent_when_no_due(self, client):
        # Just calling again should still 200 (no due items left for this loop)
        r = client.post(f"{API}/sequences/process-now")
        assert r.status_code == 200
