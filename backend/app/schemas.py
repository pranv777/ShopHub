from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer, StringConstraints

# JSON numbers instead of Pydantic's default Decimal-as-string
Money = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]

Email = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_lower=True,
        max_length=255,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
    ),
]
# Product images must be Cloudinary URLs (returned by a direct Cloudinary upload).
CloudinaryUrl = Annotated[
    str, StringConstraints(max_length=500, pattern=r"^https://res\.cloudinary\.com/")
]


# ---------- Users / auth ----------
class UserCreate(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    email: Email
    password: Annotated[str, StringConstraints(min_length=8, max_length=72)]


class LoginRequest(BaseModel):
    email: Email
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    role: str
    is_active: bool
    created_at: datetime


class UserAdminUpdate(BaseModel):
    role: Literal["admin", "sales", "user"] | None = None
    is_active: bool | None = None


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------- Products ----------
class ProductCreate(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    description: Annotated[str, StringConstraints(max_length=5000)] = ""
    price: Annotated[Decimal, Field(gt=0, max_digits=10, decimal_places=2)]
    category: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    image_url: CloudinaryUrl | None = None


class ProductUpdate(BaseModel):
    name: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
        | None
    ) = None
    description: Annotated[str, StringConstraints(max_length=5000)] | None = None
    price: Annotated[Decimal, Field(gt=0, max_digits=10, decimal_places=2)] | None = None
    category: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
        | None
    ) = None
    image_url: CloudinaryUrl | None = None


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    seller_id: int
    name: str
    description: str
    price: Money
    category: str
    image_url: str | None
    created_at: datetime


class ProductListOut(BaseModel):
    items: list[ProductOut]
    total: int
    page: int
    page_size: int


class UploadSignatureOut(BaseModel):
    cloud_name: str
    api_key: str
    timestamp: int
    folder: str
    signature: str
    upload_url: str


# ---------- Cart / wishlist ----------
class CartItemIn(BaseModel):
    product_id: int
    quantity: Annotated[int, Field(ge=1, le=99)] = 1


class CartQuantityUpdate(BaseModel):
    quantity: Annotated[int, Field(ge=1, le=99)]


class CartItemOut(BaseModel):
    product: ProductOut
    quantity: int
    line_total: Money


class CartOut(BaseModel):
    items: list[CartItemOut]
    total: Money
    count: int


# ---------- Orders / payments ----------
class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int | None
    seller_id: int
    name: str
    price: Money
    quantity: int
    image_url: str | None


class OrderOut(BaseModel):
    id: int
    status: str
    total_amount: Money
    currency: str
    created_at: datetime
    razorpay_order_id: str
    razorpay_payment_id: str | None
    items: list[OrderItemOut]
    customer_name: str | None = None
    customer_email: str | None = None


class OrderStatusUpdate(BaseModel):
    status: Literal["paid", "processing", "shipped", "delivered", "cancelled"]


class OrderStats(BaseModel):
    total_sales: float
    total_orders: int
    total_users: int
    total_products: int
    orders_by_status: dict[str, int]


class CreatePaymentOrderOut(BaseModel):
    order_id: int
    razorpay_order_id: str
    amount: int  # in paise
    currency: str
    key_id: str


class PaymentVerifyIn(BaseModel):
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str
