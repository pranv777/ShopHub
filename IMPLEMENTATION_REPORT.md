# Implementation Report

## Features completed
Authentication, role-based access control, product CRUD with Cloudinary uploads, public search and
filters, wishlist, cart, Razorpay test-mode checkout with signature verification, order history and
role dashboards (user / sales / admin), admin user management, migrations, tests, deployment config.

## How each feature was implemented
- **Auth & RBAC** - `app/security.py` (bcrypt, JWT), `app/deps.py` (`get_current_user`, `require_roles`).
  Each router declares the allowed roles as a typed dependency (`AdminUser`, `SellerUser`, `CustomerUser`...).
- **Products** - `app/routers/products.py`. Ownership check `_assert_can_modify` lets admins edit anything
  and sales people only rows where `seller_id == user.id`.
- **Cloudinary** - the server signs `{folder, timestamp}` with the API secret; the browser posts the file
  directly to Cloudinary; the API stores only the returned `https://res.cloudinary.com/...` URL.
- **Cart / wishlist** - unique `(user, product)` constraints; mutations return the fresh cart so the UI stays in sync.
- **Payments** - `/payments/create-order` totals the cart in the DB, creates a Razorpay order via REST and
  stores a `pending_payment` order with item snapshots. `/payments/verify` recomputes
  `HMAC_SHA256(order_id|payment_id, key_secret)`, compares in constant time, then marks the order `paid`
  and empties the cart.
- **Dashboards** - separate role-restricted endpoints (`/orders/my`, `/orders/seller`, `/orders`, `/orders/stats`).

## Challenges and solutions
_Fill in from your own experience while building/deploying. Likely candidates: Render's
`postgres://` URL scheme (handled in `Settings.sqlalchemy_url`), CORS between Vercel and Render
(`CORS_ORIGINS`), keeping unpaid checkouts out of order lists, bcrypt's 72-byte limit (password length is validated)._

## Pending features / known limitations
No stock tracking, addresses, refunds or payment webhooks; free-tier Render cold starts.

## Test credentials
| Role | Email | Password |
|---|---|---|
| Admin | admin@example.com | Admin@123 |
| Sales Person | sales@example.com | Sales@123 |
| User | user@example.com | User@123 |
