# Testing & Quality Assurance Documentation — Sabah Digital Force (SDF)

## Automated Test Suite (`tests/test_platform.py`)
The test suite verifies:
1. **Frontend Asset & Anti-Blank-Page Integrity:** Parses all 15 HTML pages in `frontend/` and verifies every referenced local CSS, JS, and SVG asset exists on disk and every HTML document contains meaningful static content.
2. **Authentication & Privilege Escalation Prevention:** Tests registration, verifies attempts to pass `role="super_admin"` are ignored/blocked, and validates PBKDF2 + JWT login flows.
3. **RBAC Enforcement:** Verifies unauthenticated and `customer`/`client` tokens receive `HTTP 403` on `/api/v1/admin/*` endpoints.
4. **Cross-Client Website Isolation:** Creates a second business client and verifies that Client B is blocked (`HTTP 403`) from accessing Client A's website (`GET /api/v1/client/websites/1`) and that the denial is recorded in `audit_logs`.
5. **Admin Configurable Pricing & Marketplace Checkout:** Tests admin package pricing updates, marketplace order creation, Billplz payment initiation, and idempotency.
6. **Billplz Webhook Tamper Rejection & Valid Confirmation:** Sends a forged `x_signature` callback (expects `HTTP 401`) followed by a valid HMAC-SHA256 signed callback (expects `HTTP 200` and order status transition to `confirmed` / `paid`).
7. **Live HTTP Server Smoke Test:** Starts `scripts/run_dev_server.py` on an ephemeral localhost port and verifies HTTP 200 responses across `/`, `/pages/*.html`, `/css/*.css`, `/js/*.js`, and `/api/health`.

## Environment Limitation Notice
Headless Chromium/Playwright browser automation is not installed in the sandbox build environment; therefore, real browser rendering was replaced by deterministic HTML/asset static verification and live HTTP endpoint smoke tests. Run Playwright locally against `http://localhost:8000` for visual screenshot verification.
