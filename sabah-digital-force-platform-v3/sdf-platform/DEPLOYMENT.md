# Deployment Guide — Sabah Digital Force (SDF)

## 1. Docker Compose Production Deployment (Recommended)
1. Copy `.env.example` to `.env` and update `SECRET_KEY`, `POSTGRES_PASSWORD`, `PUBLIC_BASE_URL`, and Billplz production keys (`BILLPLZ_SANDBOX=false`).
2. Start PostgreSQL, FastAPI, and Nginx:
   ```bash
   docker compose up -d --build
   ```
3. Verify health:
   ```bash
   curl http://localhost/api/health
   ```

## 2. HTTPS / SSL Termination
Place Caddy, Nginx with Certbot (Let's Encrypt), or Cloudflare Tunnel in front of port 80/443 so `PUBLIC_BASE_URL` uses `https://` — required for live Billplz payment callbacks.

## 3. Database Backups
Schedule daily PostgreSQL logical backups:
```bash
docker exec sdf_postgres pg_dump -U sdf_user sdf_platform | gzip > sdf_backup_$(date +%F).sql.gz
```
