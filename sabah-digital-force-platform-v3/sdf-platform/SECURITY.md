# Security Architecture & Controls — Sabah Digital Force (SDF)

1. **Password Storage:** Passwords are hashed using `PBKDF2-HMAC-SHA256` with 310,000 iterations and 16-byte cryptographic random salts (`backend/app/core/security.py`). Plaintext passwords are never stored or logged.
2. **Authentication & Session Integrity:** Stateless HS256 JWT tokens signed with `SECRET_KEY` and enforced expiration (`exp`) claims.
3. **Role-Based Access Control (RBAC):** Four distinct roles (`super_admin`, `admin`, `client`, `customer`). Public registration strictly restricts self-registration to `customer` or `client`, preventing privilege escalation to `admin` or `super_admin`.
4. **Strict Client Isolation:** Every client website read/write endpoint enforces `get_owned_website_or_403` (`backend/app/core/deps.py`), verifying `website.client_id == current_client.id`. Cross-client access attempts return `HTTP 403` and write a security denial record to `audit_logs`.
5. **Billplz Webhook Tamper Protection:** Incoming callbacks at `/api/v1/payments/billplz/callback` verify the HMAC-SHA256 `X-Signature` header/field using constant-time `hmac.compare_digest` before updating invoice or order statuses.
6. **File Upload Hardening:** `/api/v1/uploads` validates file extensions, enforces a 5 MB size cap, inspects binary magic headers, strips original filenames in favor of random hex names, and rejects `<script>` tags inside SVG uploads.
7. **XSS & HTTP Security Headers:** Frontend rendering escapes all dynamic database fields (`escapeHtml()`), and the backend injects `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, and `Referrer-Policy`.
