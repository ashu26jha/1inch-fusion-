from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from common.db import get_db
from common.models import Order, Escrow, Secret
from common.schema import (
    OrderCreate,
    OrderResponse,
    EscrowResponse,
    SecretResponse,
    ResolverStatus,
)
from services.relayer_service import RelayerService

router = APIRouter(prefix="/resolver", tags=["resolver"])



@router.get("/orders/{order_id}", response_model=OrderResponse)
async def get_order(order_id: str, db: AsyncSession = Depends(get_db)):
    """Get order details"""
    order = await db.get(Order, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    return OrderResponse.from_orm(order)


@router.get("/orders", response_model=List[OrderResponse])
async def list_orders(
    status: str = None,
    limit: int = 100,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    """List orders with optional filtering"""
    query = select(Order)

    if status:
        query = query.where(Order.status == status)

    query = query.offset(offset).limit(limit)
    result = await db.execute(query)
    orders = result.scalars().all()

    return [OrderResponse.from_orm(order) for order in orders]


@router.get("/orders/{order_id}/status")
async def get_order_status(order_id: str):
    """Get detailed order status including escrows and secrets"""
    status = await resolver_service.get_order_status(order_id)
    if not status:
        raise HTTPException(status_code=404, detail="Order not found")

    return status


@router.get("/escrows/{escrow_id}", response_model=EscrowResponse)
async def get_escrow(escrow_id: str, db: AsyncSession = Depends(get_db)):
    """Get escrow details"""
    escrow = await db.get(Escrow, escrow_id)
    if not escrow:
        raise HTTPException(status_code=404, detail="Escrow not found")

    return EscrowResponse.from_orm(escrow)


@router.get("/escrows", response_model=List[EscrowResponse])
async def list_escrows(
    chain: str = None,
    status: str = None,
    limit: int = 100,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    """List escrows with optional filtering"""
    query = select(Escrow)

    if chain:
        query = query.where(Escrow.chain == chain)
    if status:
        query = query.where(Escrow.status == status)

    query = query.offset(offset).limit(limit)
    result = await db.execute(query)
    escrows = result.scalars().all()

    return [EscrowResponse.from_orm(escrow) for escrow in escrows]


@router.get("/secrets/{secret_id}", response_model=SecretResponse)
async def get_secret(secret_id: str, db: AsyncSession = Depends(get_db)):
    """Get secret details"""
    secret = await db.get(Secret, secret_id)
    if not secret:
        raise HTTPException(status_code=404, detail="Secret not found")

    return SecretResponse.from_orm(secret)

