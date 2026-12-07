#!/usr/bin/env python3
import hashlib
import hmac
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = ROOT_DIR / "frontend"
SERVER_SCRIPT = ROOT_DIR / "scripts" / "run_dev_server.py"
X_SIG_KEY = "test-x-signature-key-sdf"


def get_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def sign_billplz(payload: dict, key: str) -> str:
    filtered = {k: ("" if v is None else str(v)) for k, v in payload.items() if k != "x_signature"}
    source = "|".join(f"{k}{filtered[k]}" for k in sorted(filtered.keys()))
    return hmac.new(key.encode("utf-8"), source.encode("utf-8"), hashlib.sha256).hexdigest()


def http_req(url: str, method: str = "GET", data=None, token: str = None):
    headers = {}
    body = None
    if data is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(data).encode("utf-8")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            raw = resp.read().decode("utf-8")
            try:
                return resp.status, json.loads(raw)
            except Exception:
                return resp.status, raw
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8")
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, raw


def test_frontend_html_and_assets():
    html_files = list(FRONTEND_DIR.rglob("*.html"))
    assert len(html_files) == 15, f"Expected 15 HTML files, found {len(html_files)}"

    asset_pattern = re.compile(r'(?:src|href)="([^"]+)"')
    for html_path in html_files:
        content = html_path.read_text(encoding="utf-8")
        assert len(content.strip()) > 400, f"HTML file {html_path} appears empty"
        for ref in asset_pattern.findall(content):
            if ref.startswith(("http://", "https://", "mailto:", "tel:", "#", "javascript:")):
                continue
            clean_ref = ref.split("?")[0].split("#")[0]
            if not clean_ref:
                continue
            resolved = (html_path.parent / clean_ref).resolve()
            assert resolved.exists(), f"Broken local asset/link '{ref}' in {html_path}"
    print("[PASS] 1. All 15 HTML pages verified: zero broken CSS/JS/SVG/page paths & anti-blank-page compliant.")


def test_live_server_and_security():
    port = get_free_port()
    base_url = f"http://127.0.0.1:{port}"
    with tempfile.TemporaryDirectory() as tmpdir:
        env = os.environ.copy()
        env["PORT"] = str(port)
        env["BILLPLZ_X_SIGNATURE_KEY"] = X_SIG_KEY
        proc = subprocess.Popen(
            [sys.executable, str(SERVER_SCRIPT)],
            cwd=tmpdir,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        try:
            for _ in range(40):
                try:
                    st, _ = http_req(f"{base_url}/api/health")
                    if st == 200:
                        break
                except Exception:
                    time.sleep(0.15)
            else:
                raise RuntimeError("Dev server failed to start in time")

            # 2. Live HTTP check across HTML pages & static assets
            for route in ["/", "/pages/services.html", "/pages/packages.html", "/pages/marketplace.html", "/pages/client-dashboard.html", "/pages/admin-dashboard.html", "/css/variables.css", "/js/main.js", "/assets/branding/sdf-logo.svg"]:
                st, _ = http_req(f"{base_url}{route}")
                assert st == 200, f"Expected 200 for {route}, got {st}"
            print("[PASS] 2. Live HTTP smoke test passed across frontend HTML pages, CSS, ES6 JS modules, and SVGs.")

            # 3. Admin login & RBAC verification
            st, admin_auth = http_req(f"{base_url}/api/v1/auth/login", "POST", {"email": "admin@sabahdigitalforce.my", "password": "ChangeMe@SDF2026!"})
            assert st == 200 and admin_auth["user"]["role"] == "super_admin"
            admin_token = admin_auth["access_token"]

            st, client1_auth = http_req(f"{base_url}/api/v1/auth/login", "POST", {"email": "demo.client@sabahdigitalforce.my", "password": "ClientDemo@2026!"})
            assert st == 200 and client1_auth["user"]["role"] == "client"
            client1_token = client1_auth["access_token"]

            # Client cannot access Admin endpoint
            st, _ = http_req(f"{base_url}/api/v1/admin/overview", "GET", token=client1_token)
            assert st == 403, f"Expected 403 when client accesses admin endpoint, got {st}"
            print("[PASS] 3. Authentication & RBAC enforcement verified (client blocked from /api/v1/admin/* with HTTP 403).")

            # 4. Register second client (attempting role escalation to super_admin must be ignored) & test cross-client isolation
            st, client2_auth = http_req(f"{base_url}/api/v1/auth/register", "POST", {
                "email": "attacker.client@sabahdigitalforce.my",
                "full_name": "Client Two",
                "phone": "+60199998888",
                "password": "StrongPassword@2026!",
                "account_type": "client",
                "role": "super_admin",
                "company_name": "Second Enterprise",
            })
            assert st == 201 and client2_auth["user"]["role"] == "client", "Role escalation must be prevented"
            client2_token = client2_auth["access_token"]

            # Client 2 tries to view Client 1's website (id=1)
            st, _ = http_req(f"{base_url}/api/v1/client/websites/1", "GET", token=client2_token)
            assert st == 403, f"Expected 403 for cross-client website access, got {st}"

            # Verify audit log recorded the unauthorized access attempt
            st, logs = http_req(f"{base_url}/api/v1/admin/audit-logs", "GET", token=admin_token)
            assert st == 200 and any(l["action"] == "unauthorized_website_access_attempt" for l in logs)
            print("[PASS] 4. Privilege escalation blocked & strict cross-client website isolation enforced + audit-logged.")

            # 5. Admin configures package price
            st, _ = http_req(f"{base_url}/api/v1/admin/packages/1", "PUT", {"price_myr": 1200.00}, token=admin_token)
            assert st == 200
            st, pkgs = http_req(f"{base_url}/api/v1/public/packages")
            assert st == 200 and pkgs[0]["price_label"] == "RM 1,200.00"
            print("[PASS] 5. Admin configurable package pricing workflow verified.")

            # 6. Marketplace order, Billplz payment initiation, tamper rejection, and valid webhook confirmation
            st, order = http_req(f"{base_url}/api/v1/marketplace/orders", "POST", {
                "customer_name": "Siti Aminah",
                "customer_email": "siti@example.my",
                "customer_phone": "+60123456789",
                "shipping_address": "No 12, Jalan Gaya, 88000 Kota Kinabalu, Sabah",
                "items": [{"product_id": 1, "quantity": 2}],
            })
            assert st == 201 and order["total_myr"] == 48.0

            st, pay = http_req(f"{base_url}/api/v1/payments/billplz/initiate", "POST", {
                "order_type": "marketplace_order",
                "order_number": order["order_number"],
            })
            assert st == 200
            pay_ref = pay["payment_reference"]

            # Forged webhook signature must fail with 401
            bad_payload = {"id": "bill_test_001", "paid": "true", "reference_2": pay_ref, "x_signature": "forged_signature_123"}
            st, _ = http_req(f"{base_url}/api/v1/payments/billplz/callback", "POST", bad_payload)
            assert st == 401, f"Expected 401 for forged Billplz webhook, got {st}"

            # Valid HMAC-SHA256 signed webhook must succeed
            valid_payload = {"id": "bill_test_001", "paid": "true", "reference_2": pay_ref}
            valid_payload["x_signature"] = sign_billplz(valid_payload, X_SIG_KEY)
            st, cb_res = http_req(f"{base_url}/api/v1/payments/billplz/callback", "POST", valid_payload)
            assert st == 200 and cb_res["status"] == "paid"
            print("[PASS] 6. Marketplace checkout, Billplz tampered webhook rejection (401), and signed webhook confirmation (200) verified.")
        finally:
            proc.terminate()
            proc.wait(timeout=5)
            local_db = ROOT_DIR / "sdf_local.db"
            if local_db.exists():
                local_db.unlink()


if __name__ == "__main__":
    test_frontend_html_and_assets()
    test_live_server_and_security()
    print("\nALL SABAH DIGITAL FORCE FULL-STACK VERIFICATION TESTS PASSED!")
