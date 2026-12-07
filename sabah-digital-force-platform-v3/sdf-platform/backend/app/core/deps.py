from typing import Optional
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session, joinedload
from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.platform import AuditLog, Client, ClientWebsite, User

bearer_scheme = HTTPBearer(auto_error=False)


def record_audit_log(
    db: Session,
    *,
    action: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    user: Optional[User] = None,
    ip_address: Optional[str] = None,
    details: Optional[str] = None,
    status_label: str = "success",
) -> None:
    entry = AuditLog(
        user_id=user.id if user else None,
        actor_email=user.email if user else None,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id) if resource_id is not None else None,
        ip_address=ip_address,
        details=details,
        status=status_label,
    )
    db.add(entry)
    db.commit()


def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Optional[User]:
    if not credentials or not credentials.credentials:
        return None
    payload = decode_access_token(credentials.credentials)
    if not payload or "sub" not in payload:
        return None
    try:
        user_id = int(payload["sub"])
    except (ValueError, TypeError):
        return None
    return (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.client_profile))
        .filter(User.id == user_id, User.is_active.is_(True))
        .first()
    )


def get_current_user(user: Optional[User] = Depends(get_optional_user)) -> User:
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please log in.",
        )
    return user


def require_roles(*allowed_roles: str):
    def role_checker(current_user: User = Depends(get_current_user)) -> User:
        role_name = current_user.role.name if current_user.role else ""
        if role_name not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required role: {', '.join(allowed_roles)}.",
            )
        return current_user

    return role_checker


def get_current_client(
    current_user: User = Depends(require_roles("client", "admin", "super_admin")),
    db: Session = Depends(get_db),
) -> Client:
    if current_user.client_profile:
        return current_user.client_profile
    client = db.query(Client).filter(Client.user_id == current_user.id).first()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Client profile not found for this account.",
        )
    return client


def get_owned_website_or_403(
    website_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ClientWebsite:
    website = db.query(ClientWebsite).filter(ClientWebsite.id == website_id).first()
    if not website:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Website not found.")

    role_name = current_user.role.name if current_user.role else ""
    if role_name in ("admin", "super_admin"):
        return website

    client = db.query(Client).filter(Client.user_id == current_user.id).first()
    if not client or website.client_id != client.id:
        record_audit_log(
            db,
            action="unauthorized_website_access_attempt",
            resource_type="client_website",
            resource_id=str(website_id),
            user=current_user,
            ip_address=request.client.host if request.client else None,
            details="Blocked cross-client website access attempt",
            status_label="denied",
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied. You can only manage your own website.",
        )
    return website
