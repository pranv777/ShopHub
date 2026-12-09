import os

# Must be set before the app is imported.
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["JWT_SECRET"] = "test-secret"
os.environ["RAZORPAY_KEY_ID"] = "rzp_test_dummy"
os.environ["RAZORPAY_KEY_SECRET"] = "razorpay_test_secret"
os.environ["CLOUDINARY_CLOUD_NAME"] = "democloud"
os.environ["CLOUDINARY_API_KEY"] = "123456"
os.environ["CLOUDINARY_API_SECRET"] = "cloud_secret"

from collections.abc import Iterator  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import Session, sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Role, User  # noqa: E402
from app.security import create_access_token, hash_password  # noqa: E402


@pytest.fixture()
def session_factory() -> Iterator[sessionmaker[Session]]:
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture()
def db(session_factory: sessionmaker[Session]) -> Iterator[Session]:
    with session_factory() as session:
        yield session


@pytest.fixture()
def client(session_factory: sessionmaker[Session]) -> Iterator[TestClient]:
    def override_get_db() -> Iterator[Session]:
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def make_user(db: Session):  # type: ignore[no-untyped-def]
    def _make(role: Role, email: str | None = None) -> User:
        user = User(
            name=f"{role.value} user",
            email=email or f"{role.value}@test.com",
            password_hash=hash_password("Password123"),
            role=role.value,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    return _make


def auth(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


@pytest.fixture()
def admin(make_user) -> User:  # type: ignore[no-untyped-def]
    return make_user(Role.ADMIN)


@pytest.fixture()
def sales(make_user) -> User:  # type: ignore[no-untyped-def]
    return make_user(Role.SALES)


@pytest.fixture()
def customer(make_user) -> User:  # type: ignore[no-untyped-def]
    return make_user(Role.USER)


PRODUCT = {
    "name": "Test Lamp",
    "description": "A lamp",
    "price": "499.50",
    "category": "Home",
    "image_url": "https://res.cloudinary.com/democloud/image/upload/v1/lamp.jpg",
}


@pytest.fixture()
def product_payload() -> dict[str, str]:
    return dict(PRODUCT)
