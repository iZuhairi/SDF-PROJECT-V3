import json
import secrets
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload
from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import get_optional_user
from app.core.rate_limit import rate_limit
from app.models.platform import (
    BusinessProfile, ClientWebsite, PortfolioProject, Product, ProductCategory,
    ServiceCategory, ServiceOrder, ServicePackage, SupportTicket, Testimonial,
    User, WebsitePage, WebsiteTemplate,
)
from app.schemas.platform import InquiryCreate, ServiceOrderCreate

router = APIRouter(prefix="/public", tags=["Public Platform"])


@router.get("/site-config")
def get_public_site_config():
    settings = get_settings()
    return {
        "company_name": "Sabah Digital Force", "short_name": "SDF",
        "brand_colors": {"orange": "#FFA700", "navy": "#051329", "white": "#FFFFFF"},
        "logo_url": "/assets/branding/sdf-logo.svg", "whatsapp_number": settings.SDF_WHATSAPP_NUMBER,
        "contact_email": settings.SDF_CONTACT_EMAIL, "billplz_sandbox": settings.BILLPLZ_SANDBOX,
        "billplz_configured": settings.billplz_configured,
    }


@router.get("/services")
def list_services(db: Session = Depends(get_db)):
    categories = db.query(ServiceCategory).options(joinedload(ServiceCategory.services)).order_by(ServiceCategory.sort_order.asc()).all()
    return [
        {
            "id": cat.id, "slug": cat.slug, "name": cat.name, "description": cat.description,
            "services": [
                {"id": s.id, "slug": s.slug, "name": s.name, "short_description": s.short_description, "full_description": s.full_description, "delivery_mode": s.delivery_mode, "is_configurable": s.is_configurable}
                for s in cat.services if s.is_active
            ],
        }
        for cat in categories
    ]


@router.get("/packages")
def list_packages(package_type: Optional[str] = Query(default=None), db: Session = Depends(get_db)):
    query = db.query(ServicePackage).filter(ServicePackage.is_active.is_(True))
    if package_type:
        query = query.filter(ServicePackage.package_type == package_type)
    packages = query.order_by(ServicePackage.id.asc()).all()
    return [
        {
            "id": p.id, "package_code": p.package_code, "name": p.name, "package_type": p.package_type,
            "billing_period": p.billing_period, "price_myr": float(p.price_myr) if p.price_myr is not None else None,
            "is_price_configured": p.is_price_configured,
            "price_label": f"RM {float(p.price_myr):,.2f}" if (p.is_price_configured and p.price_myr is not None) else p.price_label,
            "features": json.loads(p.features_json or "[]"), "is_featured": p.is_featured,
        }
        for p in packages
    ]


@router.get("/templates")
def list_templates(category: Optional[str] = Query(default=None), db: Session = Depends(get_db)):
    query = db.query(WebsiteTemplate).filter(WebsiteTemplate.is_active.is_(True))
    if category and category.lower() != "all":
        query = query.filter(WebsiteTemplate.category == category)
    return [
        {"id": t.id, "slug": t.slug, "name": t.name, "category": t.category, "description": t.description, "preview_image_url": t.preview_image_url}
        for t in query.order_by(WebsiteTemplate.id.asc()).all()
    ]


@router.get("/products")
def list_public_products(category: Optional[str] = Query(default=None), search: Optional[str] = Query(default=None), featured_only: bool = Query(default=False), db: Session = Depends(get_db)):
    query = db.query(Product).options(joinedload(Product.business_profile), joinedload(Product.category)).filter(Product.approval_status == "approved", Product.status == "active")
    if featured_only:
        query = query.filter(Product.is_featured.is_(True))
    if category and category.lower() != "all":
        query = query.join(ProductCategory).filter(ProductCategory.slug == category)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(Product.name.ilike(term) | Product.short_description.ilike(term))
    products = query.order_by(Product.is_featured.desc(), Product.id.desc()).all()
    categories = db.query(ProductCategory).filter(ProductCategory.status == "active").all()
    return {
        "categories": [{"id": c.id, "slug": c.slug, "name": c.name} for c in categories],
        "products": [
            {
                "id": p.id, "slug": p.slug, "name": p.name, "short_description": p.short_description,
                "description": p.description, "price_myr": float(p.price_myr), "stock_qty": p.stock_qty,
                "image_url": p.image_url or "/assets/images/product-coffee.svg", "is_featured": p.is_featured,
                "category": {"slug": p.category.slug, "name": p.category.name} if p.category else None,
                "business": {"id": p.business_profile.id, "slug": p.business_profile.slug, "business_name": p.business_profile.business_name, "district": p.business_profile.district, "is_verified": p.business_profile.is_verified, "whatsapp_number": p.business_profile.whatsapp_number} if p.business_profile else None,
            }
            for p in products
        ],
    }


@router.get("/products/{slug}")
def get_product_detail(slug: str, db: Session = Depends(get_db)):
    p = db.query(Product).options(joinedload(Product.business_profile), joinedload(Product.category)).filter(Product.slug == slug, Product.approval_status == "approved").first()
    if not p:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    return {
        "id": p.id, "slug": p.slug, "name": p.name, "short_description": p.short_description,
        "description": p.description, "price_myr": float(p.price_myr), "stock_qty": p.stock_qty,
        "image_url": p.image_url or "/assets/images/product-coffee.svg",
        "category": {"slug": p.category.slug, "name": p.category.name} if p.category else None,
        "business": {"business_name": p.business_profile.business_name, "district": p.business_profile.district, "whatsapp_number": p.business_profile.whatsapp_number} if p.business_profile else None,
    }


@router.get("/portfolio")
def list_portfolio(db: Session = Depends(get_db)):
    return [
        {"id": i.id, "slug": i.slug, "title": i.title, "category": i.category, "client_sector": i.client_sector, "summary": i.summary, "deliverables": json.loads(i.deliverables_json or "[]"), "preview_image_url": i.preview_image_url}
        for i in db.query(PortfolioProject).filter(PortfolioProject.is_published.is_(True)).all()
    ]


@router.post("/inquiries", status_code=status.HTTP_201_CREATED, dependencies=[Depends(rate_limit(15, 60))])
def submit_inquiry(payload: InquiryCreate, current_user: Optional[User] = Depends(get_optional_user), db: Session = Depends(get_db)):
    ticket_num = f"INQ-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{secrets.token_hex(3).upper()}"
    db.add(SupportTicket(
        ticket_number=ticket_num,
        client_id=current_user.client_profile.id if (current_user and current_user.client_profile) else None,
        user_id=current_user.id if current_user else None,
        category="consultation" if "consult" in payload.service_interest.lower() else "general",
        subject=f"[{payload.service_interest}] {payload.business_name or payload.full_name}",
        message=f"Name: {payload.full_name}\nEmail: {payload.email}\nPhone: {payload.phone}\n\n{payload.message}",
        status="open",
    ))
    db.commit()
    return {"reference_number": ticket_num, "status": "received", "message": "Your inquiry has been logged."}


@router.post("/service-orders", status_code=status.HTTP_201_CREATED, dependencies=[Depends(rate_limit(15, 60))])
def create_service_order(payload: ServiceOrderCreate, current_user: Optional[User] = Depends(get_optional_user), db: Session = Depends(get_db)):
    pkg = None
    quoted_amount = None
    if payload.package_id:
        pkg = db.query(ServicePackage).filter(ServicePackage.id == payload.package_id).first()
        if not pkg:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Selected package not found.")
        if pkg.is_price_configured and pkg.price_myr is not None:
            quoted_amount = pkg.price_myr
    order_num = f"SRV-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{secrets.token_hex(3).upper()}"
    order = ServiceOrder(
        order_number=order_num, user_id=current_user.id if current_user else None,
        client_id=current_user.client_profile.id if (current_user and current_user.client_profile) else None,
        package_id=pkg.id if pkg else None, template_id=payload.template_id,
        customer_name=payload.customer_name.strip(), customer_email=payload.customer_email.strip().lower(),
        customer_phone=payload.customer_phone.strip(), business_name=payload.business_name,
        requested_domain=payload.requested_domain, requirements_notes=payload.requirements_notes,
        quoted_amount_myr=quoted_amount, order_status="pending_payment" if quoted_amount else "quote_requested",
    )
    db.add(order)
    db.commit()
    return {"order_number": order_num, "order_status": order.order_status, "message": "Service request submitted."}


@router.get("/websites/{website_id}/render")
def render_public_client_website(website_id: int, current_user: Optional[User] = Depends(get_optional_user), db: Session = Depends(get_db)):
    site = db.query(ClientWebsite).options(joinedload(ClientWebsite.configuration), joinedload(ClientWebsite.template), joinedload(ClientWebsite.pages).joinedload(WebsitePage.contents)).filter(ClientWebsite.id == website_id).first()
    if not site:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Website not found.")
    is_privileged = bool(current_user and ((current_user.role and current_user.role.name in ("admin", "super_admin")) or (current_user.client_profile and current_user.client_profile.id == site.client_id)))
    if site.publication_status != "published" and not is_privileged:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This website is currently in draft mode.")
    biz = db.query(BusinessProfile).filter(BusinessProfile.client_id == site.client_id).first()
    products = []
    if biz:
        products = [
            {"id": p.id, "slug": p.slug, "name": p.name, "short_description": p.short_description, "price_myr": float(p.price_myr), "image_url": p.image_url or "/assets/images/product-coffee.svg"}
            for p in db.query(Product).filter(Product.business_profile_id == biz.id, Product.approval_status == "approved").all()
        ]
    cfg = site.configuration
    return {
        "id": site.id, "site_name": site.site_name, "subdomain_slug": site.subdomain_slug, "publication_status": site.publication_status,
        "configuration": {"primary_color": cfg.primary_color if cfg else "#FFA700", "secondary_color": cfg.secondary_color if cfg else "#051329", "logo_url": cfg.logo_url if cfg else "/assets/branding/sdf-logo.svg", "tagline": cfg.tagline if cfg else "", "whatsapp_number": cfg.whatsapp_number if cfg else ""},
        "pages": [{"id": pg.id, "slug": pg.slug, "title": pg.title, "sections": [{"id": s.id, "section_key": s.section_key, "heading": s.heading, "subheading": s.subheading, "body_text": s.body_text} for s in pg.contents]} for pg in site.pages if pg.is_visible],
        "products": products,
    }
