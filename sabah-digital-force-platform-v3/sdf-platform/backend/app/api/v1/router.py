from fastapi import APIRouter
from app.api.v1.endpoints import admin, auth, client, marketplace, payments, public, uploads

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(public.router)
api_router.include_router(marketplace.router)
api_router.include_router(payments.router)
api_router.include_router(client.router)
api_router.include_router(admin.router)
api_router.include_router(uploads.router)
