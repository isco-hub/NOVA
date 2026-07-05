import asyncio
from app.core.database import async_session_factory
from app.models.user import User, Role
from app.models.product import Category, Brand, Product
from app.models.coupon import Coupon, DiscountType
from app.core.security import hash_password
from decimal import Decimal
from datetime import datetime, timezone, timedelta


async def seed():
    async with async_session_factory() as db:
        admin_role = Role(name="Admin", slug="admin", is_system=True, permissions=["*"])
        user_role = Role(name="User", slug="user", is_system=True, permissions=["products:read", "orders:create"])
        db.add_all([admin_role, user_role])
        await db.flush()

        admin = User(
            email="admin@nova.com", password_hash=hash_password("Admin123!"),
            first_name="Admin", last_name="NOVA", is_superuser=True,
            is_verified=True, is_active=True, role_id=admin_role.id,
        )
        user = User(
            email="user@nova.com", password_hash=hash_password("User123!"),
            first_name="John", last_name="Doe", is_verified=True,
            is_active=True, role_id=user_role.id,
        )
        db.add_all([admin, user])

        electronics = Category(name="Electronics", slug="electronics", is_active=True)
        clothing = Category(name="Clothing", slug="clothing", is_active=True)
        home = Category(name="Home & Garden", slug="home-garden", is_active=True)
        books = Category(name="Books", slug="books", is_active=True)
        sports = Category(name="Sports", slug="sports", is_active=True)
        db.add_all([electronics, clothing, home, books, sports])
        await db.flush()

        phone = Category(name="Smartphones", slug="smartphones", parent_id=electronics.id, is_active=True)
        laptop = Category(name="Laptops", slug="laptops", parent_id=electronics.id, is_active=True)
        men = Category(name="Men Clothing", slug="mens-clothing", parent_id=clothing.id, is_active=True)
        women = Category(name="Women Clothing", slug="womens-clothing", parent_id=clothing.id, is_active=True)
        db.add_all([phone, laptop, men, women])

        b_apple = Brand(name="Apple", slug="apple", is_active=True)
        b_samsung = Brand(name="Samsung", slug="samsung", is_active=True)
        b_nike = Brand(name="Nike", slug="nike", is_active=True)
        b_sony = Brand(name="Sony", slug="sony", is_active=True)
        b_adidas = Brand(name="Adidas", slug="adidas", is_active=True)
        db.add_all([b_apple, b_samsung, b_nike, b_sony, b_adidas])
        await db.flush()

        products = [
            Product(name="iPhone 15 Pro", slug="iphone-15-pro", price=Decimal("999"), compare_price=Decimal("1099"), quantity=50, is_featured=True, category_id=phone.id, brand_id=b_apple.id, description="The most powerful iPhone ever. A17 Pro chip, 48MP camera system, and all-day battery life.", sold_count=120),
            Product(name="Samsung Galaxy S24", slug="samsung-galaxy-s24", price=Decimal("799"), compare_price=Decimal("899"), quantity=45, is_featured=True, category_id=phone.id, brand_id=b_samsung.id, description="Galaxy AI is here. The ultimate Galaxy experience.", sold_count=95),
            Product(name="MacBook Air M3", slug="macbook-air-m3", price=Decimal("1099"), quantity=30, is_featured=True, category_id=laptop.id, brand_id=b_apple.id, description="Supercharged by M3 chip. Strikingly thin design.", sold_count=78),
            Product(name="Sony WH-1000XM5", slug="sony-wh-1000xm5", price=Decimal("349"), compare_price=Decimal("399"), quantity=25, is_featured=True, category_id=electronics.id, brand_id=b_sony.id, description="Industry-leading noise canceling.", sold_count=150),
            Product(name="Nike Air Max 270", slug="nike-air-max-270", price=Decimal("150"), quantity=100, is_featured=True, category_id=men.id, brand_id=b_nike.id, description="Comfort meets style.", sold_count=200),
            Product(name="Samsung 65 OLED TV", slug="samsung-65-oled-tv", price=Decimal("1499"), compare_price=Decimal("1799"), quantity=15, is_featured=True, category_id=electronics.id, brand_id=b_samsung.id, description="Stunning OLED display.", sold_count=45),
            Product(name="Apple Watch Series 9", slug="apple-watch-series-9", price=Decimal("399"), quantity=40, category_id=electronics.id, brand_id=b_apple.id, description="Advanced health features.", sold_count=88),
            Product(name="Adidas Ultraboost Light", slug="adidas-ultraboost-light", price=Decimal("190"), quantity=80, category_id=sports.id, brand_id=b_adidas.id, description="The lightest Ultraboost ever.", sold_count=67),
            Product(name="Nike Dri-FIT Tee", slug="nike-dri-fit-tee", price=Decimal("35"), quantity=200, category_id=men.id, brand_id=b_nike.id, description="Moisture-wicking fabric.", sold_count=300),
            Product(name="Adidas Originals Hoodie", slug="adidas-originals-hoodie", price=Decimal("85"), quantity=150, category_id=men.id, brand_id=b_adidas.id, description="Classic trefoil hoodie.", sold_count=175),
        ]
        db.add_all(products)
        await db.flush()

        coupon1 = Coupon(code="WELCOME10", discount_type=DiscountType.PERCENTAGE, discount_value=Decimal("10"), max_discount=Decimal("50"), usage_limit=100, is_active=True, expires_at=datetime.now(timezone.utc) + timedelta(days=30))
        coupon2 = Coupon(code="SAVE50", discount_type=DiscountType.FIXED, discount_value=Decimal("50"), min_order_amount=Decimal("200"), usage_limit=50, is_active=True, expires_at=datetime.now(timezone.utc) + timedelta(days=30))
        db.add_all([coupon1, coupon2])

        await db.commit()
        print("Seed data inserted successfully!")
        print("Admin: admin@nova.com / Admin123!")
        print("User: user@nova.com / User123!")


asyncio.run(seed())
