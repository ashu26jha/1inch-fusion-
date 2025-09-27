from dataclasses import dataclass
from enum import Enum
from typing import Dict, Optional
import time

class EscrowState(Enum):
    PENDING = "pending"
    DEPLOYED = "deployed"
    FUNDED = "funded"
    SECRET_REVEALED = "secret_revealed"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

@dataclass
class ChainEscrow:
    escrow_address: str
    hashlock: str
    state: EscrowState
    deployment_time: float
    funding_time: Optional[float] = None
    secret_reveal_time: Optional[float] = None
    completion_time: Optional[float] = None

@dataclass
class CrossChainSwap:
    swap_id: str  # Unique identifier (can be order hash)
    eth_escrow: Optional[ChainEscrow] = None
    near_escrow: Optional[ChainEscrow] = None
    secret: Optional[str] = None  # Temporarily stored only after verification
    maker_address: Optional[str] = None
    taker_address: Optional[str] = None

class StateManager:
    def __init__(self):
        self.swaps: Dict[str, CrossChainSwap] = {}
        self.temp_secrets = {}  # Temporary in-memory storage
        self.resolver_endpoints = {
            'eth': 'http://localhost:8545',  # Example Ethereum resolver endpoint
            'near': 'http://localhost:3000'  # Example NEAR resolver endpoint
        }
        
    def create_swap(self, swap_id: str, maker: str = None, taker: str = None) -> CrossChainSwap:
        if swap_id in self.swaps:
            return self.swaps[swap_id]
        
        swap = CrossChainSwap(
            swap_id=swap_id,
            maker_address=maker,
            taker_address=taker
        )
        self.swaps[swap_id] = swap
        return swap

    def get_swap_details(self, swap_id: str) -> Optional[CrossChainSwap]:
        """Get details of a specific swap"""
        return self.swaps.get(swap_id)

    def register_escrow(self, swap_id: str, chain_type: str, escrow_address: str, hashlock: str):
        if swap_id not in self.swaps:
            self.swaps[swap_id] = CrossChainSwap(swap_id=swap_id)
        
        escrow = ChainEscrow(
            escrow_address=escrow_address,
            hashlock=hashlock,
            state=EscrowState.DEPLOYED,
            deployment_time=time.time()
        )
        
        if chain_type.lower() == 'eth':
            self.swaps[swap_id].eth_escrow = escrow
        elif chain_type.lower() == 'near':
            self.swaps[swap_id].near_escrow = escrow

    def update_escrow_state(self, swap_id: str, chain_type: str, new_state: EscrowState):
        swap = self.swaps.get(swap_id)
        if not swap:
            return
        
        escrow = swap.eth_escrow if chain_type.lower() == 'eth' else swap.near_escrow
        if escrow:
            escrow.state = new_state
            
            if new_state == EscrowState.FUNDED:
                escrow.funding_time = time.time()
            elif new_state == EscrowState.SECRET_REVEALED:
                escrow.secret_reveal_time = time.time()
            elif new_state == EscrowState.COMPLETED:
                escrow.completion_time = time.time()

    def store_secret_temporarily(self, swap_id: str, secret: str):
        """Temporarily store the secret after verification"""
        if swap_id in self.swaps:
            self.swaps[swap_id].secret = secret

    def clear_secret(self, swap_id: str):
        """Clear the secret after it's been distributed"""
        if swap_id in self.swaps and self.swaps[swap_id].secret:
            self.swaps[swap_id].secret = None

    def verify_escrow_states(self, swap_id: str) -> bool:
        """Verify that both escrows are properly funded and ready"""
        swap = self.swaps.get(swap_id)
        if not swap:
            return False
            
        return (
            swap.eth_escrow 
            and swap.near_escrow 
            and swap.eth_escrow.state == EscrowState.FUNDED
            and swap.near_escrow.state == EscrowState.FUNDED
            and swap.eth_escrow.hashlock == swap.near_escrow.hashlock
        )

    def get_swap_details(self, swap_id: str) -> Optional[CrossChainSwap]:
        return self.swaps.get(swap_id)

    def verify_hashlock(self, swap_id: str, hashlock: str) -> bool:
        """Verify that a hashlock matches both escrows"""
        swap = self.swaps.get(swap_id)
        if not swap:
            return False
            
        return (
            swap.eth_escrow 
            and swap.near_escrow 
            and swap.eth_escrow.hashlock == hashlock
            and swap.near_escrow.hashlock == hashlock
        )