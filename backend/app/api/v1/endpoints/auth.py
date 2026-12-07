import re
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session, joinedload
from app.core.database import get_db
from app.core.deps import get_current_user, record_audit_log
from app.core.rate_limit import rate_limit
from app.core.security import create_access_token, hash_password, verify_password
from app.models.platform import BusinessProfile, Client, Role, User
from app.schemas.platform import AuthResponse, LoginRequest, RegisterRequest, UserOut

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "business"


def _serialize_user(user: User) -> UserOut:
    return UserOut(
        id=user.id, email=user.email, full_name=user.full_name, phone=user.phone,
        role=user.role.name if user.role else "customer", is_active=user.is_active,
        client_id=user.client_profile.id if user.client_profile else None,
    )


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(rate_limit(20, 60))])
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    email_norm = payload.email.strip().lower()
    if db.query(User).filter(User.email == email_norm).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists.")

    target_role_name = "client" if payload.account_type == "client" else "customer"
    role = db.query(Role).filter(Role.name == target_role_name).first()
    if not role:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Role configuration missing.")

    user = User(
        email=email_norm, full_name=payload.full_name.strip(),
        phone=payload.phone.strip() if payload.phone else None,
        password_hash=hash_password(payload.password), role_id=role.id, is_active=True,
    )
    db.add(user)
    db.flush()

    if target_role_name == "client":
        company_name = (payload.company_name or f"{payload.full_name.strip()} Enterprise").strip()
        client = Client(
            user_id=user.id, company_name=company_name,
            district=payload.district.strip() if payload.district else "Sabah",
            whatsapp_number=payload.phone.strip() if payload.phone else None, account_status="active",
        )
        db.add(client)
        db.flush()
        db.add(BusinessProfile(
            client_id=client.id, slug=f"{_slugify(company_name)}-{client.id}", business_name=company_name,
            district=payload.district.strip() if payload.district else "Sabah",
            whatsapp_number=payload.phone.strip() if payload.phone else None, email=email_norm,
        ))

    db.commit()
    user = db.query(User).options(joinedload(User.role), joinedload(User.client_profile)).filter(User.id == user.id).first()
    record_audit_log(db, action="user_registered", resource_type="user", resource_id=str(user.id), user=user, ip_address=request.client.host if request.client else None, details=f"Registered as {target_role_name}")
    return AuthResponse(access_token=create_access_token(subject=str(user.id), role=user.role.name), user=_serialize_user(user))


@router.post("/login", response_model=AuthResponse, dependencies=[Depends(rate_limit(25, 60))])
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    email_norm = payload.email.strip().lower()
    user = db.query(User).options(joinedload(User.role), joinedload(User.client_profile)).filter(User.email == email_norm).first()
    if not user or not verify_password(payload.password, user.password_hash):
        record_audit_log(db, action="login_failed", resource_type="user", resource_id=email_norm, ip_address=request.client.host if request.client else None, details="Invalid credentials", status_label="failed")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This account has been deactivated.")
    record_audit_log(db, action="user_login", resource_type="user", resource_id=str(user.id), user=user, ip_address=request.client.host if request.client else None)
    return AuthResponse(access_token=create_access_token(subject=str(user.id), role=user.role.name), user=_serialize_user(user))


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return _serialize_user(current_user)
