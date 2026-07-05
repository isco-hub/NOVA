import pytest
import asyncio
from typing import AsyncGenerator
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.main import app
from app.core.database import Base, get_db
from app.core.security import hash_password, create_access_token
from app.models.user import User, Role
from app.models.product import Category, Brand, Product

TEST_DATABASE_URL = "sqlite+aiosqlite:///./test.db"


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
async def engine():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.fixture
async def db_session(engine) -> AsyncGenerator[AsyncSession, None]:
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as session:
        yield session


@pytest.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_db():
        yield db_session
    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
async def test_user(db_session: AsyncSession) -> User:
    user = User(
        email="test@example.com",
        password_hash=hash_password("TestPass123"),
        first_name="Test", last_name="User",
        is_active=True, is_verified=True,
    )
    db_session.add(user)
    await db_session.flush()
    return user


@pytest.fixture
async def test_admin(db_session: AsyncSession) -> User:
    admin = User(
        email="admin@example.com",
        password_hash=hash_password("AdminPass123"),
        first_name="Admin", last_name="User",
        is_active=True, is_verified=True, is_superuser=True,
    )
    db_session.add(admin)
    await db_session.flush()
    return admin


@pytest.fixture
async def test_category(db_session: AsyncSession) -> Category:
    cat = Category(name="Electronics", slug="electronics", is_active=True)
    db_session.add(cat)
    await db_session.flush()
    return cat


@pytest.fixture
async def test_product(db_session: AsyncSession, test_category: Category) -> Product:
    product = Product(
        name="Test Product", slug="test-product",
        price=99.99, quantity=10, is_active=True,
        category_id=test_category.id,
    )
    db_session.add(product)
    await db_session.flush()
    return product


@pytest.fixture
def auth_headers(test_user: User) -> dict:
    token = create_access_token(str(test_user.id))
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_headers(test_admin: User) -> dict:
    token = create_access_token(str(test_admin.id))
    return {"Authorization": f"Bearer {token}"}
