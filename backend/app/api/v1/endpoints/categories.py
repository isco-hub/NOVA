from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.deps import get_current_admin_user
from app.models.product import Category
from app.schemas.product import CategoryCreate, CategoryUpdate, CategoryResponse

router = APIRouter()


@router.get("")
async def list_categories(db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(Category).where(Category.is_active == True).order_by(Category.sort_order))
    categories = result.scalars().all()

    def build_tree(parents, all_cats):
        tree = []
        for cat in parents:
            children = [c for c in all_cats if c.parent_id == cat.id]
            tree.append({
                **CategoryResponse.model_validate(cat).model_dump(),
                "children": build_tree(children, all_cats),
            })
        return tree

    root_cats = [c for c in categories if c.parent_id is None]
    return build_tree(root_cats, categories)


@router.get("/{slug}")
async def get_category(slug: str, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(Category).where(Category.slug == slug))
    category = result.scalar_one_or_none()
    if not category:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
    return CategoryResponse.model_validate(category)


@router.post("", dependencies=[Depends(get_current_admin_user)], status_code=status.HTTP_201_CREATED)
async def create_category(data: CategoryCreate, db: Annotated[AsyncSession, Depends(get_db)]):
    category = Category(**data.model_dump())
    db.add(category)
    await db.flush()
    return CategoryResponse.model_validate(category)


@router.put("/{category_id}", dependencies=[Depends(get_current_admin_user)])
async def update_category(category_id: str, data: CategoryUpdate, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(Category).where(Category.id == category_id))
    category = result.scalar_one_or_none()
    if not category:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(category, key, value)
    await db.flush()
    return CategoryResponse.model_validate(category)


@router.delete("/{category_id}", dependencies=[Depends(get_current_admin_user)])
async def delete_category(category_id: str, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(Category).where(Category.id == category_id))
    category = result.scalar_one_or_none()
    if not category:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
    await db.delete(category)
    return {"success": True, "message": "Category deleted"}
