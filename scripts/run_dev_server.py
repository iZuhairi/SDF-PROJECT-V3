#!/usr/bin/env python3
import base64
import hashlib
import hmac
import http.server
import json
import mimetypes
import os
import re
import secrets
import socketserver
import sqlite3
import time
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = ROOT_DIR / "frontend"

PBKDF2_ITERATIONS = 310_000
SECRET_KEY = os.environ.get("SECRET_KEY", "dev-insecure-secret-key-change-in-production-sdf-2026")
BILLPLZ_X_SIGNATURE_KEY = os.environ.get("BILLPLZ_X_SIGNATURE_KEY", "test-x-signature-key-sdf")


def hash_password(plain_password: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", plain_password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${base64.b64encode(salt).decode()}${base64.b64encode(dk).decode()}"


def verify_password(plain_password: str, stored_hash: str) -> bool:
    try:
        scheme, iter_str, salt_b64, hash_b64 = stored_hash.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        actual_dk = hashlib.pbkdf2_hmac("sha256", plain_password.encode("utf-8"), base64.b64decode(salt_b64), int(iter_str))
        return hmac.compare_digest(actual_dk, base64.b64decode(hash_b64))
    except Exception:
        return False


def create_token(user_id: int, role: str) -> str:
    def b64e(b: bytes) -> str:
        return base64.urlsafe_b64encode(b).rstrip(b"=").decode("ascii")
    now = int(time.time())
    header = b64e(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    payload = b64e(json.dumps({"sub": str(user_id), "role": role, "iat": now, "exp": now + 28800}).encode())
    sig = hmac.new(SECRET_KEY.encode(), f"{header}.{payload}".encode(), hashlib.sha256).digest()
    return f"{header}.{payload}.{b64e(sig)}"


def decode_token(token: str):
    try:
        h, p, s = token.split(".")
        expected = hmac.new(SECRET_KEY.encode(), f"{h}.{p}".encode(), hashlib.sha256).digest()
        pad = "=" * (-len(s) % 4)
        if not hmac.compare_digest(expected, base64.urlsafe_b64decode((s + pad).encode())):
            return None
        pad_p = "=" * (-len(p) % 4)
        data = json.loads(base64.urlsafe_b64decode((p + pad_p).encode()).decode())
        if int(data.get("exp", 0)) < int(time.time()):
            return None
        return data
    except Exception:
        return None


def verify_billplz_sig(payload: dict, key: str) -> bool:
    provided = str(payload.get("x_signature", "")).strip()
    if not provided or not key:
        return False
    filtered = {k: ("" if v is None else str(v)) for k, v in payload.items() if k != "x_signature"}
    source = "|".join(f"{k}{filtered[k]}" for k in sorted(filtered.keys()))
    expected = hmac.new(key.encode(), source.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected.lower(), provided.lower())


def init_sqlite_db(db_path: str):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            phone TEXT,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL,
            is_active INTEGER DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS clients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER UNIQUE NOT NULL,
            company_name TEXT NOT NULL,
            ssm_number TEXT,
            industry TEXT,
            district TEXT,
            whatsapp_number TEXT,
            account_status TEXT DEFAULT 'active'
        );
        CREATE TABLE IF NOT EXISTS website_templates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slug TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            preview_image_url TEXT
        );
        CREATE TABLE IF NOT EXISTS client_websites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER NOT NULL,
            template_id INTEGER,
            site_name TEXT NOT NULL,
            subdomain_slug TEXT UNIQUE NOT NULL,
            publication_status TEXT DEFAULT 'draft',
            primary_color TEXT DEFAULT '#FFA700',
            secondary_color TEXT DEFAULT '#051329',
            logo_url TEXT DEFAULT '/assets/branding/sdf-logo.svg',
            tagline TEXT DEFAULT '',
            contact_email TEXT DEFAULT '',
            whatsapp_number TEXT DEFAULT '',
            hero_heading TEXT DEFAULT '',
            hero_subheading TEXT DEFAULT '',
            hero_body TEXT DEFAULT '',
            domain_name TEXT,
            hosting_plan TEXT DEFAULT 'SDF Managed Standard Hosting'
        );
        CREATE TABLE IF NOT EXISTS service_packages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            package_code TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            package_type TEXT NOT NULL,
            billing_period TEXT NOT NULL,
            price_myr REAL,
            is_price_configured INTEGER DEFAULT 0,
            price_label TEXT NOT NULL,
            features_json TEXT DEFAULT '[]',
            is_featured INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER NOT NULL,
            business_name TEXT NOT NULL,
            district TEXT DEFAULT 'Kota Kinabalu',
            category_slug TEXT DEFAULT 'sabah-food-beverage',
            category_name TEXT DEFAULT 'Add-On Sistem & Website',
            slug TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            short_description TEXT NOT NULL,
            description TEXT NOT NULL,
            price_myr REAL NOT NULL,
            stock_qty INTEGER DEFAULT 50,
            image_url TEXT,
            approval_status TEXT DEFAULT 'pending_approval',
            is_featured INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS marketplace_orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_number TEXT UNIQUE NOT NULL,
            customer_name TEXT NOT NULL,
            customer_email TEXT NOT NULL,
            customer_phone TEXT NOT NULL,
            shipping_address TEXT NOT NULL,
            total_myr REAL NOT NULL,
            order_status TEXT DEFAULT 'pending_payment',
            payment_status TEXT DEFAULT 'unpaid',
            items_json TEXT DEFAULT '[]',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            payment_reference TEXT UNIQUE NOT NULL,
            idempotency_key TEXT UNIQUE NOT NULL,
            order_type TEXT NOT NULL,
            order_number TEXT NOT NULL,
            billplz_bill_id TEXT,
            amount_myr REAL NOT NULL,
            status TEXT DEFAULT 'initiated',
            signature_verified INTEGER DEFAULT 0,
            reconciled INTEGER DEFAULT 0,
            webhook_payload TEXT
        );
        CREATE TABLE IF NOT EXISTS support_tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_number TEXT UNIQUE NOT NULL,
            client_id INTEGER,
            category TEXT NOT NULL,
            subject TEXT NOT NULL,
            message TEXT NOT NULL,
            admin_reply TEXT,
            status TEXT DEFAULT 'open',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            actor_email TEXT,
            action TEXT NOT NULL,
            resource_type TEXT NOT NULL,
            resource_id TEXT,
            details TEXT,
            status TEXT DEFAULT 'success',
            created_at TEXT NOT NULL
        );
        """
    )

    if cur.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        cur.execute("INSERT INTO users (email, full_name, phone, password_hash, role) VALUES (?, ?, ?, ?, ?)", ("admin@sabahdigitalforce.my", "SDF Super Admin", "+60100000000", hash_password("ChangeMe@SDF2026!"), "super_admin"))
        cur.execute("INSERT INTO users (email, full_name, phone, password_hash, role) VALUES (?, ?, ?, ?, ?)", ("demo.client@sabahdigitalforce.my", "Aiman Hakim (Demo Client)", "+60138880001", hash_password("ClientDemo@2026!"), "client"))
        demo_uid = cur.lastrowid
        cur.execute("INSERT INTO clients (user_id, company_name, ssm_number, industry, district, whatsapp_number) VALUES (?, ?, ?, ?, ?, ?)", (demo_uid, "Sabah Digital Force (SDF)", "202403001234", "Food & Agro", "Kota Kinabalu", "60138880001"))
        demo_cid = cur.lastrowid
        cur.executemany(
            "INSERT INTO website_templates (slug, name, category, description, preview_image_url) VALUES (?, ?, ?, ?, ?)",
            [
                ("kinabalu-corporate-pro", "Kinabalu Corporate Pro", "Corporate", "Executive layout for Sabah SMEs.", "/assets/images/template-corporate.svg"),
                ("borneo-umkm-showcase", "Borneo UMKM Showcase", "UMKM Showcase", "Product-forward storefront for Sabah producers.", "/assets/images/template-umkm.svg"),
                ("tanjung-commerce-store", "Tanjung Commerce Store", "E-Commerce", "Modern retail catalog layout.", "/assets/images/template-ecommerce.svg"),
                ("sabah-campaign-landing", "Sabah Campaign Landing", "Landing Page", "Conversion landing page for TikTok campaigns.", "/assets/images/template-landing.svg"),
            ],
        )
        cur.execute(
            "INSERT INTO client_websites (client_id, template_id, site_name, subdomain_slug, publication_status, tagline, contact_email, whatsapp_number, hero_heading, hero_subheading, hero_body, domain_name) VALUES (?, 2, 'Borneo Spice & Agro Official Site', 'borneo-spice-agro', 'published', 'Authentic Sabah Pepper & Coffee', 'sales@borneospice-demo.my', '60138880001', 'From Sabah Farms to Your Table', 'Pure Tenom coffee and Tambunan ginger.', 'Smallholder Sabah agro products.', 'borneospice-demo.sabahdigitalforce.my')",
            (demo_cid,),
        )
        cur.executemany(
            "INSERT INTO service_packages (package_code, name, package_type, billing_period, price_myr, is_price_configured, price_label, features_json, is_featured) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                ("PKG-WEB-STARTER", "UMKM Starter Website Package", "website_package", "one_time", None, 0, "Configurable Rate — Set by Admin / Request Quote", json.dumps(["Responsive Company Profile", "SDF Template Gallery", "Client Content Editor"]), 0),
                ("PKG-WEB-BUSINESS", "SME Growth Website Package", "website_package", "one_time", None, 0, "Configurable Rate — Set by Admin / Request Quote", json.dumps(["Multi-Page Corporate Site", "Product Catalog", "Client Website Engine"]), 1),
                ("PKG-WEB-ECOMMERCE", "Full E-Commerce & Marketplace Package", "website_package", "one_time", None, 0, "Configurable Rate — Set by Admin / Request Quote", json.dumps(["Online Storefront", "Cart & Checkout", "Billplz Payment Ready"]), 0),
                ("PKG-DOMAIN-REG", "Domain Registration (.com / .my / .com.my)", "domain", "annual", None, 0, "Configurable Rate — Set by Admin / Request Quote", json.dumps(["Domain Verification", "DNS & SSL Setup"]), 0),
                ("PKG-HOSTING-ANNUAL", "Managed Annual Web Hosting", "hosting", "annual", None, 0, "Configurable Rate — Set by Admin / Request Quote", json.dumps(["Managed Cloud Hosting", "SSL & Backups"]), 0),
            ],
        )
        cur.executemany(
            "INSERT INTO products (client_id, business_name, district, category_slug, category_name, slug, name, short_description, description, price_myr, stock_qty, image_url, approval_status, is_featured) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                (demo_cid, "Sabah Digital Force (SDF)", "Kota Kinabalu", "sabah-food-beverage", "Add-On Sistem & Website", "tenom-heritage-roast-coffee-250g", "Add-On: Website Jualan Sendiri", "Domain rasmi perniagaan, katalog servis/produk, troli checkout & bayaran online Billplz.", "Slow-roasted small batch Sabah coffee.", 270.00, 120, "/assets/images/product-coffee.svg", "approved", 1),
                (demo_cid, "Sabah Digital Force (SDF)", "Kota Kinabalu", "sabah-food-beverage", "Add-On Sistem & Website", "tambunan-pure-ginger-powder-150g", "Add-On: Sistem Booking AI (30 Hari)", "Pengurusan slot tempahan, kalendar automatik, reminder jadual & follow-up pelanggan (RM1/sehari).", "Hygienically processed Tambunan ginger powder.", 30.00, 85, "/assets/images/product-ginger.svg", "approved", 1),
                (demo_cid, "Sabah Digital Force (SDF)", "Kota Kinabalu", "handicrafts-lifestyle", "Teras Utama • Wajib Dahulu", "rungus-inspired-woven-tote", "Pakej Konten Viral Usahawan (Teras Utama)", "20 Video promosi tarik pelanggan, 20 Poster jualan pantas & 20 Ayat jualan untuk FB, Threads, WhatsApp, IG & TikTok.", "Crafted by Sabah community artisans.", 500.00, 30, "/assets/images/product-craft.svg", "approved", 1),
            ],
        )
    conn.commit()
    conn.close()


class SDFRequestHandler(http.server.BaseHTTPRequestHandler):
    db_path = str(ROOT_DIR / "sdf_local.db")

    def log_message(self, format, *args):
        pass

    def _send_json(self, status_code: int, data):
        body = json.dumps(data, default=str).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "SAMEORIGIN")
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def _get_auth_user(self, conn):
        auth = self.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            return None
        payload = decode_token(auth[7:].strip())
        if not payload:
            return None
        return conn.execute("SELECT * FROM users WHERE id = ?", (int(payload["sub"]),)).fetchone()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/api/health":
            return self._send_json(200, {"status": "ok", "mode": "standalone_local"})

        if path.startswith("/api/v1/"):
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            try:
                if path == "/api/v1/auth/me":
                    u = self._get_auth_user(conn)
                    if not u:
                        return self._send_json(401, {"detail": "Authentication required."})
                    c = conn.execute("SELECT id FROM clients WHERE user_id = ?", (u["id"],)).fetchone()
                    return self._send_json(200, {"id": u["id"], "email": u["email"], "full_name": u["full_name"], "role": u["role"], "client_id": c["id"] if c else None})

                if path == "/api/v1/public/packages":
                    rows = conn.execute("SELECT * FROM service_packages ORDER BY id ASC").fetchall()
                    return self._send_json(200, [
                        {
                            "id": r["id"], "package_code": r["package_code"], "name": r["name"], "package_type": r["package_type"],
                            "billing_period": r["billing_period"], "price_myr": r["price_myr"], "is_price_configured": bool(r["is_price_configured"]),
                            "price_label": f"RM {r['price_myr']:,.2f}" if (r["is_price_configured"] and r["price_myr"] is not None) else r["price_label"],
                            "features": json.loads(r["features_json"] or "[]"), "is_featured": bool(r["is_featured"]),
                        }
                        for r in rows
                    ])

                if path == "/api/v1/public/templates":
                    return self._send_json(200, [dict(r) for r in conn.execute("SELECT * FROM website_templates ORDER BY id ASC").fetchall()])

                if path == "/api/v1/public/products":
                    rows = conn.execute("SELECT * FROM products WHERE approval_status = 'approved'").fetchall()
                    return self._send_json(200, {
                        "categories": [{"slug": "sabah-food-beverage", "name": "Add-On Sistem & Website"}, {"slug": "handicrafts-lifestyle", "name": "Teras Utama • Wajib Dahulu"}],
                        "products": [
                            {
                                "id": r["id"], "slug": r["slug"], "name": r["name"], "short_description": r["short_description"],
                                "description": r["description"], "price_myr": r["price_myr"], "stock_qty": r["stock_qty"],
                                "image_url": r["image_url"], "is_featured": bool(r["is_featured"]),
                                "category": {"slug": r["category_slug"], "name": r["category_name"]},
                                "business": {"business_name": r["business_name"], "district": r["district"], "is_verified": True},
                            }
                            for r in rows
                        ],
                    })

                if path == "/api/v1/client/overview":
                    u = self._get_auth_user(conn)
                    if not u or u["role"] not in ("client", "admin", "super_admin"):
                        return self._send_json(403, {"detail": "Client access required."})
                    c = conn.execute("SELECT * FROM clients WHERE user_id = ?", (u["id"],)).fetchone()
                    if not c:
                        return self._send_json(404, {"detail": "Client profile not found."})
                    sites = conn.execute("SELECT * FROM client_websites WHERE client_id = ?", (c["id"],)).fetchall()
                    prods = conn.execute("SELECT * FROM products WHERE client_id = ?", (c["id"],)).fetchall()
                    return self._send_json(200, {
                        "client": dict(c),
                        "metrics": {"websites_count": len(sites), "published_websites": sum(1 for s in sites if s["publication_status"] == "published"), "products_count": len(prods), "approved_products": sum(1 for p in prods if p["approval_status"] == "approved"), "open_tickets": 0, "unpaid_invoices": 0},
                        "websites": [
                            {
                                "id": s["id"], "site_name": s["site_name"], "subdomain_slug": s["subdomain_slug"], "publication_status": s["publication_status"],
                                "configuration": {"primary_color": s["primary_color"], "secondary_color": s["secondary_color"], "logo_url": s["logo_url"], "tagline": s["tagline"], "contact_email": s["contact_email"], "whatsapp_number": s["whatsapp_number"]},
                                "domain": {"domain_name": s["domain_name"], "dns_status": "verified", "status": "active"},
                                "hosting": {"plan_name": s["hosting_plan"], "billing_cycle": "annual", "renewal_status": "active"},
                                "pages": [{"id": 1, "slug": "home", "title": "Home", "sections": [{"id": s["id"], "section_key": "hero", "heading": s["hero_heading"], "subheading": s["hero_subheading"], "body_text": s["hero_body"]}]}],
                            }
                            for s in sites
                        ],
                        "products": [dict(p) for p in prods], "invoices": [], "tickets": [],
                    })

                m_site = re.match(r"^/api/v1/client/websites/(\d+)$", path)
                if m_site:
                    u = self._get_auth_user(conn)
                    if not u:
                        return self._send_json(401, {"detail": "Authentication required."})
                    site_id = int(m_site.group(1))
                    site = conn.execute("SELECT * FROM client_websites WHERE id = ?", (site_id,)).fetchone()
                    if not site:
                        return self._send_json(404, {"detail": "Website not found."})
                    c = conn.execute("SELECT * FROM clients WHERE user_id = ?", (u["id"],)).fetchone()
                    if u["role"] not in ("admin", "super_admin") and (not c or site["client_id"] != c["id"]):
                        conn.execute("INSERT INTO audit_logs (actor_email, action, resource_type, resource_id, details, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)", (u["email"], "unauthorized_website_access_attempt", "client_website", str(site_id), "Blocked cross-client access", "denied", datetime.now(timezone.utc).isoformat()))
                        conn.commit()
                        return self._send_json(403, {"detail": "Access denied. Client isolation enforced."})
                    return self._send_json(200, dict(site))

                if path == "/api/v1/admin/overview":
                    u = self._get_auth_user(conn)
                    if not u or u["role"] not in ("admin", "super_admin"):
                        return self._send_json(403, {"detail": "Admin role required."})
                    return self._send_json(200, {"metrics": {"total_users": conn.execute("SELECT COUNT(*) FROM users").fetchone()[0], "total_clients": conn.execute("SELECT COUNT(*) FROM clients").fetchone()[0], "total_websites": conn.execute("SELECT COUNT(*) FROM client_websites").fetchone()[0], "total_products": conn.execute("SELECT COUNT(*) FROM products").fetchone()[0], "marketplace_orders": conn.execute("SELECT COUNT(*) FROM marketplace_orders").fetchone()[0], "total_payments": conn.execute("SELECT COUNT(*) FROM payments").fetchone()[0]}})

                if path == "/api/v1/admin/audit-logs":
                    u = self._get_auth_user(conn)
                    if not u or u["role"] not in ("admin", "super_admin"):
                        return self._send_json(403, {"detail": "Admin role required."})
                    return self._send_json(200, [dict(l) for l in conn.execute("SELECT * FROM audit_logs ORDER BY id DESC LIMIT 50").fetchall()])

                return self._send_json(404, {"detail": f"Endpoint {path} not found"})
            finally:
                conn.close()

        rel_path = "index.html" if path == "/" else path.lstrip("/")
        target = (FRONTEND_DIR / rel_path).resolve()
        if str(target).startswith(str(FRONTEND_DIR.resolve())) and target.is_file():
            ctype, _ = mimetypes.guess_type(str(target))
            data = target.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", ctype or "application/octet-stream")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return

        self.send_response(404)
        self.end_headers()
        self.wfile.write(b"404 Not Found")

    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        body = self._read_json()
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            if path == "/api/v1/auth/register":
                email = body.get("email", "").strip().lower()
                if conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone():
                    return self._send_json(409, {"detail": "Email already registered."})
                role = "client" if body.get("account_type") == "client" else "customer"
                cur = conn.execute("INSERT INTO users (email, full_name, phone, password_hash, role) VALUES (?, ?, ?, ?, ?)", (email, body.get("full_name", "User"), body.get("phone"), hash_password(body.get("password", "")), role))
                uid = cur.lastrowid
                cid = None
                if role == "client":
                    c_cur = conn.execute("INSERT INTO clients (user_id, company_name, district, whatsapp_number) VALUES (?, ?, ?, ?)", (uid, body.get("company_name") or "New Sabah Enterprise", body.get("district") or "Sabah", body.get("phone")))
                    cid = c_cur.lastrowid
                conn.commit()
                return self._send_json(201, {"access_token": create_token(uid, role), "token_type": "bearer", "user": {"id": uid, "email": email, "full_name": body.get("full_name"), "role": role, "client_id": cid}})

            if path == "/api/v1/auth/login":
                email = body.get("email", "").strip().lower()
                u = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
                if not u or not verify_password(body.get("password", ""), u["password_hash"]):
                    return self._send_json(401, {"detail": "Invalid email or password."})
                c = conn.execute("SELECT id FROM clients WHERE user_id = ?", (u["id"],)).fetchone()
                return self._send_json(200, {"access_token": create_token(u["id"], u["role"]), "token_type": "bearer", "user": {"id": u["id"], "email": u["email"], "full_name": u["full_name"], "role": u["role"], "client_id": c["id"] if c else None}})

            if path == "/api/v1/marketplace/orders":
                items = body.get("items", [])
                if not items:
                    return self._send_json(400, {"detail": "Cart items required."})
                total = 0.0
                for it in items:
                    p = conn.execute("SELECT * FROM products WHERE id = ? AND approval_status = 'approved'", (it["product_id"],)).fetchone()
                    if not p:
                        return self._send_json(400, {"detail": "Product unavailable."})
                    total += float(p["price_myr"]) * int(it["quantity"])
                order_num = f"MKT-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{secrets.token_hex(3).upper()}"
                conn.execute("INSERT INTO marketplace_orders (order_number, customer_name, customer_email, customer_phone, shipping_address, total_myr, items_json, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (order_num, body["customer_name"], body["customer_email"], body["customer_phone"], body["shipping_address"], total, json.dumps(items), datetime.now(timezone.utc).isoformat()))
                conn.commit()
                return self._send_json(201, {"order_number": order_num, "total_myr": total, "order_status": "pending_payment", "payment_status": "unpaid"})

            if path == "/api/v1/payments/billplz/initiate":
                order_num = body.get("order_number", "").strip().upper()
                order = conn.execute("SELECT * FROM marketplace_orders WHERE order_number = ?", (order_num,)).fetchone()
                if not order:
                    return self._send_json(400, {"detail": "Order not found."})
                pay_ref = f"PAY-{secrets.token_hex(4).upper()}"
                idem = body.get("idempotency_key") or f"idem-{order_num}"
                existing = conn.execute("SELECT * FROM payments WHERE idempotency_key = ?", (idem,)).fetchone()
                if existing:
                    return self._send_json(200, {"payment_reference": existing["payment_reference"], "status": existing["status"], "amount_myr": existing["amount_myr"]})
                conn.execute("INSERT INTO payments (payment_reference, idempotency_key, order_type, order_number, amount_myr, status) VALUES (?, ?, ?, ?, ?, ?)", (pay_ref, idem, "marketplace_order", order_num, order["total_myr"], "sandbox_unconfigured"))
                conn.commit()
                return self._send_json(200, {"payment_reference": pay_ref, "status": "sandbox_unconfigured", "amount_myr": order["total_myr"]})

            if path == "/api/v1/payments/billplz/callback":
                if not verify_billplz_sig(body, BILLPLZ_X_SIGNATURE_KEY):
                    return self._send_json(401, {"detail": "Invalid Billplz X-Signature."})
                ref2 = body.get("reference_2", "")
                pay = conn.execute("SELECT * FROM payments WHERE payment_reference = ?", (ref2,)).fetchone()
                if not pay:
                    return self._send_json(400, {"detail": "Payment not found."})
                if str(body.get("paid", "")).lower() == "true":
                    conn.execute("UPDATE payments SET status = 'paid', signature_verified = 1, webhook_payload = ? WHERE id = ?", (json.dumps(body), pay["id"]))
                    conn.execute("UPDATE marketplace_orders SET payment_status = 'paid', order_status = 'confirmed' WHERE order_number = ?", (pay["order_number"],))
                    conn.commit()
                return self._send_json(200, {"status": "paid", "payment_reference": ref2})

            return self._send_json(404, {"detail": f"POST {path} not found"})
        finally:
            conn.close()

    def do_PUT(self):
        path = urllib.parse.urlparse(self.path).path
        body = self._read_json()
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            m_pkg = re.match(r"^/api/v1/admin/packages/(\d+)$", path)
            if m_pkg:
                u = self._get_auth_user(conn)
                if not u or u["role"] not in ("admin", "super_admin"):
                    return self._send_json(403, {"detail": "Admin role required."})
                pkg_id = int(m_pkg.group(1))
                price = body.get("price_myr")
                if price is not None:
                    conn.execute("UPDATE service_packages SET price_myr = ?, is_price_configured = 1, price_label = ? WHERE id = ?", (float(price), f"RM {float(price):,.2f}", pkg_id))
                    conn.commit()
                return self._send_json(200, {"id": pkg_id, "message": "Package updated."})
            return self._send_json(404, {"detail": f"PUT {path} not found"})
        finally:
            conn.close()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    db_file = str(ROOT_DIR / "sdf_local.db")
    init_sqlite_db(db_file)
    SDFRequestHandler.db_path = db_file
    with socketserver.ThreadingTCPServer(("127.0.0.1", port), SDFRequestHandler) as httpd:
        print(f"SDF Local Dev Server running at http://127.0.0.1:{port}")
        httpd.serve_forever()
