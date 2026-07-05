from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.address import Address
from app.schemas.address import AddressCreate, AddressUpdate, AddressResponse

router = APIRouter()


@router.get("")
async def list_addresses(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(select(Address).where(Address.user_id == user.id))
    return [AddressResponse.model_validate(a) for a in result.scalars().all()]


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_address(
    data: AddressCreate,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    if data.is_default:
        await db.execute(
            __import__("sqlalchemy").update(Address).where(Address.user_id == user.id).values(is_default=False)
        )
    address = Address(user_id=user.id, **data.model_dump())
    db.add(address)
    await db.flush()
    return AddressResponse.model_validate(address)


@router.put("/{address_id}")
async def update_address(
    address_id: str, data: AddressUpdate,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(select(Address).where(Address.id == address_id, Address.user_id == user.id))
    address = result.scalar_one_or_none()
    if not address:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Address not found")
    if data.is_default:
        await db.execute(
            __import__("sqlalchemy").update(Address).where(Address.user_id == user.id).values(is_default=False)
        )
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(address, key, value)
    return AddressResponse.model_validate(address)


@router.delete("/{address_id}")
async def delete_address(
    address_id: str,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(select(Address).where(Address.id == address_id, Address.user_id == user.id))
    address = result.scalar_one_or_none()
    if not address:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Address not found")
    await db.delete(address)
    return {"success": True}


@router.put("/{address_id}/default")
async def set_default_address(
    address_id: str,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(select(Address).where(Address.id == address_id, Address.user_id == user.id))
    address = result.scalar_one_or_none()
    if not address:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Address not found")
    await db.execute(
        __import__("sqlalchemy").update(Address).where(Address.user_id == user.id).values(is_default=False)
    )
    address.is_default = True
    return AddressResponse.model_validate(address)
