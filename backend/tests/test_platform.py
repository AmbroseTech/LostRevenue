from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from app.billing.pesapal import PesapalPaymentProvider
from app.core.config import Settings
from app.revenue.calculator import calculate_experiment_significance, calculate_revenue_scenarios
from app.security.ssrf import SSRFError, validate_public_url


def _register_and_headers(client, email: str, name: str = "Test User") -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "StrongPassword123!"},
    )
    assert resp.status_code == 201, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


# ---------------- 1. SSRF PROTECTION ----------------
@pytest.mark.parametrize(
    "dangerous_url",
    [
        "http://localhost:8000",
        "http://127.0.0.1/admin",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.1/internal",
        "http://192.168.1.10/",
        "http://postgres:5432",
        "http://redis:6379",
        "http://ollama:11434",
        "http://metadata.google.internal/",
        "file:///etc/passwd",
        "ftp://example.com/data",
        "https://user:pass@example.com/",
    ],
)
def test_ssrf_blocks_dangerous_destinations(dangerous_url: str):
    with pytest.raises(SSRFError):
        validate_public_url(dangerous_url, resolve_dns=False)


def test_ssrf_allows_valid_public_url_without_dns():
    assert validate_public_url("https://example.com/pricing", resolve_dns=False) == "https://example.com/pricing"


# ---------------- 2. AUTH, RBAC & ISOLATION ----------------
def test_auth_lifecycle_and_workspace_isolation(client):
    headers_a = _register_and_headers(client, "alice@example.com", "Alice")
    headers_b = _register_and_headers(client, "bob@example.com", "Bob")

    me = client.get("/api/v1/auth/me", headers=headers_a)
    assert me.status_code == 200
    assert me.json()["email"] == "alice@example.com"

    # Non-admin cannot access admin endpoints
    admin_resp = client.get("/api/v1/admin/overview", headers=headers_a)
    assert admin_resp.status_code == 403

    # Alice runs a demo audit
    audit_resp = client.post("/api/v1/audits", json={"use_demo": True}, headers=headers_a)
    assert audit_resp.status_code == 202
    audit_id = audit_resp.json()["id"]

    # Bob cannot read Alice's audit
    forbidden = client.get(f"/api/v1/audits/{audit_id}", headers=headers_b)
    assert forbidden.status_code == 404

    # Alice can read her own audit and findings
    own = client.get(f"/api/v1/audits/{audit_id}", headers=headers_a)
    assert own.status_code == 200
    body = own.json()
    assert body["status"] == "completed"
    assert body["overall_score"] is not None
    assert len(body["findings"]) >= 5
    assert body["ai_status"] == "fallback"
    assert len(body["timeline"]) == 5


# ---------------- 3. REPORTS & PUBLIC SHARING ----------------
def test_public_sample_report_and_exports(client):
    # Seeded public demo report works unauthenticated
    pub = client.get("/api/v1/public/reports/acme-cloud-demo")
    assert pub.status_code == 200
    data = pub.json()
    assert data["is_demo"] is True
    assert data["overall_score"] > 0
    assert len(data["findings"]) >= 5
    for f in data["findings"]:
        assert "agency_note" not in f
        assert f["evidence"]

    # Create a private & public report and test PDF/Markdown/SVG exports
    headers = _register_and_headers(client, "reporter@example.com", "Reporter")
    audit = client.post("/api/v1/audits", json={"use_demo": True}, headers=headers).json()
    rep = client.post(
        "/api/v1/reports",
        json={"scan_job_id": audit["id"], "is_public": True, "title": "Client Opportunity Report"},
        headers=headers,
    )
    assert rep.status_code == 201
    rep_id = rep.json()["id"]

    md = client.get(f"/api/v1/reports/{rep_id}/export?format=markdown", headers=headers)
    assert md.status_code == 200
    assert "Client Opportunity Report" in md.text

    pdf = client.get(f"/api/v1/reports/{rep_id}/export?format=pdf", headers=headers)
    assert pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF")

    svg = client.get(f"/api/v1/reports/{rep_id}/export?format=scorecard", headers=headers)
    assert svg.status_code == 200
    assert "<svg" in svg.text


# ---------------- 4. REVENUE CALCULATOR & EXPERIMENTS ----------------
def test_revenue_calculator_accuracy():
    res = calculate_revenue_scenarios(
        business_model="ecommerce",
        monthly_visitors=20000,
        current_conversion_rate=2.0,
        average_order_value=50.0,
        target_rates=[2.2, 2.5, 3.0],
    )
    assert res["baseline"]["estimated_monthly_conversions"] == 400.0
    assert res["baseline"]["estimated_monthly_revenue_usd"] == 20000.0
    assert res["scenarios"][0]["monthly_revenue_difference_usd"] == 2000.0
    assert res["scenarios"][2]["monthly_revenue_difference_usd"] == 10000.0
    assert all(s["is_hypothetical"] for s in res["scenarios"])


def test_experiment_significance_guardrails():
    small = calculate_experiment_significance(30, 1, 30, 4)
    assert small["is_significant"] is False
    assert "Sample size too small" in small["verdict"]

    large = calculate_experiment_significance(2000, 40, 2000, 80)
    assert large["is_significant"] is True
    assert large["relative_lift_pct"] == 100.0


# ---------------- 5. BILLING & HIDDEN BACKEND PESAPAL ----------------
def test_billing_hides_provider_name_from_ui_and_upgrades_in_dev_mode(client):
    headers = _register_and_headers(client, "buyer@example.com", "Buyer")

    plans = client.get("/api/v1/billing/plans")
    assert plans.status_code == 200
    assert "pesapal" not in plans.text.lower()
    assert len(plans.json()["items"]) == 4

    checkout = client.post("/api/v1/billing/checkout", json={"plan_code": "pro"}, headers=headers)
    assert checkout.status_code == 200
    assert "pesapal" not in checkout.text.lower()
    assert checkout.json()["status"] == "completed"
    assert checkout.json()["is_development"] is True

    sub = client.get("/api/v1/billing/subscription", headers=headers)
    assert sub.status_code == 200
    assert "pesapal" not in sub.text.lower()
    assert sub.json()["subscription"]["plan_code"] == "pro"


def test_pesapal_v3_backend_provider_flow():
    settings = Settings(
        PAYMENT_PROVIDER="pesapal",
        PESAPAL_ENV="sandbox",
        PESAPAL_CONSUMER_KEY="test-key",
        PESAPAL_CONSUMER_SECRET="test-secret",
        PESAPAL_IPN_ID="",
    )
    provider = PesapalPaymentProvider(settings)

    mock_client = MagicMock()
    mock_client.__enter__.return_value = mock_client

    token_resp = MagicMock(status_code=200)
    token_resp.json.return_value = {"token": "jwt-pesapal-token"}

    ipn_resp = MagicMock(status_code=200)
    ipn_resp.json.return_value = {"ipn_id": "ipn-12345"}

    order_resp = MagicMock(status_code=200)
    order_resp.json.return_value = {
        "order_tracking_id": "trk-999",
        "redirect_url": "https://cybqa.pesapal.com/checkout/trk-999",
        "status": "200",
    }

    status_resp = MagicMock(status_code=200)
    status_resp.json.return_value = {
        "status_code": 1,
        "merchant_reference": "LR-PRO-ABC",
        "payment_method": "Card",
        "amount": 19.0,
        "currency": "USD",
        "payment_status_description": "Completed",
    }

    mock_client.post.side_effect = [token_resp, ipn_resp, order_resp, token_resp]
    mock_client.get.return_value = status_resp

    with patch("app.billing.pesapal.httpx.Client", return_value=mock_client):
        session = provider.create_checkout(
            merchant_reference="LR-PRO-ABC",
            amount=19.0,
            currency="USD",
            description="LostRevenue Pro",
            customer_email="buyer@example.com",
            customer_name="Jane Doe",
            callback_url="https://app.example.com/billing",
        )
        assert session.order_tracking_id == "trk-999"
        assert session.checkout_url.startswith("https://")
        assert session.is_development is False

        verified = provider.verify_transaction("trk-999")
        assert verified.status == "completed"
        assert verified.amount == 19.0


# ---------------- 6. ANALYTICS CSV IMPORT & DEDUP ----------------
def test_analytics_csv_import_and_duplicate_prevention(client):
    headers = _register_and_headers(client, "analyst@example.com", "Analyst")
    csv_body = "period_label,page_path,traffic_source,device_category,sessions,conversions,revenue\n2026-11,/pricing,organic,desktop,1000,30,1500\n2026-11,/pricing,paid,mobile,500,10,500\n"

    r1 = client.post(
        "/api/v1/analytics/import",
        files={"file": ("metrics.csv", csv_body.encode("utf-8"), "text/csv")},
        headers=headers,
    )
    assert r1.status_code == 201
    assert r1.json()["summary_metrics"]["total_sessions"] == 1500
    assert r1.json()["summary_metrics"]["total_revenue_usd"] == 2000.0

    # Duplicate upload rejected
    r2 = client.post(
        "/api/v1/analytics/import",
        files={"file": ("metrics.csv", csv_body.encode("utf-8"), "text/csv")},
        headers=headers,
    )
    assert r2.status_code == 409


# ---------------- 7. GOOGLE OAUTH SIGN-IN ----------------
def test_google_oauth_unconfigured_returns_disabled(client):
    r_status = client.get("/api/v1/auth/google/status")
    assert r_status.status_code == 200
    assert r_status.json()["enabled"] is False

    r_url = client.get("/api/v1/auth/google/url")
    assert r_url.status_code == 503


def test_google_oauth_url_and_callback_flow(client, monkeypatch):
    from app.core import config as config_module

    class _MockGoogleSettings(config_module.Settings):
        GOOGLE_CLIENT_ID: str = "google-test-client-id"
        GOOGLE_CLIENT_SECRET: str = "google-test-client-secret"
        GOOGLE_REDIRECT_URI: str = "http://localhost:3000/auth/google/callback"

    mock_settings = _MockGoogleSettings()
    monkeypatch.setattr("app.api.v1.auth.get_settings", lambda: mock_settings)
    monkeypatch.setattr("app.core.security.get_settings", lambda: mock_settings)

    r_status = client.get("/api/v1/auth/google/status")
    assert r_status.status_code == 200
    assert r_status.json()["enabled"] is True

    r_url = client.get("/api/v1/auth/google/url")
    assert r_url.status_code == 200
    data = r_url.json()
    assert data["authorization_url"].startswith("https://accounts.google.com/o/oauth2/v2/auth?")
    assert "google-test-client-id" in data["authorization_url"]
    state = data["state"]

    # Invalid state is rejected
    r_bad = client.post("/api/v1/auth/google/callback", json={"code": "abc", "state": "invalid-state"})
    assert r_bad.status_code == 400

    class _DummyResp:
        def __init__(self, payload):
            self._payload = payload

        def raise_for_status(self):
            return None

        def json(self):
            return self._payload

    profile_holder = {
        "profile": {
            "sub": "google-sub-12345",
            "email": "googleuser@example.com",
            "email_verified": True,
            "name": "Google User",
        }
    }

    monkeypatch.setattr("app.api.v1.auth.httpx.post", lambda *a, **k: _DummyResp({"access_token": "goog-tok"}))
    monkeypatch.setattr("app.api.v1.auth.httpx.get", lambda *a, **k: _DummyResp(profile_holder["profile"]))

    # First callback creates account + workspace and returns JWTs
    r_cb1 = client.post("/api/v1/auth/google/callback", json={"code": "valid-code", "state": state})
    assert r_cb1.status_code == 200
    cb1 = r_cb1.json()
    assert cb1["access_token"]
    assert cb1["user"]["email"] == "googleuser@example.com"
    assert cb1["user"]["full_name"] == "Google User"

    # Returning Google user with a changed email still resolves the same account & workspace via google_sub
    profile_holder["profile"] = {
        "sub": "google-sub-12345",
        "email": "googleuser.renamed@example.com",
        "email_verified": True,
        "name": "Google User",
    }
    r_cb2 = client.post("/api/v1/auth/google/callback", json={"code": "valid-code-2", "state": state})
    assert r_cb2.status_code == 200
    assert r_cb2.json()["user"]["id"] == cb1["user"]["id"]
    assert r_cb2.json()["user"]["email"] == "googleuser.renamed@example.com"

    # A different Google identity claiming the same email cannot overwrite the existing google_sub link
    profile_holder["profile"] = {
        "sub": "google-sub-different",
        "email": "googleuser.renamed@example.com",
        "email_verified": True,
        "name": "Reassigned User",
    }
    r_cb_reassigned = client.post("/api/v1/auth/google/callback", json={"code": "valid-code-reassigned", "state": state})
    assert r_cb_reassigned.status_code == 409

    # Restore original sub before testing soft-delete
    profile_holder["profile"] = {
        "sub": "google-sub-12345",
        "email": "googleuser.renamed@example.com",
        "email_verified": True,
        "name": "Google User",
    }

    # Soft-deleted account returning via Google gets 403 cleanly (not 500)
    r_del = client.delete("/api/v1/auth/account", headers={"Authorization": f"Bearer {cb1['access_token']}"})
    assert r_del.status_code == 200
    r_cb_deleted = client.post("/api/v1/auth/google/callback", json={"code": "valid-code-3", "state": state})
    assert r_cb_deleted.status_code == 403

    # Unverified password account with matching email is not silently taken over by Google sign-in
    _register_and_headers(client, "unverified@example.com", "Password User")
    profile_holder["profile"] = {
        "sub": "google-sub-99999",
        "email": "unverified@example.com",
        "email_verified": True,
        "name": "Google Unverified",
    }
    r_cb_conflict = client.post("/api/v1/auth/google/callback", json={"code": "valid-code-4", "state": state})
    assert r_cb_conflict.status_code == 409
