# VELORA – Everything You Love, All in One Place.

VELORA is a Python full-stack e-commerce platform.

Django 6 · Django REST Framework · JWT (SimpleJWT) · PostgreSQL · **React 18 (Vite, Axios, React Router)** · Redis cache · Celery tasks · optional S3 uploads.

## Features
Customer portal: register / login / logout / email verification / forgot+reset+change password / profile / multiple addresses · categories, brands, variants (size/colour), search + filter + sort + pagination · cart (save-for-later, stock validation, server-side discount/tax/shipping) · wishlist (no duplicates) · multi-step checkout with coupons · sandbox payment gateway · order history + tracking timeline · cancel · returns with image evidence + refunds · verified-purchase reviews with moderation, rating distribution and helpful votes.

Admin portal (`/#/admin` + Django admin at `/admin/`): dashboard KPIs, order status workflow, returns/refund approval, inventory (opening/available/reserved/sold/returned, low-stock), customer search/block/spend, coupons, product management with soft-delete, analytics, audit log.
Roles: SUPER ADMIN, PRODUCT MANAGER, ORDER MANAGER, INVENTORY MANAGER, CUSTOMER SUPPORT (Django groups + `accounts/permissions.py`).

## Frontend (React)
Source in `frontend/src` (components/pages/services/hooks/context/utils). The production build is already committed to `backend/static/spa/` and served by Django, so deployment needs no Node. To change the UI: `cd frontend && npm install && npm run build` (or `npm run dev` for hot reload with the API proxied to :8000).

## Run locally (SQLite, no Docker)
```bash
cd backend
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo      # demo catalogue, coupons, users
python manage.py runserver
```
Open http://localhost:8000. Demo logins (override with `SEED_*_PASSWORD` env vars): `admin / Admin@12345` (super admin), `customer / Customer@12345`, staff `pm|om|im|support / Staff@12345`.
Emails (verification/reset links) print to the console.

## Run with Docker + PostgreSQL
```bash
cp .env.example .env
docker compose up --build
docker compose exec web python manage.py seed_demo
```

## Tests
`cd backend && python manage.py test` – 35 tests, organised per app (`accounts`, `cart`, `coupons`, `orders`, `products`, `analytics`): cart/discount/tax maths, coupon rules, stock consistency (purchase → cancel → return → refund), last-item oversell, price tampering, authorization/privilege escalation, invalid JWT, SQLi, bad input, upload validation.

## How the hard challenges are solved
| Challenge | Solution |
|---|---|
| Concurrency | `Inventory` updated with an atomic `UPDATE … WHERE available_stock >= qty` inside `transaction.atomic()`; plus a DB `CHECK (available_stock >= 0)`. Two buyers of the last unit: exactly one succeeds. |
| Price tampering | Prices are read from the DB (`cart/services.py`); client `price` is ignored; payment `amount` must match the DB. |
| Authorization | Every `/api/admin/*` view uses `AreaPermission` (staff + role). Customers get 403; users can only read their own orders. |
| Stock consistency | Reserve at order → sold on payment → released on failure/cancel → returned on return receipt (`orders/services.py`). |
| Coupon abuse | Server validates expiry, min value, caps, per-user & total limits, user/category/product scope, new-user-only; usage recorded per order. |

## Security
Hashed passwords (PBKDF2), JWT with refresh rotation + blacklist, rate limiting (DRF throttles; `auth` scope 20/min), validated image uploads (Pillow verify, 3 MB, JPEG/PNG/WEBP), ORM-only queries, HTML escaping in the UI, secure headers/HSTS/secure cookies when `DEBUG=0`, secrets via env vars. No card data is ever stored (sandbox gateway only).

## Deploy (Render, free tier)
1. Push this folder to a GitHub repo.
2. Render → **New → Blueprint** → select the repo (uses `render.yaml`: Docker web service + managed PostgreSQL).
3. After first deploy open the service **Shell** and run `python manage.py seed_demo` (or `createsuperuser`).
4. Set `SITE_URL` and `CSRF_TRUSTED_ORIGINS` to your Render URL.
Works equally on Railway, Fly.io or any Docker host. Note: Render's free disk is ephemeral, so uploaded images need S3/Cloudinary for production.

## API overview
See `docs/API.md`. Schema/ER diagram: `docs/SCHEMA.md`.

## Optional production extras (all included, all switch on via env vars)
- **Redis caching + shared rate limits:** set `REDIS_URL`. Categories are cached 5 min; DRF throttle counters become shared across workers.
- **Background tasks (Celery):** emails go through `accounts/tasks.py`. With `REDIS_URL` set, run `celery -A config worker -l info` (the `worker` service in docker-compose). With no broker, tasks run inline so nothing breaks.
- **Order notifications:** stored in the DB and delivered to the React app by 15-second polling (toast + bell). This is near-real-time, not websockets.
- **Persistent images:** set `AWS_STORAGE_BUCKET_NAME` (+ credentials; `AWS_S3_ENDPOINT_URL` for R2/Backblaze).
- **Docker + CI:** `docker-compose.yml`, `backend/Dockerfile`, `.github/workflows/ci.yml` (runs the tests against PostgreSQL).

Reused open-source code: none (framework libraries only).
