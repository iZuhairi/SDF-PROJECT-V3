from decimal import Decimal
from typing import List, Optional
from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=160)
    phone: Optional[str] = Field(default=None, max_length=40)
    password: str = Field(..., min_length=8, max_length=128)
    account_type: str = Field(default="customer", pattern="^(customer|client)$")
    company_name: Optional[str] = Field(default=None, max_length=200)
    district: Optional[str] = Field(default=None, max_length=120)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    phone: Optional[str] = None
    role: str
    is_active: bool
    client_id: Optional[int] = None


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class ServiceOrderCreate(BaseModel):
    package_id: Optional[int] = None
    template_id: Optional[int] = None
    customer_name: str = Field(..., min_length=2, max_length=160)
    customer_email: EmailStr
    customer_phone: str = Field(..., min_length=6, max_length=40)
    business_name: Optional[str] = Field(default=None, max_length=200)
    requested_domain: Optional[str] = Field(default=None, max_length=255)
    requirements_notes: Optional[str] = Field(default=None, max_length=3000)


class InquiryCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=160)
    email: EmailStr
    phone: str = Field(..., min_length=6, max_length=40)
    service_interest: str = Field(..., min_length=2, max_length=160)
    business_name: Optional[str] = Field(default=None, max_length=200)
    message: str = Field(..., min_length=5, max_length=3000)


class CartItemIn(BaseModel):
    product_id: int
    quantity: int = Field(..., ge=1, le=500)


class MarketplaceOrderCreate(BaseModel):
    customer_name: str = Field(..., min_length=2, max_length=160)
    customer_email: EmailStr
    customer_phone: str = Field(..., min_length=6, max_length=40)
    shipping_address: str = Field(..., min_length=5, max_length=1000)
    notes: Optional[str] = Field(default=None, max_length=1500)
    items: List[CartItemIn] = Field(..., min_length=1)


class BillplzInitiateRequest(BaseModel):
    order_type: str = Field(..., pattern="^(marketplace_order|service_order)$")
    order_number: str = Field(..., min_length=3, max_length=60)
    idempotency_key: Optional[str] = Field(default=None, max_length=120)


class WebsiteConfigUpdate(BaseModel):
    site_name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    template_id: Optional[int] = None
    primary_color: Optional[str] = Field(default=None, pattern="^#[0-9A-Fa-f]{6}$")
    secondary_color: Optional[str] = Field(default=None, pattern="^#[0-9A-Fa-f]{6}$")
    logo_url: Optional[str] = Field(default=None, max_length=500)
    tagline: Optional[str] = Field(default=None, max_length=255)
    contact_email: Optional[str] = Field(default=None, max_length=255)
    whatsapp_number: Optional[str] = Field(default=None, max_length=40)
    seo_title: Optional[str] = Field(default=None, max_length=255)
    seo_description: Optional[str] = Field(default=None, max_length=1000)
    publication_status: Optional[str] = Field(default=None, pattern="^(draft|in_review|published)$")


class WebsiteContentUpdate(BaseModel):
    heading: Optional[str] = Field(default=None, max_length=255)
    subheading: Optional[str] = Field(default=None, max_length=1000)
    body_text: Optional[str] = Field(default=None, max_length=5000)
    cta_label: Optional[str] = Field(default=None, max_length=80)
    cta_url: Optional[str] = Field(default=None, max_length=255)
    image_url: Optional[str] = Field(default=None, max_length=500)


class BusinessProfileUpdate(BaseModel):
    business_name: str = Field(..., min_length=2, max_length=200)
    tagline: Optional[str] = Field(default=None, max_length=255)
    description: Optional[str] = Field(default=None, max_length=3000)
    district: Optional[str] = Field(default=None, max_length=120)
    logo_url: Optional[str] = Field(default=None, max_length=500)
    whatsapp_number: Optional[str] = Field(default=None, max_length=40)
    email: Optional[str] = Field(default=None, max_length=255)


class ClientProductCreate(BaseModel):
    category_id: Optional[int] = None
    name: str = Field(..., min_length=2, max_length=200)
    short_description: str = Field(..., min_length=5, max_length=320)
    description: str = Field(..., min_length=5, max_length=4000)
    price_myr: Decimal = Field(..., gt=0, le=999999)
    stock_qty: int = Field(default=50, ge=0, le=100000)
    image_url: Optional[str] = Field(default=None, max_length=500)


class SupportTicketCreate(BaseModel):
    category: str = Field(..., min_length=2, max_length=80)
    subject: str = Field(..., min_length=3, max_length=220)
    message: str = Field(..., min_length=5, max_length=4000)
    priority: str = Field(default="normal", pattern="^(low|normal|high|urgent)$")


class AdminPackageUpdate(BaseModel):
    name: Optional[str] = Field(default=None, max_length=180)
    price_myr: Optional[Decimal] = Field(default=None, ge=0, le=999999)
    is_price_configured: Optional[bool] = None
    price_label: Optional[str] = Field(default=None, max_length=120)
    billing_period: Optional[str] = Field(default=None, max_length=40)
    is_featured: Optional[bool] = None
    is_active: Optional[bool] = None
    features: Optional[List[str]] = None


class AdminWebsiteCreate(BaseModel):
    client_id: int
    template_id: Optional[int] = None
    site_name: str = Field(..., min_length=2, max_length=200)
    subdomain_slug: str = Field(..., min_length=2, max_length=120, pattern="^[a-z0-9-]+$")
    domain_name: Optional[str] = Field(default=None, max_length=255)
    hosting_plan: str = Field(default="SDF Managed Standard Hosting", max_length=120)
    publication_status: str = Field(default="draft", pattern="^(draft|in_review|published|suspended)$")


class AdminProductReview(BaseModel):
    approval_status: str = Field(..., pattern="^(approved|rejected|pending_approval)$")
    is_featured: Optional[bool] = None
    is_promoted: Optional[bool] = None


class AdminTicketReply(BaseModel):
    admin_reply: str = Field(..., min_length=2, max_length=4000)
    status: str = Field(default="resolved", pattern="^(open|in_progress|resolved|closed)$")


class AdminOrderStatusUpdate(BaseModel):
    order_status: str = Field(..., min_length=2, max_length=40)
    payment_status: Optional[str] = Field(default=None, max_length=40)
    quoted_amount_myr: Optional[Decimal] = Field(default=None, ge=0, le=999999)
