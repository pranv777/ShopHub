# ShopHub - Role-Based E-Commerce Platform

Full-stack e-commerce app with **Admin / Sales Person / User** roles. Role permissions are enforced
on the **backend** (FastAPI dependencies return `403` for forbidden actions); the React UI only adapts
navigation on top of that.

| | |
|---|---|
| **Live frontend (Vercel)** | `https://<your-app>.vercel.app` _(fill in after deploying)_ |
| **Live backend (Render)** | `https://<your-api>.onrender.com` (API docs at `/docs`) _(fill in)_ |
| **GitHub repo** | `https://github.com/<you>/<repo>` _(fill in)_ |

> Render's free tier sleeps after inactivity - the first request can take ~30-60 s.

## Stack

| Layer | Tech |
|---|---|
| Frontend | React 18 + JavaScript + Vite, Tailwind CSS, shadcn/ui (JS), React Router, Axios, Context API |
| Backend | Python 3.12 + FastAPI, Pydantic v2, SQLAlchemy 2, Alembic |
| Database | PostgreSQL |
| Auth | JWT (PyJWT) + bcrypt |
| Images | Cloudinary (signed direct browser upload) |
| Payments | Razorpay (test mode) |
| Quality | Pytest + HTTPX test client, Vitest, Ruff, mypy, ESLint, Prettier |
| Deploy | Render (backend + Postgres) and Vercel (frontend) |

## Repository layout

```
backend/    FastAPI app (app/), Alembic migrations (alembic/), tests (tests/)
frontend/   React + Vite app (src/)
render.yaml Render blueprint
```

## Setup (local)

Prerequisites: Python 3.12+, Node 20+, a PostgreSQL database, a Cloudinary account, Razorpay **test** keys.

### Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env                                    # then fill in the values
createdb ecommerce                                      # or create the DB any way you like
alembic upgrade head                                    # create tables
python -m app.seed                                      # demo accounts + sample products
uvicorn app.main:app --reload                           # http://localhost:8000/docs
```

### Frontend

```bash
cd frontend
npm install
cp .env.example .env                                    # VITE_API_URL=http://localhost:8000
npm run dev                                             # http://localhost:5173
```

### Quality checks / tests

```bash
cd backend  && pytest && ruff check . && ruff format --check . && mypy app
cd frontend && npm test && npm run lint && npm run format:check
```

Backend tests use an in-memory SQLite database and mock the Razorpay HTTP call, so they need no
external services.

## Environment variables

Backend (`backend/.env.example`):

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string (`postgres://` / `postgresql://` accepted) |
| `JWT_SECRET`, `ACCESS_TOKEN_EXPIRE_MINUTES` | Token signing secret and lifetime |
| `CORS_ORIGINS` | Comma-separated allowed frontend origins (no trailing slash) |
| `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET`, `CLOUDINARY_FOLDER` | Cloudinary credentials |
| `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET` | Razorpay **test** keys (`rzp_test_...`) |
| `SEED_ADMIN_PASSWORD`, `SEED_SALES_PASSWORD`, `SEED_USER_PASSWORD` | Passwords for the seeded demo accounts |

Frontend (`frontend/.env.example`): `VITE_API_URL` - base URL of the backend.

## Test credentials

Created by `python -m app.seed` (passwords can be overridden with the `SEED_*` variables).

| Role | Email | Password |
|---|---|---|
| Admin | admin@example.com | Admin@123 |
| Sales Person | sales@example.com | Sales@123 |
| User | user@example.com | User@123 |

> If you change the `SEED_*` passwords for the deployed app, update this table before submitting.

Razorpay test payment: in checkout choose Card and use Razorpay's test card (e.g. `4111 1111 1111 1111`,
any future expiry, any CVV, OTP `1234` if asked) or the test UPI id `success@razorpay`.

## Screenshots

![Products](docs/screenshots/products.png)

![Cart & checkout](docs/screenshots/cart.png)

![Orders](docs/screenshots/orders.png)

![Admin dashboard](docs/screenshots/admin.png)

## Deployment

**Backend -> Render.** Either use the `render.yaml` blueprint, or create a Web Service manually:
root directory `backend`, build `pip install -r requirements.txt`, start
`alembic upgrade head && python -m app.seed && uvicorn app.main:app --host 0.0.0.0 --port $PORT`,
and add every variable from the table above in the Render dashboard. Set `CORS_ORIGINS` to the Vercel URL.

**Frontend -> Vercel.** Import the repo, set **Root Directory** to `frontend`, framework preset Vite,
and add `VITE_API_URL=https://<your-api>.onrender.com`. `vercel.json` rewrites all routes to
`index.html` so React Router deep links work.

Then verify live: login -> browse -> add to cart -> pay -> order appears under *My Orders*.

## API overview

| Area | Endpoints | Access |
|---|---|---|
| Auth | `POST /auth/register`, `POST /auth/login`, `GET /auth/me` | public / any logged-in |
| Products | `GET /products` (q, category, min_price, max_price, sort, page), `GET /products/categories`, `GET /products/{id}` | public |
| | `POST /products`, `PUT/DELETE /products/{id}`, `GET /products/manage`, `GET /products/upload-signature` | Admin, Sales (Sales: own products only) |
| Cart / Wishlist | `/cart/...`, `/wishlist/...` | User |
| Payments | `POST /payments/create-order`, `POST /payments/verify` | User |
| Orders | `GET /orders/my` | User |
| | `GET /orders/seller` | Sales (own line items only) |
| | `GET /orders`, `GET /orders/stats`, `PATCH /orders/{id}/status` | Admin |
| Users | `GET /users`, `PATCH /users/{id}` (role, is_active) | Admin |

## Feature Completion Summary

| Feature | Implementation summary |
|---|---|
| Authentication | JWT bearer tokens with bcrypt-hashed passwords. Public registration always creates a `user`; roles can only be changed by an admin. |
| Role-Based Access | `require_roles(...)` FastAPI dependencies on every protected route. Admin: everything. Sales: own products + orders containing them. User: browse, cart, wishlist, own orders. Forbidden calls get `403` regardless of the UI. |
| Product CRUD | Public list/search/filter (keyword, category, price range, sort, pagination). Create/update/delete with ownership validation (sales -> own only, admin -> any). |
| Cloudinary upload | Backend signs an upload request (`/products/upload-signature`); the browser uploads straight to Cloudinary and only the returned URL is stored. The API rejects any `image_url` that is not a Cloudinary URL. |
| Product listing UI | Responsive grid, debounced search, category/price/sort filters querying the backend; "Add Product" and management links shown only to Admin/Sales. |
| Wishlist | Add/remove (idempotent), dedicated page, heart toggle on cards. |
| Cart | Add, change quantity (1-99), remove; navbar badge shows total item count. Totals are computed server-side. |
| Razorpay | Backend prices the cart and creates the Razorpay order; after checkout the HMAC-SHA256 signature is verified server-side before the order is marked paid and the cart cleared. |
| Order history & dashboards | User: own orders. Sales: orders containing their products (only their line items/subtotal). Admin: all orders, status updates, stats (total sales, orders, users, products). |
| Admin user management | Admin can change user roles and enable/disable accounts (cannot demote/disable self). |
| Deployment | Backend on Render (+ Postgres, migrations run on start), frontend on Vercel. |

**Assumptions / limitations**

- Only the *User* role can use cart, wishlist and checkout (per the permissions table).
- An order is created in `pending_payment` when Razorpay checkout opens and becomes `paid` only after signature verification; unpaid attempts are hidden from every order list.
- No stock tracking, shipping address, refunds or Razorpay webhooks (out of scope for the one-day brief); if the browser closes between payment and verification the order stays pending.
- Sales/Admin accounts cannot be self-registered - an admin promotes a registered user (or use the seeded accounts).
