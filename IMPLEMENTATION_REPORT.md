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

### Preventing incorrect order totals and unverified payments

The checkout flow needed to prevent clients from changing product prices or marking
an order as paid without completing payment.

The backend calculates the total using product prices stored in the database and
creates the Razorpay order with that amount. After checkout, it verifies Razorpay’s
payment signature before marking the order as paid and clearing the cart. Orders
still awaiting payment are excluded from order history.

This keeps pricing and payment confirmation under backend control. A remaining
limitation is that closing the browser before verification can leave an order
pending; webhook-based reconciliation would improve this flow.

## Pending features / known limitations

- Only the *User* role can use cart, wishlist and checkout (per the permissions table).
- An order is created in `pending_payment` when Razorpay checkout opens and becomes `paid` only after signature verification; unpaid attempts are hidden from every order list.
- No stock tracking, shipping address, refunds or Razorpay webhooks (out of scope for the one-day brief); if the browser closes between payment and verification the order stays pending.
- Sales/Admin accounts cannot be self-registered - an admin promotes a registered user (or use the seeded accounts).

## Test credentials
| Role | Email | Password |
|---|---|---|
| Admin | admin@example.com | Admin@123 |
| Sales Person | sales@example.com | Sales@123 |
| User | user@example.com | User@123 |
