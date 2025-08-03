from sqlalchemy import (
    Column,
    String,
    Integer,
    BigInteger,
    DateTime,
    Text,
    Boolean,
    Enum,
    ForeignKey,
    Index,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from enum import Enum as PyEnum
from .db import Base


class ChainType(PyEnum):
    ETHEREUM = "ethereum"
    POLYGON = "polygon"
    ARBITRUM = "arbitrum"
    NEAR = "near"


class EscrowStatus(PyEnum):
    # Source chain phases (A1-A5)
    A1_PENDING = "a1_pending"  # Order created, waiting for escrow deployment
    A2_FINALITY = "a2_finality"  # Escrow deployed, waiting for finality
    A3_WITHDRAWAL = "a3_withdrawal"  # Private withdrawal period
    A4_PUBLIC_WITHDRAWAL = "a4_public_withdrawal"  # Public withdrawal period
    A5_CANCELLATION = "a5_cancellation"  # Cancellation period

    # Destination chain phases (B1-B4)
    B1_PENDING = "b1_pending"  # Waiting for dst escrow deployment
    B2_DEPLOYED = "b2_deployed"  # Dst escrow deployed
    B3_WITHDRAWAL = "b3_withdrawal"  # Withdrawal period
    B4_CANCELLATION = "b4_cancellation"  # Cancellation period

    # Final states
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"


class OrderStatus(PyEnum):
    PENDING = "pending"
    PICKED_UP = "picked_up"
    ESCROW_CREATED = "escrow_created"
    DEPOSITED = "deposited"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"


class Order(Base):
    __tablename__ = "orders"

    id = Column(String, primary_key=True)
    order_hash = Column(String, unique=True, nullable=False, index=True)

    # Order details
    maker_address = Column(String, nullable=False, index=True)
    taker_address = Column(String, nullable=True)

    # Source chain
    src_chain = Column(Enum(ChainType), nullable=False)
    src_token = Column(String, nullable=False)
    src_amount = Column(BigInteger, nullable=False)

    # Destination chain
    dst_chain = Column(Enum(ChainType), nullable=False)
    dst_token = Column(String, nullable=False)
    dst_amount = Column(BigInteger, nullable=False)

    # Auction parameters
    start_rate = Column(BigInteger, nullable=False)
    min_amount = Column(BigInteger, nullable=False)
    curve_params = Column(Text, nullable=True)  # JSON encoded curve parameters

    # Order metadata
    salt = Column(BigInteger, nullable=False)
    maker_traits = Column(BigInteger, nullable=False)

    # Timestamps
    expiry = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=False
    )

    # Status
    status = Column(Enum(OrderStatus), default=OrderStatus.PENDING, nullable=False)

    # Relationships
    escrows = relationship("Escrow", back_populates="order")
    secrets = relationship("Secret", back_populates="order")

    __table_args__ = (
        Index("idx_orders_status_created", "status", "created_at"),
        Index("idx_orders_maker_status", "maker_address", "status"),
    )


class Escrow(Base):
    __tablename__ = "escrows"

    id = Column(String, primary_key=True)
    order_id = Column(String, ForeignKey("orders.id"), nullable=False)

    # Chain and deployment info
    chain = Column(Enum(ChainType), nullable=False)
    contract_address = Column(String, nullable=True, index=True)
    deployment_tx_hash = Column(String, nullable=True, index=True)
    deployment_block = Column(BigInteger, nullable=True)

    # Escrow parameters
    hashlock = Column(String, nullable=False)

    # Timelocks (stored as seconds from deployment)
    src_withdrawal = Column(Integer, nullable=False)
    src_public_withdrawal = Column(Integer, nullable=False)
    src_cancellation = Column(Integer, nullable=False)
    src_public_cancellation = Column(Integer, nullable=False)
    dst_withdrawal = Column(Integer, nullable=False)
    dst_public_withdrawal = Column(Integer, nullable=False)
    dst_cancellation = Column(Integer, nullable=False)

    # Safety deposit
    safety_deposit_amount = Column(BigInteger, nullable=False)

    # Status tracking
    status = Column(Enum(EscrowStatus), nullable=False)
    current_phase_start = Column(DateTime, nullable=True)
    finality_confirmed = Column(Boolean, default=False)

    # Transaction hashes for key operations
    withdrawal_tx_hash = Column(String, nullable=True)
    cancellation_tx_hash = Column(String, nullable=True)

    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relationships
    order = relationship("Order", back_populates="escrows")

    __table_args__ = (
        Index("idx_escrows_status_chain", "status", "chain"),
        Index("idx_escrows_contract_address", "contract_address"),
        Index("idx_escrows_deployment_block", "deployment_block"),
    )


class Secret(Base):
    __tablename__ = "secrets"

    id = Column(String, primary_key=True)
    order_id = Column(String, ForeignKey("orders.id"), nullable=False)

    # Secret data
    plain_secret = Column(String, nullable=True)  # Only set when we know the secret
    secret_hash = Column(String, nullable=False, index=True)

    # Merkle tree data for partial fills
    merkle_tree_index = Column(Integer, nullable=True)
    merkle_proof = Column(Text, nullable=True)  # JSON encoded proof

    # Usage tracking
    is_revealed = Column(Boolean, default=False)
    revealed_at = Column(DateTime, nullable=True)
    revealed_tx_hash = Column(String, nullable=True)

    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relationships
    order = relationship("Order", back_populates="secrets")

    __table_args__ = (
        Index("idx_secrets_hash", "secret_hash"),
        Index("idx_secrets_revealed", "is_revealed", "revealed_at"),
    )


class ResolverMetrics(Base):
    __tablename__ = "resolver_metrics"

    id = Column(String, primary_key=True)

    # Metrics data
    orders_processed = Column(Integer, default=0)
    successful_swaps = Column(Integer, default=0)
    failed_swaps = Column(Integer, default=0)
    total_volume_usd = Column(BigInteger, default=0)
    total_profit_usd = Column(BigInteger, default=0)

    # Performance metrics
    avg_processing_time_seconds = Column(Integer, default=0)
    uptime_percentage = Column(Integer, default=0)

    # Timestamps
    period_start = Column(DateTime, nullable=False)
    period_end = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=func.now(), nullable=False)
