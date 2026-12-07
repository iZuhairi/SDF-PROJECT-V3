import re
import secrets
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session, joinedload
from app.core.database import get_db
from app.core.deps import get_current_client, get_current_user, get_owned_website_or_403, record_audit_log
from app.models.platform import (
    BusinessProfile, Client, ClientWebsite, Invoice, Product, SupportTicket,
    User, WebsiteConfiguration, WebsiteContent, WebsitePage, WebsiteTemplate,
)
from app.schemas.platform import BusinessProfileUpdate, ClientProductCreate, SupportTicketCreate, WebsiteConfigUpdate, WebsiteContentUpdate

router = APIRouter(prefix="/client", tags=["Client Portal & Website Engine"])


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "item"


@router.get("/overview")
def client_dashboard_overview(client: Client = Depends(get_current_client), current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    websites = db.query(ClientWebsite).options(joinedload(ClientWebsite.template), joinedload(ClientWebsite.configuration), joinedload(ClientWebsite.domain), joinedload(ClientWebsite.hosting), joinedload(ClientWebsite.pages).joinedload(WebsitePage.contents)).filter(ClientWebsite.client_id == client.id).all()
    biz = db.query(BusinessProfile).filter(BusinessProfile.client_id == client.id).first()
    products = db.query(Product).filter(Product.business_profile_id == biz.id).order_by(Product.created_at.desc()).all() if biz else []
    invoices = db.query(Invoice).filter(Invoice.customer_email == current_user.email).all()
    tickets = db.query(SupportTicket).filter(SupportTicket.client_id == client.id).order_by(SupportTicket.created_at.desc()).all()
    return {
        "client": {"id": client.id, "company_name": client.company_name, "district": client.district, "whatsapp_number": client.whatsapp_number},
        "metrics": {"websites_count": len(websites), "published_websites": sum(1 for w in websites if w.publication_status == "published"), "products_count": len(products), "approved_products": sum(1 for p in products if p.approval_status == "approved"), "open_tickets": sum(1 for t in tickets if t.status in ("open", "in_progress")), "unpaid_invoices": sum(1 for i in invoices if i.status == "unpaid")},
        "websites": [
            {
                "id": w.id, "site_name": w.site_name, "subdomain_slug": w.subdomain_slug, "publication_status": w.publication_status,
                "configuration": {"primary_color": w.configuration.primary_color, "secondary_color": w.configuration.secondary_color, "logo_url": w.configuration.logo_url, "tagline": w.configuration.tagline, "whatsapp_number": w.configuration.whatsapp_number} if w.configuration else None,
                "domain": {"domain_name": w.domain.domain_name, "dns_status": w.domain.dns_status} if w.domain else None,
                "hosting": {"plan_name": w.hosting.plan_name, "renewal_status": w.hosting.renewal_status} if w.hosting else None,
                "pages": [{"id": pg.id, "slug": pg.slug, "title": pg.title, "sections": [{"id": s.id, "section_key": s.section_key, "heading": s.heading, "subheading": s.subheading, "body_text": s.body_text} for s in pg.contents]} for pg in w.pages],
            }
            for w in websites
        ],
        "products": [{"id": p.id, "name": p.name, "price_myr": float(p.price_myr), "stock_qty": p.stock_qty, "approval_status": p.approval_status} for p in products],
        "tickets": [{"id": t.id, "ticket_number": t.ticket_number, "subject": t.subject, "status": t.status, "admin_reply": t.admin_reply} for t in tickets],
    }


@router.get("/websites/{website_id}")
def get_single_client_website(website: ClientWebsite = Depends(get_owned_website_or_403)):
    return {"id": website.id, "client_id": website.client_id, "site_name": website.site_name, "subdomain_slug": website.subdomain_slug, "publication_status": website.publication_status}


@router.put("/websites/{website_id}/config")
def update_client_website_config(payload: WebsiteConfigUpdate, request: Request, website: ClientWebsite = Depends(get_owned_website_or_403), current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if payload.site_name is not None:
        website.site_name = payload.site_name.strip()
    if payload.template_id is not None:
        tpl = db.query(WebsiteTemplate).filter(WebsiteTemplate.id == payload.template_id).first()
        if not tpl:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found.")
        website.template_id = tpl.id
    if payload.publication_status is not None:
        website.publication_status = payload.publication_status
    cfg = website.configuration or WebsiteConfiguration(website_id=website.id)
    if not website.configuration:
        db.add(cfg)
    for f in ("primary_color", "secondary_color", "logo_url", "tagline", "contact_email", "whatsapp_number", "seo_title", "seo_description"):
        val = getattr(payload, f)
        if val is not None:
            setattr(cfg, f, val)
    db.commit()
    record_audit_log(db, action="client_website_updated", resource_type="client_website", resource_id=str(website.id), user=current_user, ip_address=request.client.host if request.client else None)
    return {"message": "Website configuration saved.", "website_id": website.id}


@router.put("/websites/{website_id}/sections/{section_id}")
def update_client_website_section(section_id: int, payload: WebsiteContentUpdate, website: ClientWebsite = Depends(get_owned_website_or_403), db: Session = Depends(get_db)):
    section = db.query(WebsiteContent).join(WebsitePage).filter(WebsiteContent.id == section_id, WebsitePage.website_id == website.id).first()
    if not section:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Section not found.")
    for f in ("heading", "subheading", "body_text", "cta_label", "cta_url", "image_url"):
        val = getattr(payload, f)
        if val is not None:
            setattr(section, f, val)
    db.commit()
    return {"message": "Website section updated.", "section_id": section.id}


@router.post("/products", status_code=status.HTTP_201_CREATED)
def submit_client_product(payload: ClientProductCreate, client: Client = Depends(get_current_client), db: Session = Depends(get_db)):
    biz = db.query(BusinessProfile).filter(BusinessProfile.client_id == client.id).first()
    if not biz:
        biz = BusinessProfile(client_id=client.id, slug=f"{_slugify(client.company_name)}-{client.id}", business_name=client.company_name)
        db.add(biz)
        db.flush()
    product = Product(
        business_profile_id=biz.id, category_id=payload.category_id, slug=f"{_slugify(payload.name)}-{secrets.token_hex(3)}",
        name=payload.name.strip(), short_description=payload.short_description.strip(), description=payload.description.strip(),
        price_myr=payload.price_myr, stock_qty=payload.stock_qty, image_url=payload.image_url or "/assets/images/product-coffee.svg",
        approval_status="pending_approval",
    )
    db.add(product)
    db.commit()
    return {"id": product.id, "approval_status": product.approval_status, "message": "Product submitted for Admin approval."}


@router.post("/tickets", status_code=status.HTTP_201_CREATED)
def create_client_support_ticket(payload: SupportTicketCreate, client: Client = Depends(get_current_client), current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    tnum = f"TKT-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{secrets.token_hex(3).upper()}"
    db.add(SupportTicket(ticket_number=tnum, client_id=client.id, user_id=current_user.id, category=payload.category, subject=payload.subject, message=payload.message, priority=payload.priority))
    db.commit()
    return {"ticket_number": tnum, "message": "Support ticket created."}
