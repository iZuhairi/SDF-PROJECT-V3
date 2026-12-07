from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from app.core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class Role(Base):
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, nullable=False, index=True)
    description = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    users = relationship("User", back_populates="role")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    full_name = Column(String(160), nullable=False)
    phone = Column(String(40), nullable=True)
    password_hash = Column(String(255), nullable=False)
    role_id = Column(Integer, ForeignKey("roles.id", ondelete="RESTRICT"), nullable=False, index=True)
    is_active = Column(Boolean, default=True, nullable=False)
    status = Column(String(40), default="active", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    role = relationship("Role", back_populates="users")
    client_profile = relationship("Client", back_populates="user", uselist=False)
    audit_logs = relationship("AuditLog", back_populates="user")


class Client(Base):
    __tablename__ = "clients"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    company_name = Column(String(200), nullable=False)
    ssm_number = Column(String(80), nullable=True)
    industry = Column(String(120), nullable=True)
    district = Column(String(120), nullable=True)
    address = Column(Text, nullable=True)
    whatsapp_number = Column(String(40), nullable=True)
    account_status = Column(String(40), default="active", nullable=False, index=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="client_profile")
    websites = relationship("ClientWebsite", back_populates="client", cascade="all, delete-orphan")
    business_profiles = relationship("BusinessProfile", back_populates="client", cascade="all, delete-orphan")
    service_orders = relationship("ServiceOrder", back_populates="client")
    support_tickets = relationship("SupportTicket", back_populates="client")


class WebsiteTemplate(Base):
    __tablename__ = "website_templates"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String(120), unique=True, nullable=False, index=True)
    name = Column(String(160), nullable=False)
    category = Column(String(80), nullable=False, index=True)
    description = Column(Text, nullable=False)
    preview_image_url = Column(String(500), nullable=True)
    layout_schema_json = Column(Text, nullable=False, default="{}")
    is_active = Column(Boolean, default=True, nullable=False)
    status = Column(String(40), default="published", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    websites = relationship("ClientWebsite", back_populates="template")


class ClientWebsite(Base):
    __tablename__ = "client_websites"

    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False, index=True)
    template_id = Column(Integer, ForeignKey("website_templates.id", ondelete="SET NULL"), nullable=True, index=True)
    site_name = Column(String(200), nullable=False)
    subdomain_slug = Column(String(120), unique=True, nullable=False, index=True)
    publication_status = Column(String(40), default="draft", nullable=False, index=True)
    provisioning_note = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    client = relationship("Client", back_populates="websites")
    template = relationship("WebsiteTemplate", back_populates="websites")
    configuration = relationship("WebsiteConfiguration", back_populates="website", uselist=False, cascade="all, delete-orphan")
    pages = relationship("WebsitePage", back_populates="website", cascade="all, delete-orphan")
    domain = relationship("Domain", back_populates="website", uselist=False, cascade="all, delete-orphan")
    hosting = relationship("HostingSubscription", back_populates="website", uselist=False, cascade="all, delete-orphan")


class WebsiteConfiguration(Base):
    __tablename__ = "website_configurations"

    id = Column(Integer, primary_key=True, index=True)
    website_id = Column(Integer, ForeignKey("client_websites.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    primary_color = Column(String(20), default="#FFA700", nullable=False)
    secondary_color = Column(String(20), default="#051329", nullable=False)
    logo_url = Column(String(500), nullable=True)
    tagline = Column(String(255), nullable=True)
    contact_email = Column(String(255), nullable=True)
    whatsapp_number = Column(String(40), nullable=True)
    social_links_json = Column(Text, default="{}", nullable=False)
    seo_title = Column(String(255), nullable=True)
    seo_description = Column(Text, nullable=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    website = relationship("ClientWebsite", back_populates="configuration")


class WebsitePage(Base):
    __tablename__ = "website_pages"
    __table_args__ = (UniqueConstraint("website_id", "slug", name="uq_website_page_slug"),)

    id = Column(Integer, primary_key=True, index=True)
    website_id = Column(Integer, ForeignKey("client_websites.id", ondelete="CASCADE"), nullable=False, index=True)
    slug = Column(String(80), nullable=False)
    title = Column(String(160), nullable=False)
    sort_order = Column(Integer, default=0, nullable=False)
    is_visible = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    website = relationship("ClientWebsite", back_populates="pages")
    contents = relationship("WebsiteContent", back_populates="page", cascade="all, delete-orphan")


class WebsiteContent(Base):
    __tablename__ = "website_contents"
    __table_args__ = (UniqueConstraint("page_id", "section_key", name="uq_page_section_key"),)

    id = Column(Integer, primary_key=True, index=True)
    page_id = Column(Integer, ForeignKey("website_pages.id", ondelete="CASCADE"), nullable=False, index=True)
    section_key = Column(String(80), nullable=False)
    heading = Column(String(255), nullable=True)
    subheading = Column(Text, nullable=True)
    body_text = Column(Text, nullable=True)
    cta_label = Column(String(80), nullable=True)
    cta_url = Column(String(255), nullable=True)
    image_url = Column(String(500), nullable=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    page = relationship("WebsitePage", back_populates="contents")


class Domain(Base):
    __tablename__ = "domains"

    id = Column(Integer, primary_key=True, index=True)
    website_id = Column(Integer, ForeignKey("client_websites.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    domain_name = Column(String(255), unique=True, nullable=False, index=True)
    registrar = Column(String(120), default="Manual / Admin Managed", nullable=False)
    dns_status = Column(String(40), default="pending_verification", nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    auto_renew_requested = Column(Boolean, default=False, nullable=False)
    status = Column(String(40), default="pending", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    website = relationship("ClientWebsite", back_populates="domain")


class HostingSubscription(Base):
    __tablename__ = "hosting_subscriptions"

    id = Column(Integer, primary_key=True, index=True)
    website_id = Column(Integer, ForeignKey("client_websites.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    plan_name = Column(String(120), nullable=False)
    billing_cycle = Column(String(40), default="annual", nullable=False)
    price_myr = Column(Numeric(10, 2), nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    renewal_status = Column(String(40), default="active", nullable=False)
    status = Column(String(40), default="active", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    website = relationship("ClientWebsite", back_populates="hosting")


class ServiceCategory(Base):
    __tablename__ = "service_categories"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String(100), unique=True, nullable=False, index=True)
    name = Column(String(160), nullable=False)
    description = Column(Text, nullable=True)
    sort_order = Column(Integer, default=0, nullable=False)
    status = Column(String(40), default="active", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    services = relationship("Service", back_populates="category", cascade="all, delete-orphan")


class Service(Base):
    __tablename__ = "services"

    id = Column(Integer, primary_key=True, index=True)
    category_id = Column(Integer, ForeignKey("service_categories.id", ondelete="CASCADE"), nullable=False, index=True)
    slug = Column(String(120), unique=True, nullable=False, index=True)
    name = Column(String(180), nullable=False)
    short_description = Column(String(320), nullable=False)
    full_description = Column(Text, nullable=False)
    delivery_mode = Column(String(80), default="managed_service", nullable=False)
    is_configurable = Column(Boolean, default=True, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    status = Column(String(40), default="active", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    category = relationship("ServiceCategory", back_populates="services")
    packages = relationship("ServicePackage", back_populates="service", cascade="all, delete-orphan")


class ServicePackage(Base):
    __tablename__ = "service_packages"

    id = Column(Integer, primary_key=True, index=True)
    service_id = Column(Integer, ForeignKey("services.id", ondelete="CASCADE"), nullable=True, index=True)
    package_code = Column(String(80), unique=True, nullable=False, index=True)
    name = Column(String(180), nullable=False)
    package_type = Column(String(80), nullable=False, index=True)
    billing_period = Column(String(40), default="one_time", nullable=False)
    price_myr = Column(Numeric(10, 2), nullable=True)
    is_price_configured = Column(Boolean, default=False, nullable=False)
    price_label = Column(String(120), default="Configurable — Request Official Quote", nullable=False)
    features_json = Column(Text, default="[]", nullable=False)
    is_featured = Column(Boolean, default=False, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    status = Column(String(40), default="active", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    service = relationship("Service", back_populates="packages")


class ServiceOrder(Base):
    __tablename__ = "service_orders"

    id = Column(Integer, primary_key=True, index=True)
    order_number = Column(String(60), unique=True, nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id", ondelete="SET NULL"), nullable=True, index=True)
    package_id = Column(Integer, ForeignKey("service_packages.id", ondelete="SET NULL"), nullable=True, index=True)
    template_id = Column(Integer, ForeignKey("website_templates.id", ondelete="SET NULL"), nullable=True)
    customer_name = Column(String(160), nullable=False)
    customer_email = Column(String(255), nullable=False)
    customer_phone = Column(String(40), nullable=False)
    business_name = Column(String(200), nullable=True)
    requested_domain = Column(String(255), nullable=True)
    requirements_notes = Column(Text, nullable=True)
    quoted_amount_myr = Column(Numeric(10, 2), nullable=True)
    order_status = Column(String(40), default="inquiry_received", nullable=False, index=True)
    payment_status = Column(String(40), default="unpaid", nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    client = relationship("Client", back_populates="service_orders")


class BusinessProfile(Base):
    __tablename__ = "business_profiles"

    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False, index=True)
    slug = Column(String(140), unique=True, nullable=False, index=True)
    business_name = Column(String(200), nullable=False)
    tagline = Column(String(255), nullable=True)
    description = Column(Text, nullable=True)
    district = Column(String(120), nullable=True)
    logo_url = Column(String(500), nullable=True)
    whatsapp_number = Column(String(40), nullable=True)
    email = Column(String(255), nullable=True)
    is_verified = Column(Boolean, default=False, nullable=False)
    status = Column(String(40), default="active", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    client = relationship("Client", back_populates="business_profiles")
    products = relationship("Product", back_populates="business_profile", cascade="all, delete-orphan")


class ProductCategory(Base):
    __tablename__ = "product_categories"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String(100), unique=True, nullable=False, index=True)
    name = Column(String(140), nullable=False)
    description = Column(Text, nullable=True)
    status = Column(String(40), default="active", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    products = relationship("Product", back_populates="category")


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    business_profile_id = Column(Integer, ForeignKey("business_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    category_id = Column(Integer, ForeignKey("product_categories.id", ondelete="SET NULL"), nullable=True, index=True)
    slug = Column(String(160), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=False)
    short_description = Column(String(320), nullable=False)
    description = Column(Text, nullable=False)
    price_myr = Column(Numeric(10, 2), nullable=False)
    stock_qty = Column(Integer, default=100, nullable=False)
    image_url = Column(String(500), nullable=True)
    approval_status = Column(String(40), default="pending_approval", nullable=False, index=True)
    is_featured = Column(Boolean, default=False, nullable=False, index=True)
    is_promoted = Column(Boolean, default=False, nullable=False)
    status = Column(String(40), default="active", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    business_profile = relationship("BusinessProfile", back_populates="products")
    category = relationship("ProductCategory", back_populates="products")


class MarketplaceOrder(Base):
    __tablename__ = "marketplace_orders"

    id = Column(Integer, primary_key=True, index=True)
    order_number = Column(String(60), unique=True, nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    customer_name = Column(String(160), nullable=False)
    customer_email = Column(String(255), nullable=False)
    customer_phone = Column(String(40), nullable=False)
    shipping_address = Column(Text, nullable=False)
    notes = Column(Text, nullable=True)
    subtotal_myr = Column(Numeric(10, 2), nullable=False)
    total_myr = Column(Numeric(10, 2), nullable=False)
    order_status = Column(String(40), default="pending_payment", nullable=False, index=True)
    payment_status = Column(String(40), default="unpaid", nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("marketplace_orders.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="SET NULL"), nullable=True, index=True)
    product_name_snapshot = Column(String(200), nullable=False)
    unit_price_myr = Column(Numeric(10, 2), nullable=False)
    quantity = Column(Integer, nullable=False)
    line_total_myr = Column(Numeric(10, 2), nullable=False)

    order = relationship("MarketplaceOrder", back_populates="items")


class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(Integer, primary_key=True, index=True)
    invoice_number = Column(String(60), unique=True, nullable=False, index=True)
    order_type = Column(String(40), nullable=False)
    reference_order_number = Column(String(60), nullable=False, index=True)
    customer_name = Column(String(160), nullable=False)
    customer_email = Column(String(255), nullable=False)
    amount_myr = Column(Numeric(10, 2), nullable=False)
    status = Column(String(40), default="unpaid", nullable=False, index=True)
    issued_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    paid_at = Column(DateTime(timezone=True), nullable=True)


class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)
    payment_reference = Column(String(80), unique=True, nullable=False, index=True)
    idempotency_key = Column(String(120), unique=True, nullable=False, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id", ondelete="SET NULL"), nullable=True, index=True)
    gateway = Column(String(40), default="billplz", nullable=False)
    billplz_bill_id = Column(String(120), unique=True, nullable=True, index=True)
    billplz_collection_id = Column(String(120), nullable=True)
    billplz_url = Column(String(500), nullable=True)
    amount_myr = Column(Numeric(10, 2), nullable=False)
    status = Column(String(40), default="initiated", nullable=False, index=True)
    signature_verified = Column(Boolean, default=False, nullable=False)
    webhook_payload = Column(Text, nullable=True)
    reconciled = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class MarketingCampaign(Base):
    __tablename__ = "marketing_campaigns"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    channel = Column(String(80), nullable=False)
    summary = Column(Text, nullable=False)
    target_audience = Column(String(200), nullable=True)
    status = Column(String(40), default="active", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class SupportTicket(Base):
    __tablename__ = "support_tickets"

    id = Column(Integer, primary_key=True, index=True)
    ticket_number = Column(String(60), unique=True, nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id", ondelete="SET NULL"), nullable=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    category = Column(String(80), nullable=False)
    subject = Column(String(220), nullable=False)
    message = Column(Text, nullable=False)
    admin_reply = Column(Text, nullable=True)
    priority = Column(String(30), default="normal", nullable=False)
    status = Column(String(40), default="open", nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    client = relationship("Client", back_populates="support_tickets")


class Testimonial(Base):
    __tablename__ = "testimonials"

    id = Column(Integer, primary_key=True, index=True)
    author_name = Column(String(140), nullable=False)
    business_role = Column(String(160), nullable=False)
    quote = Column(Text, nullable=False)
    is_sample_placeholder = Column(Boolean, default=True, nullable=False)
    is_published = Column(Boolean, default=True, nullable=False)
    status = Column(String(40), default="published", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class PortfolioProject(Base):
    __tablename__ = "portfolio_projects"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String(140), unique=True, nullable=False, index=True)
    title = Column(String(200), nullable=False)
    category = Column(String(80), nullable=False, index=True)
    client_sector = Column(String(140), nullable=False)
    summary = Column(Text, nullable=False)
    deliverables_json = Column(Text, default="[]", nullable=False)
    preview_image_url = Column(String(500), nullable=True)
    is_showcase_concept = Column(Boolean, default=True, nullable=False)
    is_published = Column(Boolean, default=True, nullable=False)
    status = Column(String(40), default="published", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    actor_email = Column(String(255), nullable=True)
    action = Column(String(120), nullable=False, index=True)
    resource_type = Column(String(80), nullable=False)
    resource_id = Column(String(80), nullable=True)
    ip_address = Column(String(64), nullable=True)
    details = Column(Text, nullable=True)
    status = Column(String(40), default="success", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    user = relationship("User", back_populates="audit_logs")
