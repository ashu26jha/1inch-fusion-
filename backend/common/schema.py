from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class ChainType(str, Enum):
    ETHEREUM = "ethereum"
    POLYGON = "polygon"
    ARBITRUM = "arbitrum"
    NEAR = "near"


class EscrowStatus(str, Enum):
    A1_PENDING = "a1_pending"
    A2_FINALITY = "a2_finality"
    A3_WITHDRAWAL = "a3_withdrawal"
    A4_PUBLIC_WITHDRAWAL = "a4_public_withdrawal"
    A5_CANCELLATION = "a5_cancellation"
    B1_PENDING = "b1_pending"
    B2_DEPLOYED = "b2_deployed"
    B3_WITHDRAWAL = "b3_withdrawal"
    B4_CANCELLATION = "b4_cancellation"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"


class OrderStatus(str, Enum):
    PENDING = "pending"
    PICKED_UP = "picked_up"
    ESCROW_CREATED = "escrow_created"
    DEPOSITED = "deposited"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"


class OrderCreate(BaseModel):
    order_hash: str
    maker_address: str
    taker_address: Optional[str] = None

    # Source chain
    src_chain: ChainType
    src_token: str
    src_amount: int

    # Destination chain
    dst_chain: ChainType
    dst_token: str
    dst_amount: int

    # Auction parameters
    start_rate: int
    min_amount: int
    curve_params: Optional[Dict[str, Any]] = None

    # Order metadata
    salt: int
    maker_traits: int
    expiry: Optional[datetime] = None


class OrderResponse(BaseModel):
    id: str
    order_hash: str
    maker_address: str
    taker_address: Optional[str]

    src_chain: ChainType
    src_token: str
    src_amount: int

    dst_chain: ChainType
    dst_token: str
    dst_amount: int

    start_rate: int
    min_amount: int
    curve_params: Optional[Dict[str, Any]]

    salt: int
    maker_traits: int
    expiry: Optional[datetime]

    status: OrderStatus
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class EscrowCreate(BaseModel):
    order_id: str
    chain: ChainType
    hashlock: str

    # Timelocks
    src_withdrawal: int
    src_public_withdrawal: int
    src_cancellation: int
    src_public_cancellation: int
    dst_withdrawal: int
    dst_public_withdrawal: int
    dst_cancellation: int

    safety_deposit_amount: int


class EscrowResponse(BaseModel):
    id: str
    order_id: str
    chain: ChainType
    contract_address: Optional[str]
    deployment_tx_hash: Optional[str]
    deployment_block: Optional[int]

    hashlock: str
    status: EscrowStatus
    finality_confirmed: bool

    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class SecretCreate(BaseModel):
    order_id: str
    secret_hash: str
    merkle_tree_index: Optional[int] = None
    merkle_proof: Optional[List[str]] = None


class SecretResponse(BaseModel):
    id: str
    order_id: str
    secret_hash: str
    merkle_tree_index: Optional[int]
    is_revealed: bool
    revealed_at: Optional[datetime]

    class Config:
        from_attributes = True


class ResolverStatus(BaseModel):
    orders_being_processed: int
    active_escrows: int
    total_volume_24h: int
    uptime_percentage: float
    current_gas_price: int
