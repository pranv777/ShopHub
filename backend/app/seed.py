"""Idempotent seed: one account per role plus a few demo products.

Run with:  python -m app.seed
"""

from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import SessionLocal
from app.models import Product, Role, User
from app.security import hash_password


def _img(label: str) -> str:
    return f"https://placehold.co/600x400?text={label}"


def seed(db: Session) -> None:
    s = get_settings()
    accounts = [
        ("Admin", "admin@example.com", s.seed_admin_password, Role.ADMIN),
        ("Sales Person", "sales@example.com", s.seed_sales_password, Role.SALES),
        ("Demo User", "user@example.com", s.seed_user_password, Role.USER),
    ]
    for name, email, password, role in accounts:
        if db.scalar(select(User).where(User.email == email)) is None:
            db.add(
                User(name=name, email=email, password_hash=hash_password(password), role=role.value)
            )
    db.commit()

    if (db.scalar(select(func.count(Product.id))) or 0) == 0:
        seller = db.scalar(select(User).where(User.email == "sales@example.com"))
        assert seller is not None
        demo = [
            (
                "Wireless Headphones",
                "Over-ear Bluetooth headphones, 30h battery.",
                "2499.00",
                "Electronics",
            ),
            ("Mechanical Keyboard", "Hot-swappable 75% keyboard.", "3999.00", "Electronics"),
            ("Running Shoes", "Lightweight everyday trainers.", "1999.00", "Fashion"),
            ("Cotton T-Shirt", "100% cotton, regular fit.", "599.00", "Fashion"),
            ("Steel Water Bottle", "750ml insulated bottle.", "799.00", "Home"),
            ("Desk Lamp", "Dimmable LED desk lamp.", "1299.00", "Home"),
        ]
        for name, description, price, category in demo:
            db.add(
                Product(
                    seller_id=seller.id,
                    name=name,
                    description=description,
                    price=Decimal(price),
                    category=category,
                    image_url=_img(name.replace(" ", "+")),
                )
            )
        db.commit()


if __name__ == "__main__":
    with SessionLocal() as session:
        seed(session)
    print("Seed complete.")
