from fastapi import APIRouter, HTTPException, Query, status

from app.database.deps import DbSession
from app.models.item import Item
from app.repositories.item_repository import ItemRepository
from app.schemas.item import ItemCreate, ItemPatch, ItemResponse, ItemUpdate

router = APIRouter(prefix="/items", tags=["items"])


def _get_repo(session: DbSession) -> ItemRepository:
    return ItemRepository(session)


async def _get_item_or_404(repo: ItemRepository, item_id: int) -> Item:
    item = await repo.get_by_id(item_id)
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Item with id={item_id} not found",
        )
    return item


@router.get("/", response_model=list[ItemResponse])
async def list_items(
    session: DbSession,
    skip: int = Query(0, ge=0, description="Records to skip"),
    limit: int = Query(20, ge=1, le=100, description="Max records to return"),
) -> list[Item]:
    repo = _get_repo(session)
    return await repo.get_all(skip=skip, limit=limit)


@router.get("/{item_id}", response_model=ItemResponse)
async def get_item(item_id: int, session: DbSession) -> Item:
    repo = _get_repo(session)
    return await _get_item_or_404(repo, item_id)


@router.post("/", response_model=ItemResponse, status_code=status.HTTP_201_CREATED)
async def create_item(body: ItemCreate, session: DbSession) -> Item:
    repo = _get_repo(session)
    return await repo.create(body)


@router.put("/{item_id}", response_model=ItemResponse)
async def update_item(item_id: int, body: ItemUpdate, session: DbSession) -> Item:
    repo = _get_repo(session)
    item = await _get_item_or_404(repo, item_id)
    return await repo.update(item, body)


@router.patch("/{item_id}", response_model=ItemResponse)
async def patch_item(item_id: int, body: ItemPatch, session: DbSession) -> Item:
    repo = _get_repo(session)
    item = await _get_item_or_404(repo, item_id)
    return await repo.patch(item, body)


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_item(item_id: int, session: DbSession) -> None:
    repo = _get_repo(session)
    item = await _get_item_or_404(repo, item_id)
    await repo.delete(item)
