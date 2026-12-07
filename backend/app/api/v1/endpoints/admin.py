import json
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session, joinedload
from app.core.database import get_db
from app.core.deps import record_audit_log, require_roles
from app.models.platform import (
    AuditLog, Client, ClientWebsite, Domain, HostingSubscription,
    MarketplaceOrder, Payment, Product, ServiceOrder, ServicePackage,
    SupportTicket, User, WebsiteConfiguration, WebsiteContent, WebsitePage,
)
from app.schemas.platform import AdminPackageUpdate, AdminProductReview, AdminTicketReply, AdminWebsiteCreate

router = APIRouter(prefix="/admin", tags=["Admin Governance"])


@router.get("/overview")
def admin_overview(admin_user: User = Depends(require_roles("admin", "super_admin")), db: Session = Depends(get_db)):
    return {
        "metrics": {
            "total_users": db.query(User).count(),
            "total_clients": db.query(Client).count(),
            "total_websites": db.query(ClientWebsite).count(),
            "published_websites": db.query(ClientWebsite).filter(ClientWebsite.publication_status == "published").count(),
            "total_products": db.query(Product).count(),
            "pending_products": db.query(Product).filter(Product.approval_status == "pending_approval").count(),
            "service_orders": db.query(ServiceOrder).count(),
            "marketplace_orders": db.query(MarketplaceOrder).count(),
            "open_tickets": db.query(SupportTicket).filter(SupportTicket.status.in_(("open", "in_progress"))).count(),
            "total_payments": db.query(Payment).count(),
        }
    }


@router.get("/clients")
def admin_list_clients(admin_user: User = Depends(require_roles("admin", "super_admin")), db: Session = Depends(get_db)):
    return [
        {"id": c.id, "full_name": c.user.full_name if c.user else "", "email": c.user.email if c.user else "", "company_name": c.company_name, "district": c.district, "websites_count": len(c.websites)}
        for c in db.query(Client).options(joinedload(Client.user), joinedload(Client.websites)).all()
    ]


@router.get("/websites")
def admin_list_websites(admin_user: User = Depends(require_roles("admin", "super_admin")), db: Session = Depends(get_db)):
    return [
        {"id": s.id, "client_id": s.client_id, "client_company": s.client.company_name if s.client else "", "site_name": s.site_name, "subdomain_slug": s.subdomain_slug, "domain_name": s.domain.domain_name if s.domain else None, "publication_status": s.publication_status}
        for s in db.query(ClientWebsite).options(joinedload(ClientWebsite.client), joinedload(ClientWebsite.domain)).all()
    ]


@router.post("/websites", status_code=status.HTTP_201_CREATED)
def admin_create_client_website(payload: AdminWebsiteCreate, request: Request, admin_user: User = Depends(require_roles("admin", "super_admin")), db: Session = Depends(get_db)):
    client = db.query(Client).filter(Client.id == payload.client_id).first()
    if not client:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client not found.")
    if db.query(ClientWebsite).filter(ClientWebsite.subdomain_slug == payload.subdomain_slug).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Subdomain slug already exists.")
    site = ClientWebsite(client_id=client.id, template_id=payload.template_id, site_name=payload.site_name.strip(), subdomain_slug=payload.subdomain_slug.strip(), publication_status=payload.publication_status)
    db.add(site)
    db.flush()
    db.add(WebsiteConfiguration(website_id=site.id, primary_color="#FFA700", secondary_color="#051329", logo_url="/assets/branding/sdf-logo.svg", tagline=f"Welcome to {site.site_name}"))
    hp = WebsitePage(website_id=site.id, slug="home", title="Home", sort_order=1)
    db.add(hp)
    db.flush()
    db.add(WebsiteContent(page_id=hp.id, section_key="hero", heading=site.site_name, subheading="Managed on Sabah Digital Force.", body_text="Edit anytime in Client Dashboard."))
    if payload.domain_name:
        db.add(Domain(website_id=site.id, domain_name=payload.domain_name.strip()))
    db.add(HostingSubscription(website_id=site.id, plan_name=payload.hosting_plan))
    db.commit()
    record_audit_log(db, action="admin_created_client_website", resource_type="client_website", resource_id=str(site.id), user=admin_user, ip_address=request.client.host if request.client else None)
    return {"id": site.id, "site_name": site.site_name, "message": "Client website created."}


@router.put("/packages/{package_id}")
def admin_update_package(package_id: int, payload: AdminPackageUpdate, request: Request, admin_user: User = Depends(require_roles("admin", "super_admin")), db: Session = Depends(get_db)):
    pkg = db.query(ServicePackage).filter(ServicePackage.id == package_id).first()
    if not pkg:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Service package not found.")
    if payload.name is not None:
        pkg.name = payload.name.strip()
    if payload.price_myr is not None:
        pkg.price_myr = payload.price_myr
        pkg.is_price_configured = True
        pkg.price_label = f"RM {float(payload.price_myr):,.2f}"
    if payload.is_price_configured is not None:
        pkg.is_price_configured = payload.is_price_configured
    if payload.price_label is not None:
        pkg.price_label = payload.price_label
    if payload.features is not None:
        pkg.features_json = json.dumps(payload.features)
    db.commit()
    record_audit_log(db, action="admin_updated_service_package", resource_type="service_package", resource_id=str(pkg.id), user=admin_user, ip_address=request.client.host if request.client else None)
    return {"id": pkg.id, "price_label": pkg.price_label, "message": "Package updated."}


@router.get("/products")
def admin_list_all_products(admin_user: User = Depends(require_roles("admin", "super_admin")), db: Session = Depends(get_db)):
    return [
        {"id": p.id, "name": p.name, "business_name": p.business_profile.business_name if p.business_profile else "Unknown", "price_myr": float(p.price_myr), "approval_status": p.approval_status}
        for p in db.query(Product).options(joinedload(Product.business_profile)).all()
    ]


@router.put("/products/{product_id}/review")
def admin_review_product(product_id: int, payload: AdminProductReview, admin_user: User = Depends(require_roles("admin", "super_admin")), db: Session = Depends(get_db)):
    p = db.query(Product).filter(Product.id == product_id).first()
    if not p:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    p.approval_status = payload.approval_status
    if payload.is_featured is not None:
        p.is_featured = payload.is_featured
    db.commit()
    return {"id": p.id, "approval_status": p.approval_status}


@router.get("/orders")
def admin_list_all_orders(admin_user: User = Depends(require_roles("admin", "super_admin")), db: Session = Depends(get_db)):
    return {
        "service_orders": [{"order_number": o.order_number, "customer_name": o.customer_name, "quoted_amount_myr": float(o.quoted_amount_myr) if o.quoted_amount_myr else None, "order_status": o.order_status} for o in db.query(ServiceOrder).all()],
        "marketplace_orders": [{"order_number": m.order_number, "customer_name": m.customer_name, "total_myr": float(m.total_myr), "order_status": m.order_status, "payment_status": m.payment_status} for m in db.query(MarketplaceOrder).all()],
    }


@router.get("/tickets")
def admin_list_tickets(admin_user: User = Depends(require_roles("admin", "super_admin")), db: Session = Depends(get_db)):
    return [{"id": t.id, "ticket_number": t.ticket_number, "subject": t.subject, "message": t.message, "status": t.status} for t in db.query(SupportTicket).all()]


@router.put("/tickets/{ticket_id}")
def admin_reply_ticket(ticket_id: int, payload: AdminTicketReply, admin_user: User = Depends(require_roles("admin", "super_admin")), db: Session = Depends(get_db)):
    t = db.query(SupportTicket).filter(SupportTicket.id == ticket_id).first()
    if not t:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found.")
    t.admin_reply = payload.admin_reply
    t.status = payload.status
    db.commit()
    return {"id": t.id, "status": t.status}


@router.get("/audit-logs")
def admin_get_audit_logs(admin_user: User = Depends(require_roles("admin", "super_admin")), db: Session = Depends(get_db)):
    return [
        {"id": l.id, "actor_email": l.actor_email or "anonymous", "action": l.action, "resource_type": l.resource_type, "resource_id": l.resource_id, "status": l.status}
        for l in db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(100).all()
    ]
