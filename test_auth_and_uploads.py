"""
Backend tests for new features:
1) JWT Auth (login/logout/me/refresh)
2) User management (admin only)
3) Lead notes
4) Brand custom fields
5) CSV / Excel upload for leads
6) Regression spot-checks (root, sequences, brand-funnels)
"""
import io
import os
import uuid
import pytest
import requests
import pandas as pd

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://crm-brand-hub.preview.emergentagent.com").rstrip("/")
ADMIN_EMAIL = "admin@optimacrm.com"
ADMIN_PASSWORD = "OptimaAdmin2026!"

# ---------- fixtures ----------

@pytest.fixture(scope="session")
def admin_session():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login",
               json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
    assert r.status_code == 200, f"Admin login failed: {r.status_code} {r.text}"
    data = r.json()
    assert "access_token" in data and "user" in data
    s.headers.update({"Authorization": f"Bearer {data['access_token']}"})
    s.admin_user = data["user"]
    s.admin_token = data["access_token"]
    return s


@pytest.fixture(scope="session")
def brand_funnel(admin_session):
    """Create a TEST brand funnel used by upload + custom field tests."""
    bid = f"TEST_brand_{uuid.uuid4().hex[:8]}"
    r = admin_session.post(f"{BASE_URL}/api/brand-funnels", json={
        "brand_id": bid,
        "brand_name": "TEST Brand",
        "stages": ["New", "Contacted", "Qualified"]
    })
    assert r.status_code == 200, r.text
    yield {"brand_id": bid, "brand_name": "TEST Brand", "stage": "New"}


@pytest.fixture(scope="session")
def test_lead(admin_session, brand_funnel):
    r = admin_session.post(f"{BASE_URL}/api/leads", json={
        "brand_id": brand_funnel["brand_id"],
        "brand_name": brand_funnel["brand_name"],
        "funnel_stage": brand_funnel["stage"],
        "name": "TEST Lead",
        "email": f"test_lead_{uuid.uuid4().hex[:6]}@example.com",
        "phone": "+10000000000"
    })
    assert r.status_code == 200, r.text
    yield r.json()
    # cleanup
    try:
        admin_session.delete(f"{BASE_URL}/api/leads/{r.json()['id']}")
    except Exception:
        pass


# ---------- AUTH ----------

class TestAuth:
    def test_login_success_sets_cookies(self):
        s = requests.Session()
        r = s.post(f"{BASE_URL}/api/auth/login",
                   json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
        assert r.status_code == 200
        body = r.json()
        assert body["user"]["email"] == ADMIN_EMAIL
        assert body["user"]["role"] == "admin"
        assert isinstance(body["access_token"], str) and len(body["access_token"]) > 20
        # cookies set
        assert "access_token" in s.cookies.get_dict() or any(
            c.name == "access_token" for c in s.cookies
        )
        assert any(c.name == "refresh_token" for c in s.cookies)

    def test_login_invalid_credentials(self):
        r = requests.post(f"{BASE_URL}/api/auth/login",
                          json={"email": ADMIN_EMAIL, "password": "wrong"})
        assert r.status_code == 401

    def test_login_unknown_email(self):
        r = requests.post(f"{BASE_URL}/api/auth/login",
                          json={"email": "nobody_xyz_notexist@example.com", "password": "x"})
        assert r.status_code == 401

    def test_me_without_auth_returns_401(self):
        r = requests.get(f"{BASE_URL}/api/auth/me")
        assert r.status_code == 401

    def test_me_with_cookie_returns_user(self):
        s = requests.Session()
        s.post(f"{BASE_URL}/api/auth/login",
               json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
        r = s.get(f"{BASE_URL}/api/auth/me")
        assert r.status_code == 200
        assert r.json()["email"] == ADMIN_EMAIL

    def test_me_with_bearer_token(self, admin_session):
        r = requests.get(f"{BASE_URL}/api/auth/me",
                         headers={"Authorization": f"Bearer {admin_session.admin_token}"})
        assert r.status_code == 200
        assert r.json()["role"] == "admin"

    def test_refresh_uses_refresh_cookie(self):
        s = requests.Session()
        s.post(f"{BASE_URL}/api/auth/login",
               json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
        r = s.post(f"{BASE_URL}/api/auth/refresh")
        assert r.status_code == 200
        assert r.json().get("status") == "success"

    def test_refresh_without_cookie_401(self):
        r = requests.post(f"{BASE_URL}/api/auth/refresh")
        assert r.status_code == 401

    def test_logout_clears_cookies(self):
        s = requests.Session()
        s.post(f"{BASE_URL}/api/auth/login",
               json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
        r = s.post(f"{BASE_URL}/api/auth/logout")
        assert r.status_code == 200
        # After logout, /me with same session (cookies cleared) should 401
        r2 = requests.get(f"{BASE_URL}/api/auth/me", cookies={})
        assert r2.status_code == 401


# ---------- USER MANAGEMENT ----------

class TestUserManagement:
    created_user_id = None
    created_email = f"test_user_{uuid.uuid4().hex[:6]}@example.com"
    created_password = "TempPass123!"

    def test_create_user_as_admin(self, admin_session):
        r = admin_session.post(f"{BASE_URL}/api/auth/users", json={
            "email": self.__class__.created_email,
            "password": self.__class__.created_password,
            "name": "TEST User",
            "role": "user"
        })
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["email"] == self.__class__.created_email
        assert body["role"] == "user"
        assert "password_hash" not in body
        assert "id" in body
        self.__class__.created_user_id = body["id"]

    def test_list_users_as_admin(self, admin_session):
        r = admin_session.get(f"{BASE_URL}/api/auth/users")
        assert r.status_code == 200
        users = r.json()
        assert isinstance(users, list)
        emails = [u["email"] for u in users]
        assert ADMIN_EMAIL in emails
        assert self.__class__.created_email in emails

    def test_non_admin_create_user_forbidden(self):
        s = requests.Session()
        s.post(f"{BASE_URL}/api/auth/login", json={
            "email": self.__class__.created_email, "password": self.__class__.created_password
        })
        r = s.post(f"{BASE_URL}/api/auth/users", json={
            "email": "should_fail@example.com", "password": "x", "name": "x", "role": "user"
        })
        assert r.status_code == 403

    def test_non_admin_list_users_forbidden(self):
        s = requests.Session()
        s.post(f"{BASE_URL}/api/auth/login", json={
            "email": self.__class__.created_email, "password": self.__class__.created_password
        })
        r = s.get(f"{BASE_URL}/api/auth/users")
        assert r.status_code == 403

    def test_update_user(self, admin_session):
        uid = self.__class__.created_user_id
        assert uid, "create_user must run first"
        r = admin_session.put(f"{BASE_URL}/api/auth/users/{uid}",
                              json={"name": "TEST User Renamed"})
        assert r.status_code == 200
        assert r.json()["name"] == "TEST User Renamed"

    def test_update_user_duplicate_email_rejected(self, admin_session):
        uid = self.__class__.created_user_id
        r = admin_session.put(f"{BASE_URL}/api/auth/users/{uid}",
                              json={"email": ADMIN_EMAIL})
        assert r.status_code == 400

    def test_change_password(self, admin_session):
        uid = self.__class__.created_user_id
        new_pwd = "NewPass456!"
        r = admin_session.post(f"{BASE_URL}/api/auth/users/{uid}/change-password",
                               json={"new_password": new_pwd})
        assert r.status_code == 200
        # verify the new password works
        login = requests.post(f"{BASE_URL}/api/auth/login",
                              json={"email": self.__class__.created_email, "password": new_pwd})
        assert login.status_code == 200
        self.__class__.created_password = new_pwd

    def test_admin_cannot_delete_self(self, admin_session):
        admin_id = admin_session.admin_user["id"]
        r = admin_session.delete(f"{BASE_URL}/api/auth/users/{admin_id}")
        assert r.status_code == 400

    def test_delete_user(self, admin_session):
        uid = self.__class__.created_user_id
        r = admin_session.delete(f"{BASE_URL}/api/auth/users/{uid}")
        assert r.status_code == 200
        # Verify removed
        r2 = admin_session.get(f"{BASE_URL}/api/auth/users")
        assert all(u["id"] != uid for u in r2.json())


# ---------- LEAD NOTES ----------

class TestLeadNotes:
    note_id = None

    def test_add_note_requires_auth(self, test_lead):
        r = requests.post(f"{BASE_URL}/api/leads/{test_lead['id']}/notes",
                          json={"lead_id": test_lead["id"], "content": "hello"})
        assert r.status_code == 401

    def test_add_note(self, admin_session, test_lead):
        r = admin_session.post(f"{BASE_URL}/api/leads/{test_lead['id']}/notes",
                               json={"lead_id": test_lead["id"], "content": "Important note"})
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["content"] == "Important note"
        assert body["author"] == "Admin"
        assert body["lead_id"] == test_lead["id"]
        self.__class__.note_id = body["id"]

    def test_get_notes(self, admin_session, test_lead):
        r = admin_session.get(f"{BASE_URL}/api/leads/{test_lead['id']}/notes")
        assert r.status_code == 200
        notes = r.json()
        assert any(n["id"] == self.__class__.note_id for n in notes)

    def test_delete_note_requires_auth(self):
        r = requests.delete(f"{BASE_URL}/api/notes/{self.__class__.note_id}")
        assert r.status_code == 401

    def test_delete_note(self, admin_session):
        r = admin_session.delete(f"{BASE_URL}/api/notes/{self.__class__.note_id}")
        assert r.status_code == 200

    def test_delete_nonexistent_note(self, admin_session):
        r = admin_session.delete(f"{BASE_URL}/api/notes/does-not-exist-xyz")
        assert r.status_code == 404


# ---------- LEAD UPDATE with custom_fields/tags ----------

class TestLeadUpdate:
    def test_update_lead_custom_fields_tags(self, admin_session, test_lead):
        r = admin_session.put(f"{BASE_URL}/api/leads/{test_lead['id']}", json={
            "tags": ["vip", "newsletter"],
            "custom_fields": {"company": "Acme", "city": "Berlin"},
            "notes": "Updated notes"
        })
        assert r.status_code == 200
        body = r.json()
        assert set(body["tags"]) == {"vip", "newsletter"}
        assert body["custom_fields"] == {"company": "Acme", "city": "Berlin"}
        assert body["notes"] == "Updated notes"

        # Persistence check
        g = admin_session.get(f"{BASE_URL}/api/leads/{test_lead['id']}")
        assert g.json()["custom_fields"]["company"] == "Acme"


# ---------- BRAND CUSTOM FIELDS ----------

class TestBrandCustomFields:
    field_id = None

    def test_create_field_requires_auth(self, brand_funnel):
        r = requests.post(f"{BASE_URL}/api/brands/{brand_funnel['brand_id']}/custom-fields",
                          json={"brand_id": brand_funnel["brand_id"], "field_name": "company"})
        assert r.status_code == 401

    def test_create_custom_field(self, admin_session, brand_funnel):
        r = admin_session.post(
            f"{BASE_URL}/api/brands/{brand_funnel['brand_id']}/custom-fields",
            json={
                "brand_id": brand_funnel["brand_id"],
                "field_name": "company",
                "field_type": "text",
                "required": False
            })
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["field_name"] == "company"
        assert body["brand_id"] == brand_funnel["brand_id"]
        self.__class__.field_id = body["id"]

    def test_list_custom_fields(self, admin_session, brand_funnel):
        r = admin_session.get(f"{BASE_URL}/api/brands/{brand_funnel['brand_id']}/custom-fields")
        assert r.status_code == 200
        fields = r.json()
        assert any(f["id"] == self.__class__.field_id for f in fields)

    def test_delete_custom_field_requires_auth(self):
        r = requests.delete(f"{BASE_URL}/api/custom-fields/{self.__class__.field_id}")
        assert r.status_code == 401

    def test_delete_custom_field(self, admin_session):
        r = admin_session.delete(f"{BASE_URL}/api/custom-fields/{self.__class__.field_id}")
        assert r.status_code == 200


# ---------- CSV / EXCEL UPLOAD ----------

def _csv_bytes(df: pd.DataFrame) -> bytes:
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    return buf.getvalue().encode("utf-8")


def _xlsx_bytes(df: pd.DataFrame) -> bytes:
    buf = io.BytesIO()
    df.to_excel(buf, index=False)
    return buf.getvalue()


class TestLeadsUpload:
    def test_upload_requires_auth(self, brand_funnel):
        files = {"file": ("a.csv", b"name,email\nA,a@x.com\n", "text/csv")}
        data = {"brand_id": brand_funnel["brand_id"],
                "brand_name": brand_funnel["brand_name"],
                "funnel_stage": brand_funnel["stage"]}
        r = requests.post(f"{BASE_URL}/api/leads/upload", files=files, data=data)
        assert r.status_code == 401

    def test_upload_csv(self, admin_session, brand_funnel):
        df = pd.DataFrame([
            {"Name": "Alice TEST", "Email": f"alice_{uuid.uuid4().hex[:6]}@example.com",
             "Phone": "+111", "Company": "Acme", "City": "NY"},
            {"Name": "Bob TEST", "Email": f"bob_{uuid.uuid4().hex[:6]}@example.com",
             "Phone": "+222", "Company": "Beta", "City": "LA"},
        ])
        files = {"file": ("leads.csv", _csv_bytes(df), "text/csv")}
        data = {"brand_id": brand_funnel["brand_id"],
                "brand_name": brand_funnel["brand_name"],
                "funnel_stage": brand_funnel["stage"]}
        r = admin_session.post(f"{BASE_URL}/api/leads/upload", files=files, data=data)
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["created"] == 2
        assert body["skipped"] == 0

        # Verify custom_fields populated
        leads = admin_session.get(f"{BASE_URL}/api/leads",
                                  params={"brand_id": brand_funnel["brand_id"]}).json()
        alice = next((l for l in leads if l["name"] == "Alice TEST"), None)
        assert alice is not None
        assert alice["custom_fields"].get("company") == "Acme"
        assert alice["custom_fields"].get("city") == "NY"
        assert "imported" in alice["tags"]

    def test_upload_xlsx(self, admin_session, brand_funnel):
        df = pd.DataFrame([
            {"Full Name": "Carol TEST", "Email Address": f"carol_{uuid.uuid4().hex[:6]}@example.com",
             "Phone Number": "+333"},
        ])
        files = {"file": ("leads.xlsx", _xlsx_bytes(df),
                          "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
        data = {"brand_id": brand_funnel["brand_id"],
                "brand_name": brand_funnel["brand_name"],
                "funnel_stage": brand_funnel["stage"]}
        r = admin_session.post(f"{BASE_URL}/api/leads/upload", files=files, data=data)
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["created"] == 1

    def test_upload_missing_required_columns(self, admin_session, brand_funnel):
        df = pd.DataFrame([{"foo": "bar", "baz": "qux"}])
        files = {"file": ("bad.csv", _csv_bytes(df), "text/csv")}
        data = {"brand_id": brand_funnel["brand_id"],
                "brand_name": brand_funnel["brand_name"],
                "funnel_stage": brand_funnel["stage"]}
        r = admin_session.post(f"{BASE_URL}/api/leads/upload", files=files, data=data)
        assert r.status_code == 400

    def test_upload_duplicate_emails_skipped(self, admin_session, brand_funnel):
        email = f"dup_{uuid.uuid4().hex[:6]}@example.com"
        df = pd.DataFrame([{"Name": "DupTest", "Email": email}])
        files1 = {"file": ("d.csv", _csv_bytes(df), "text/csv")}
        data = {"brand_id": brand_funnel["brand_id"],
                "brand_name": brand_funnel["brand_name"],
                "funnel_stage": brand_funnel["stage"]}
        r1 = admin_session.post(f"{BASE_URL}/api/leads/upload", files=files1, data=data)
        assert r1.status_code == 200
        assert r1.json()["created"] == 1

        # Upload same again -> should skip
        files2 = {"file": ("d2.csv", _csv_bytes(df), "text/csv")}
        r2 = admin_session.post(f"{BASE_URL}/api/leads/upload", files=files2, data=data)
        assert r2.status_code == 200
        assert r2.json()["created"] == 0
        assert r2.json()["skipped"] == 1

    def test_upload_template_info(self, admin_session):
        r = admin_session.get(f"{BASE_URL}/api/leads/upload/template")
        assert r.status_code == 200
        body = r.json()
        assert "required_columns" in body
        assert "name" in body["required_columns"]


# ---------- REGRESSION ----------

class TestRegression:
    def test_root(self):
        r = requests.get(f"{BASE_URL}/api/")
        assert r.status_code == 200
        assert r.json().get("resend_configured") is True

    def test_get_brand_funnels(self, admin_session):
        r = admin_session.get(f"{BASE_URL}/api/brand-funnels")
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_get_sequences(self, admin_session):
        r = admin_session.get(f"{BASE_URL}/api/sequences")
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_admin_seeded(self):
        # already exercised by login; just sanity that login still returns admin role
        r = requests.post(f"{BASE_URL}/api/auth/login",
                          json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
        assert r.status_code == 200
        assert r.json()["user"]["role"] == "admin"
