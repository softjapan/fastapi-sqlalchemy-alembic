import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.database.deps import get_db
from app.main import app
from app.models import Base

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture
async def test_session():
    test_engine = create_async_engine(TEST_DATABASE_URL)
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(test_engine, expire_on_commit=False)
    async with session_factory() as session:
        yield session

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await test_engine.dispose()


@pytest.fixture
async def client(test_session: AsyncSession):
    async def override_get_db():
        try:
            yield test_session
            await test_session.commit()
        except Exception:
            await test_session.rollback()
            raise

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac
    app.dependency_overrides.clear()


async def test_create_item(client: AsyncClient):
    response = await client.post(
        "/api/v1/items/",
        json={"name": "Widget", "description": "A useful widget", "price": "9.99"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Widget"
    assert data["price"] == "9.99"
    assert data["id"] == 1
    assert "created_at" in data
    assert "updated_at" in data


async def test_list_items_empty(client: AsyncClient):
    response = await client.get("/api/v1/items/")
    assert response.status_code == 200
    assert response.json() == []


async def test_list_items(client: AsyncClient):
    await client.post("/api/v1/items/", json={"name": "A", "price": "1.00"})
    await client.post("/api/v1/items/", json={"name": "B", "price": "2.00"})
    response = await client.get("/api/v1/items/")
    assert response.status_code == 200
    assert len(response.json()) == 2


async def test_get_item(client: AsyncClient):
    await client.post("/api/v1/items/", json={"name": "Widget", "price": "9.99"})
    response = await client.get("/api/v1/items/1")
    assert response.status_code == 200
    assert response.json()["name"] == "Widget"


async def test_get_item_not_found(client: AsyncClient):
    response = await client.get("/api/v1/items/999")
    assert response.status_code == 404


async def test_update_item(client: AsyncClient):
    await client.post("/api/v1/items/", json={"name": "Widget", "price": "9.99"})
    response = await client.put(
        "/api/v1/items/1",
        json={"name": "Widget Pro", "description": "Upgraded", "price": "19.99"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Widget Pro"
    assert data["price"] == "19.99"


async def test_patch_item_price_only(client: AsyncClient):
    await client.post("/api/v1/items/", json={"name": "Widget", "price": "9.99"})
    response = await client.patch("/api/v1/items/1", json={"price": "14.99"})
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Widget"
    assert data["price"] == "14.99"


async def test_delete_item(client: AsyncClient):
    await client.post("/api/v1/items/", json={"name": "Widget", "price": "9.99"})
    response = await client.delete("/api/v1/items/1")
    assert response.status_code == 204

    response = await client.get("/api/v1/items/1")
    assert response.status_code == 404


async def test_create_item_invalid_price(client: AsyncClient):
    response = await client.post("/api/v1/items/", json={"name": "Widget", "price": "-1"})
    assert response.status_code == 422


async def test_create_item_missing_name(client: AsyncClient):
    response = await client.post("/api/v1/items/", json={"price": "9.99"})
    assert response.status_code == 422
