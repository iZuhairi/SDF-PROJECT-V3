import json
from decimal import Decimal
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.core.security import hash_password
from app.models.platform import (
    BusinessProfile, Client, ClientWebsite, Domain, HostingSubscription,
    MarketingCampaign, PortfolioProject, Product, ProductCategory, Role,
    Service, ServiceCategory, ServicePackage, Testimonial, User,
    WebsiteConfiguration, WebsiteContent, WebsitePage, WebsiteTemplate,
)


def seed_initial_data(db: Session) -> None:
    settings = get_settings()
    role_defs = {
        "super_admin": "Full platform governance, security, billing, and configuration access",
        "admin": "Operations, client onboarding, product approvals, orders, and CMS management",
        "client": "Business owner managing assigned websites, business profile, and marketplace listings",
        "customer": "Marketplace buyer and service inquiry user",
    }
    roles = {}
    for r_name, r_desc in role_defs.items():
        role = db.query(Role).filter(Role.name == r_name).first()
        if not role:
            role = Role(name=r_name, description=r_desc)
            db.add(role)
            db.flush()
        roles[r_name] = role

    admin_user = db.query(User).filter(User.email == settings.INITIAL_ADMIN_EMAIL).first()
    if not admin_user:
        admin_user = User(
            email=settings.INITIAL_ADMIN_EMAIL,
            full_name=settings.INITIAL_ADMIN_NAME,
            phone="+60100000000",
            password_hash=hash_password(settings.INITIAL_ADMIN_PASSWORD),
            role_id=roles["super_admin"].id,
            is_active=True,
        )
        db.add(admin_user)
        db.flush()

    categories_data = [
        {
            "slug": "digital-marketing",
            "name": "Digital Marketing Services",
            "description": "Targeted promotion, social media growth, TikTok campaigns, and brand visibility for Sabah businesses.",
            "sort_order": 1,
            "services": [
                ("product-promotion", "Product Promotion", "Structured digital campaigns to showcase local products.", "Strategic product launch campaigns and audience targeting for UMKM and manufacturers."),
                ("social-media-marketing", "Social Media Marketing", "Consistent brand presence across Facebook and Instagram.", "Content calendars, visual creatives, and engagement reporting."),
                ("tiktok-marketing", "TikTok Marketing", "Short-form video strategy and campaign management.", "Concept scripting, product showcases, and campaign optimization."),
                ("content-creation-branding", "Content Creation & Branding", "Visual identity and digital marketing assets.", "Logo systems, color standards, and promotional media kits."),
                ("business-digitalization", "Business Digitalization", "Transition from offline operations to connected digital workflows.", "Digital catalog setup, WhatsApp funnels, and online ordering."),
            ],
        },
        {
            "slug": "website-services",
            "name": "Website Services",
            "description": "Responsive, manageable websites, domain registration, hosting, and ongoing maintenance.",
            "sort_order": 2,
            "services": [
                ("business-website-dev", "Business Website Development", "Professional multi-page corporate and SME websites.", "Custom-configured business websites powered by the SDF Website Management Engine."),
                ("company-profile-website", "Company Profile Website", "Credible digital company profiles for tenders and partners.", "Structured company overview, capabilities, and direct contact pathways."),
                ("landing-page-dev", "Landing Page Development", "Focused single-page funnels for campaigns and launches.", "Fast-loading conversion pages integrated with WhatsApp and inquiry capture."),
                ("ecommerce-website", "E-Commerce Website", "Online storefronts with product catalogs and Billplz readiness.", "Complete digital store setup with product management and order tracking."),
                ("domain-hosting-maintenance", "Domain, Hosting & Maintenance", "Managed domain registration, annual hosting, and edits.", "Reliable hosting lifecycle tracking and scheduled website maintenance."),
            ],
        },
        {
            "slug": "learning-consultation",
            "name": "Learning & Consultation Services",
            "description": "Configurable digital coaching, workshops, and one-on-one business consultations.",
            "sort_order": 3,
            "services": [
                ("digital-strategy-consultation", "Digital Strategy Consultation", "Tailored advisory sessions for UMKM and SME founders.", "Format and schedule are configurable based on your business needs."),
                ("practical-digital-coaching", "Practical Digital Coaching & Training", "Configurable hands-on guidance on social media and web tools.", "Program modules are tailored upon inquiry without pre-invented fixed pricing."),
            ],
        },
    ]

    for cat_info in categories_data:
        cat = db.query(ServiceCategory).filter(ServiceCategory.slug == cat_info["slug"]).first()
        if not cat:
            cat = ServiceCategory(slug=cat_info["slug"], name=cat_info["name"], description=cat_info["description"], sort_order=cat_info["sort_order"])
            db.add(cat)
            db.flush()
        for s_slug, s_name, s_short, s_full in cat_info["services"]:
            if not db.query(Service).filter(Service.slug == s_slug).first():
                db.add(Service(
                    category_id=cat.id,
                    slug=s_slug,
                    name=s_name,
                    short_description=s_short,
                    full_description=s_full,
                    delivery_mode="inquiry_only" if cat_info["slug"] == "learning-consultation" else "managed_service",
                    is_configurable=True,
                ))

    packages_data = [
        ("PKG-WEB-STARTER", "UMKM Starter Website Package", "website_package", "one_time", False, ["Responsive Company Profile or Landing Page", "Template Selection from SDF Gallery", "Client Dashboard Content Editor Access", "WhatsApp Direct Inquiry Button"]),
        ("PKG-WEB-BUSINESS", "SME Growth Website Package", "website_package", "one_time", True, ["Multi-Page Corporate Website", "Integrated Product Showcase Catalog", "Full Client Website Management Engine", "Domain & Hosting Configuration Assistance"]),
        ("PKG-WEB-ECOMMERCE", "Full E-Commerce & Marketplace Package", "website_package", "one_time", False, ["Custom Online Storefront & Product Catalog", "Shopping Cart & Checkout Workflow", "Billplz Payment Gateway Readiness", "SDF Marketplace Featured Listing Eligibility"]),
        ("PKG-DOMAIN-REG", "Domain Registration (.com / .my / .com.my)", "domain", "annual", False, ["Domain Availability Verification", "DNS Record Configuration & SSL Setup", "Annual Expiry & Renewal Tracking"]),
        ("PKG-HOSTING-ANNUAL", "Managed Annual Web Hosting", "hosting", "annual", False, ["Managed Cloud Hosting Environment", "HTTPS / SSL Provisioning", "Automated Backups & Monitoring"]),
        ("PKG-DESIGN-DEV-CUSTOM", "Custom Website Design, Development & Maintenance", "maintenance", "custom", False, ["Bespoke UI/UX Design & Custom Development", "Ongoing Content Updates & Maintenance", "Configurable Scope Based on Requirements"]),
    ]
    for code, name, ptype, period, featured, feats in packages_data:
        if not db.query(ServicePackage).filter(ServicePackage.package_code == code).first():
            db.add(ServicePackage(
                package_code=code, name=name, package_type=ptype, billing_period=period,
                price_myr=None, is_price_configured=False,
                price_label="Configurable Rate — Set by Admin / Request Quote",
                features_json=json.dumps(feats), is_featured=featured,
            ))

    templates_data = [
        ("kinabalu-corporate-pro", "Kinabalu Corporate Pro", "Corporate", "Clean executive layout for Sabah SMEs, consultancies, and service companies.", "/assets/images/template-corporate.svg?v=3"),
        ("borneo-umkm-showcase", "Borneo UMKM Showcase", "UMKM Showcase", "Product-forward storefront designed for local food producers and Sabah entrepreneurs.", "/assets/images/template-umkm.svg?v=3"),
        ("tanjung-commerce-store", "Tanjung Commerce Store", "E-Commerce", "Modern retail catalog layout built for direct online orders and mobile shoppers.", "/assets/images/template-ecommerce.svg?v=3"),
        ("sabah-campaign-landing", "Sabah Campaign Landing", "Landing Page", "High-focus single-page promotional template for product launches and TikTok campaigns.", "/assets/images/template-landing.svg?v=3"),
    ]
    tpl_map = {}
    for slug, name, cat, desc, img in templates_data:
        tpl = db.query(WebsiteTemplate).filter(WebsiteTemplate.slug == slug).first()
        if not tpl:
            tpl = WebsiteTemplate(slug=slug, name=name, category=cat, description=desc, preview_image_url=img)
            db.add(tpl)
            db.flush()
        tpl_map[slug] = tpl

    demo_email = "demo.client@sabahdigitalforce.my"
    if not db.query(User).filter(User.email == demo_email).first():
        demo_user = User(
            email=demo_email, full_name="Aiman Hakim (Demo UMKM Client)", phone="+60138880001",
            password_hash=hash_password("ClientDemo@2026!"), role_id=roles["client"].id, is_active=True,
        )
        db.add(demo_user)
        db.flush()
        demo_client = Client(
            user_id=demo_user.id, company_name="Sabah Digital Force (SDF)",
            ssm_number="202403001234", industry="Food & Agro Manufacturing", district="Kota Kinabalu", whatsapp_number="60138880001",
        )
        db.add(demo_client)
        db.flush()
        demo_site = ClientWebsite(
            client_id=demo_client.id, template_id=tpl_map["borneo-umkm-showcase"].id,
            site_name="Borneo Spice & Agro Official Site", subdomain_slug="borneo-spice-agro", publication_status="published",
        )
        db.add(demo_site)
        db.flush()
        db.add(WebsiteConfiguration(
            website_id=demo_site.id, primary_color="#FFA700", secondary_color="#051329",
            logo_url="/assets/branding/sdf-logo.svg", tagline="Authentic Sabah Pepper, Ginger & Artisanal Pantry Goods",
            contact_email="sales@borneospice-demo.my", whatsapp_number="60138880001",
        ))
        hp = WebsitePage(website_id=demo_site.id, slug="home", title="Home", sort_order=1)
        db.add(hp)
        db.flush()
        db.add(WebsiteContent(
            page_id=hp.id, section_key="hero", heading="From Sabah Farms to Your Kitchen Table",
            subheading="Pure Tenom coffee blends, Tambunan ginger powder, and Ranau highland spices.",
            body_text="We partner with smallholder farmers across Sabah to bring traceable local goods to retail and wholesale buyers.",
            cta_label="Explore Our Products", cta_url="#products",
        ))
        db.add(Domain(website_id=demo_site.id, domain_name="borneospice-demo.sabahdigitalforce.my", dns_status="verified", status="active"))
        db.add(HostingSubscription(website_id=demo_site.id, plan_name="SDF Managed Standard Hosting", status="active"))

        cat_food = ProductCategory(slug="sabah-food-beverage", name="Add-On Sistem & Website")
        cat_craft = ProductCategory(slug="handicrafts-lifestyle", name="Teras Utama • Wajib Dahulu")
        db.add_all([cat_food, cat_craft])
        db.flush()

        biz = BusinessProfile(
            client_id=demo_client.id, slug="borneo-spice-agro", business_name="Sabah Digital Force (SDF)",
            district="Kota Kinabalu", whatsapp_number="60138880001", email="sales@borneospice-demo.my", is_verified=True,
        )
        db.add(biz)
        db.flush()
        db.add_all([
            Product(business_profile_id=biz.id, category_id=cat_food.id, slug="tenom-heritage-roast-coffee-250g", name="Add-On: Dedicated Sales Website", short_description="Official business domain, service/product catalog, shopping cart checkout & Billplz online payment. Requires Core Content Package first.", description="Slow-roasted small-batch Sabah coffee.", price_myr=Decimal("270.00"), stock_qty=120, image_url="/assets/images/service-website-addon.svg?v=2", approval_status="approved", is_featured=True, is_promoted=True),
            Product(business_profile_id=biz.id, category_id=cat_food.id, slug="tambunan-pure-ginger-powder-150g", name="Add-On: AI Booking System (30 Days)", short_description="Automated booking slots, calendar management, schedule reminders & customer follow-ups. Requires Core Content Package first.", description="Hygienically processed Tambunan ginger powder.", price_myr=Decimal("30.00"), stock_qty=85, image_url="/assets/images/service-booking-ai.svg?v=2", approval_status="approved", is_featured=True),
            Product(business_profile_id=biz.id, category_id=cat_craft.id, slug="rungus-inspired-woven-tote", name="Entrepreneur Viral Content Package (Core)", short_description="20 promotional videos, 20 sales posters & 20 persuasive copywriting scripts for FB, Threads, WhatsApp, IG & TikTok (Worth RM5,000).", description="Crafted by Sabah community artisans.", price_myr=Decimal("500.00"), stock_qty=30, image_url="/assets/images/service-content-viral.svg?v=2", approval_status="approved", is_featured=True, is_promoted=True),
        ])

    if db.query(PortfolioProject).count() == 0:
        db.add_all([
            PortfolioProject(slug="agro-export-digital-storefront", title="Sabah Agro Producer Digital Storefront", category="Website Development", client_sector="Food & Agriculture UMKM", summary="Reference architecture demonstrating product catalog organization and mobile checkout for Sabah agro businesses.", deliverables_json=json.dumps(["Responsive Storefront", "Product Catalog CMS", "Mobile Checkout"]), preview_image_url="/assets/images/template-umkm.svg?v=3"),
            PortfolioProject(slug="tiktok-short-form-product-launch", title="Short-Form Product Launch Campaign Framework", category="Digital Marketing", client_sector="Consumer Goods & Retail", summary="Structured content calendar and video hook framework built for TikTok and Instagram launches.", deliverables_json=json.dumps(["Campaign Strategy", "Content Scripting", "Conversion Landing Page"]), preview_image_url="/assets/images/template-landing.svg?v=3"),
            PortfolioProject(slug="corporate-profile-tender-readiness", title="Corporate Engineering & Services Portal", category="Business Digitalization", client_sector="B2B & Technical Services", summary="Clean corporate website structure featuring service breakdowns and structured inquiry capture.", deliverables_json=json.dumps(["Company Profile Website", "Brand System", "Lead Inquiry Pipeline"]), preview_image_url="/assets/images/template-corporate.svg?v=3"),
        ])

    if db.query(Testimonial).count() == 0:
        db.add_all([
            Testimonial(author_name="Sample UMKM Partner (Configurable in Admin)", business_role="Local Food Producer, Kota Kinabalu", quote="Having a manageable website and product catalog in one place makes sharing our products with buyers much simpler."),
            Testimonial(author_name="Sample SME Client (Configurable in Admin)", business_role="Service Business Owner, Sabah", quote="Structured package onboarding and direct WhatsApp integration streamlined our customer inquiries."),
        ])

    if db.query(MarketingCampaign).count() == 0:
        db.add(MarketingCampaign(title="Sabah UMKM Digital Visibility Drive", channel="Multi-Channel (TikTok, Facebook & Marketplace)", summary="Featured spotlight initiative promoting verified Sabah local products.", target_audience="Sabah UMKM & Manufacturers"))

    db.commit()
