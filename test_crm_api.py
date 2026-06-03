"""
Backend API tests for Multi-brand CRM
Covers: brand-funnels, leads CRUD, emails (pending), email history,
calls log/history, whatsapp send (pending)/history
"""
import os
import uuid
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://crm-brand-hub.preview.emergentagent.com").rstrip("/")
API = f"{BASE_URL}/api"

EXPECTED_BRANDS = {"optimaviz", "taskgo", "idao", "optimaclean", "nestwise"}


@pytest.fixture(scope="session")
def client():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


# ------------------ Health ------------------
class TestHealth:
    def test_root(self, client):
        r = client.get(f"{API}/")
        assert r.status_code == 200
        assert "message" in r.json()


# ------------------ Brand Funnels ------------------
class TestBrandFunnels:
    def test_get_all_brand_funnels(self, client):
        r = client.get(f"{API}/brand-funnels")
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data, list)
        assert len(data) >= 5, f"Expected at least 5 brand funnels, got {len(data)}"
        brand_ids = {b["brand_id"].lower() for b in data}
        missing = EXPECTED_BRANDS - brand_ids
        assert not missing, f"Missing brand funnels: {missing}. Found: {brand_ids}"
        # Verify shape
        for b in data:
            assert "brand_id" in b and "brand_name" in b and "stages" in b
            assert isinstance(b["stages"], list) and len(b["stages"]) >= 1

    @pytest.mark.parametrize("brand_id,expected_stage_keyword", [
        ("optimaviz", "Demo"),
        ("taskgo", "Platform"),
        ("idao", "Training"),
        ("optimaclean", "Inquiry"),
        ("nestwise", "Inquiry"),
    ])
    def test_get_specific_brand_funnel(self, client, brand_id, expected_stage_keyword):
        r = client.get(f"{API}/brand-funnels/{brand_id}")
        assert r.status_code == 200, f"GET brand-funnels/{brand_id} returned {r.status_code}: {r.text}"
        data = r.json()
        assert data["brand_id"].lower() == brand_id
        assert isinstance(data["stages"], list)
        # Look for known keyword in any stage (case-insensitive)
        joined = " ".join(data["stages"]).lower()
        assert expected_stage_keyword.lower() in joined, (
            f"Expected stage containing '{expected_stage_keyword}' in {data['stages']}"
        )

    def test_get_brand_funnel_not_found(self, client):
        r = client.get(f"{API}/brand-funnels/nonexistent-brand-xyz")
        assert r.status_code == 404


# ------------------ Leads CRUD ------------------
@pytest.fixture(scope="class")
def created_lead(client):
    """Create a lead used across tests; cleanup after class."""
    payload = {
        "brand_id": "taskgo",
        "brand_name": "TaskGo",
        "funnel_stage": "Signed Up (unverified)",
        "name": f"TEST_Lead_{uuid.uuid4().hex[:6]}",
        "email": f"test_{uuid.uuid4().hex[:6]}@example.com",
        "phone": "+15551234567",
        "notes": "Created during automated testing",
        "tags": ["TEST"],
        "custom_fields": {"source": "pytest"},
    }
    r = client.post(f"{API}/leads", json=payload)
    assert r.status_code == 200, f"Create lead failed: {r.status_code} {r.text}"
    data = r.json()
    yield data
    # Cleanup
    client.delete(f"{API}/leads/{data['id']}")


class TestLeads:
    def test_get_all_leads(self, client):
        r = client.get(f"{API}/leads")
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data, list)
        # Per request, sample data has been seeded -> 6 leads exist
        assert len(data) >= 1

    def test_create_lead_persisted(self, client, created_lead):
        # Validate creation response shape
        assert created_lead["brand_id"] == "taskgo"
        assert created_lead["name"].startswith("TEST_Lead_")
        assert "id" in created_lead
        # Verify persistence via GET
        r = client.get(f"{API}/leads/{created_lead['id']}")
        assert r.status_code == 200
        got = r.json()
        assert got["id"] == created_lead["id"]
        assert got["email"] == created_lead["email"]
        assert got["funnel_stage"] == "Signed Up (unverified)"

    def test_get_leads_filtered_by_brand(self, client, created_lead):
        r = client.get(f"{API}/leads", params={"brand_id": "taskgo"})
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data, list)
        assert len(data) >= 1
        # All returned leads should belong to taskgo
        for lead in data:
            assert lead["brand_id"] == "taskgo", f"Filter leaked non-taskgo lead: {lead}"
        # Our created lead must be in the result
        assert any(l["id"] == created_lead["id"] for l in data)

    def test_get_specific_lead(self, client, created_lead):
        r = client.get(f"{API}/leads/{created_lead['id']}")
        assert r.status_code == 200
        assert r.json()["id"] == created_lead["id"]

    def test_get_lead_404(self, client):
        r = client.get(f"{API}/leads/does-not-exist-xyz")
        assert r.status_code == 404

    def test_update_lead_funnel_stage(self, client, created_lead):
        r = client.put(
            f"{API}/leads/{created_lead['id']}",
            json={"funnel_stage": "Verified"},
        )
        assert r.status_code == 200, f"Update failed: {r.text}"
        updated = r.json()
        assert updated["funnel_stage"] == "Verified"
        # GET to confirm persistence
        r2 = client.get(f"{API}/leads/{created_lead['id']}")
        assert r2.status_code == 200
        assert r2.json()["funnel_stage"] == "Verified"


# ------------------ Emails ------------------
class TestEmails:
    def test_send_email_pending_without_api_key(self, client, created_lead):
        payload = {
            "lead_id": created_lead["id"],
            "subject": "TEST_Welcome",
            "html_content": "<p>Hello from pytest</p>",
        }
        r = client.post(f"{API}/emails/send", json=payload)
        assert r.status_code == 200, f"Send email failed: {r.status_code} {r.text}"
        data = r.json()
        assert data["status"] == "pending", (
            f"Expected status 'pending' without RESEND_API_KEY, got: {data}"
        )
        assert "email_id" in data

    def test_get_email_history_for_lead(self, client, created_lead):
        r = client.get(f"{API}/emails/history/{created_lead['id']}")
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data, list)
        assert len(data) >= 1
        # Validate latest entry shape
        item = data[0]
        assert item["lead_id"] == created_lead["id"]
        assert item["status"] in ("pending", "sent", "failed")
        assert item["recipient_email"] == created_lead["email"]

    def test_get_all_email_history(self, client):
        r = client.get(f"{API}/emails/history")
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data, list)
        assert len(data) >= 1


# ------------------ Calls ------------------
class TestCalls:
    def test_log_call(self, client, created_lead):
        payload = {"lead_id": created_lead["id"], "notes": "TEST call note"}
        r = client.post(f"{API}/calls/log", json=payload)
        assert r.status_code == 200, f"Call log failed: {r.text}"
        data = r.json()
        assert data["lead_id"] == created_lead["id"]
        assert data["status"] == "completed"
        assert data["phone_number"] == created_lead["phone"]

    def test_get_call_history_all(self, client):
        r = client.get(f"{API}/calls/history")
        assert r.status_code == 200, f"GET /calls/history failed: {r.status_code} {r.text}"
        data = r.json()
        assert isinstance(data, list)
        assert len(data) >= 1

    def test_get_call_history_for_lead(self, client, created_lead):
        r = client.get(f"{API}/calls/history/{created_lead['id']}")
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data, list)
        assert len(data) >= 1
        assert data[0]["lead_id"] == created_lead["id"]


# ------------------ WhatsApp ------------------
class TestWhatsApp:
    def test_send_whatsapp_pending(self, client, created_lead):
        payload = {"lead_id": created_lead["id"], "message": "TEST whatsapp from pytest"}
        r = client.post(f"{API}/whatsapp/send", json=payload)
        assert r.status_code == 200, f"WhatsApp send failed: {r.text}"
        data = r.json()
        assert data["status"] == "pending"
        assert "message_id" in data

    def test_get_whatsapp_history_for_lead(self, client, created_lead):
        r = client.get(f"{API}/whatsapp/history/{created_lead['id']}")
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data, list)
        assert len(data) >= 1
        assert data[0]["lead_id"] == created_lead["id"]
        assert data[0]["message"] == "TEST whatsapp from pytest"
        assert data[0]["status"] == "pending"
        assert data[0]["direction"] == "outbound"
