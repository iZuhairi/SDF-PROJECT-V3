import os
import secrets
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from app.core.config import get_settings
from app.core.deps import get_current_user
from app.models.platform import User

router = APIRouter(prefix="/uploads", tags=["Secure File Uploads"])

ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".svg"}
MAGIC_SIGNATURES = {
    ".png": [b"\x89PNG\r\n\x1a\n"],
    ".jpg": [b"\xff\xd8\xff"],
    ".jpeg": [b"\xff\xd8\xff"],
    ".webp": [b"RIFF"],
    ".svg": [b"<svg", b"<?xml"],
}


@router.post("", status_code=status.HTTP_201_CREATED)
async def upload_image(file: UploadFile = File(...), current_user: User = Depends(get_current_user)):
    settings = get_settings()
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported file format.")
    data = await file.read()
    if len(data) == 0 or len(data) > settings.MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File size invalid.")
    header = data[:64].lstrip()
    if not any(header.startswith(sig) for sig in MAGIC_SIGNATURES[ext]):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Magic byte signature mismatch.")
    if ext == ".svg" and b"<script" in data.lower():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="SVG script tags rejected.")
    safe_filename = f"{secrets.token_hex(16)}{ext}"
    with open(os.path.join(settings.UPLOAD_DIR, safe_filename), "wb") as out:
        out.write(data)
    return {"filename": safe_filename, "url": f"/uploads/{safe_filename}"}
