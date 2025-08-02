import asyncio
import json
from typing import List, Dict, Any, Optional, Union
from dataclasses import dataclass
import aiohttp
import time

# The account IDs of the contracts you want to listen to
NEAR_CONTRACTS_TO_LISTEN = [
    "hello-world.anuj-test.testnet",  # Example resolver contract
    # Add more contract IDs here
]

# List of RPC endpoints to try (using only the most reliable ones)
NEAR_RPC_ENDPOINTS = [
    "https://test.rpc.fastnear.com",      # FASTNEAR - public endpoint
    "https://near-testnet.drpc.org",      # dRPC - public endpoint
    "https://rpc.web4.testnet.page/account/testnet",  # fast-near web4
    "https://neart.lava.build:443"        # Lava Network - public endpoint
]

@dataclass
class ChunkHeader:
    chunk_hash: str
    tx_root: str

@dataclass
class BlockHeader:
    height: int
    hash: str

@dataclass
class Block:
    chunks: List[ChunkHeader]
    header: BlockHeader

@dataclass
class Transaction:
    hash: str
    receiver_id: str

@dataclass
class Receipt:
    receipt_id: str
    receiver_id: str

from state_manager import StateManager, EscrowState

class NearListener:
    def __init__(self, state_manager: StateManager):
        self.current_endpoint_index = 0
        self.session: Optional[aiohttp.ClientSession] = None
        self.last_block_height = -1
        self.consecutive_empty_blocks = 0
        self.state_manager = state_manager

    async def init_session(self):
        if self.session is None:
            self.session = aiohttp.ClientSession()

    async def close(self):
        if self.session:
            await self.session.close()
            self.session = None

    def get_current_endpoint(self) -> str:
        return NEAR_RPC_ENDPOINTS[self.current_endpoint_index]

    def switch_endpoint(self):
        self.current_endpoint_index = (self.current_endpoint_index + 1) % len(NEAR_RPC_ENDPOINTS)
        print(f"Switched to NEAR endpoint: {self.get_current_endpoint()}")

    async def json_rpc(self, method: str, params: Dict[str, Any]) -> Any:
        await self.init_session()
        
        headers = {"Content-Type": "application/json"}
        data = {
            "jsonrpc": "2.0",
            "id": str(int(time.time() * 1000)),
            "method": method,
            "params": params
        }

        async with self.session.post(self.get_current_endpoint(), json=data, headers=headers) as response:
            if response.status == 429:  # Too Many Requests
                self.switch_endpoint()
                raise Exception("TooManyRequestsError")
            
            result = await response.json()
            if "error" in result:
                if "UNKNOWN_BLOCK" in str(result["error"]):
                    raise Exception("UNKNOWN_BLOCK")
                raise Exception(f"RPC Error: {result['error']}")
            
            return result["result"]

    async def get_status(self) -> Dict[str, Any]:
        return await self.json_rpc("status", [None])

    async def get_block(self, block_id: Union[int, str]) -> Block:
        result = await self.json_rpc("block", {"block_id": block_id})
        return Block(
            chunks=[ChunkHeader(chunk["chunk_hash"], chunk["tx_root"]) for chunk in result["chunks"]],
            header=BlockHeader(result["header"]["height"], result["header"]["hash"])
        )

    async def get_chunk(self, chunk_hash: str) -> Dict[str, Any]:
        return await self.json_rpc("chunk", [chunk_hash])

    async def get_tx_status(self, tx_hash: str, contract_id: str) -> Dict[str, Any]:
        return await self.json_rpc("tx", [tx_hash, contract_id])

    async def process_events(self):
        try:
            # Get current block height and finalized height
            status = await self.get_status()
            latest_block_height = status["sync_info"]["latest_block_height"]
            
            latest_block = await self.get_block(status["sync_info"]["latest_block_hash"])
            finalized_block_height = latest_block.header.height - 10  # Stay well behind

            # If this is our first run, start from 10 blocks before current block
            if self.last_block_height == -1:
                self.last_block_height = finalized_block_height - 10
                print(f"👂 Starting to listen from NEAR block {self.last_block_height}")
                print(f"Latest block height: {latest_block_height}, Processing up to: {finalized_block_height}")
                return

            # Process any new blocks up to finalized height
            if finalized_block_height > self.last_block_height:
                print(f"\nChecking NEAR blocks {self.last_block_height + 1} to {finalized_block_height}...")

                # Process blocks sequentially
                for height in range(self.last_block_height + 1, finalized_block_height + 1):
                    try:
                        block = await self.get_block(height)
                        found_events = False

                        for chunk in block.chunks:
                            if chunk.tx_root == '11111111111111111111111111111111':
                                continue

                            chunk_details = await self.get_chunk(chunk.chunk_hash)
                            all_items = []

                            transactions = chunk_details.get("transactions", [])
                            direct_txs = [
                                tx for tx in transactions
                                if tx["receiver_id"] in NEAR_CONTRACTS_TO_LISTEN
                            ]
                            all_items.extend(direct_txs)

                            receipts = chunk_details.get("receipts", [])
                            contract_receipts = [
                                receipt for receipt in receipts
                                if receipt["receiver_id"] in NEAR_CONTRACTS_TO_LISTEN
                            ]
                            all_items.extend(contract_receipts)

                            for item in all_items:
                                try:
                                    tx_id = item.get("hash", item.get("receipt_id"))
                                    contract_id = item["receiver_id"]
                                    tx_status = await self.get_tx_status(tx_id, contract_id)
                                    await asyncio.sleep(0.1)

                                    all_logs = []
                                    all_logs.extend(tx_status["transaction_outcome"]["outcome"]["logs"])
                                    for outcome in tx_status["receipts_outcome"]:
                                        all_logs.extend(outcome["outcome"]["logs"])

                                    for log in all_logs:
                                        if log.startswith("EVENT_JSON:"):
                                            try:
                                                event_data = json.loads(log[11:])
                                                found_events = True
                                                print("\n🎉 NEAR Event Found!")
                                                print(f"Contract: {contract_id}")
                                                print(f"Block Height: {height}")
                                                print(f"Transaction/Receipt ID: {tx_id}")
                                                print("Event Data:", json.dumps(event_data, indent=2))
                                                print("-" * 50)

                                                # Handle different event types
                                                event_type = event_data.get("event")
                                                if event_type == "dst_escrow_created":
                                                    escrow_address = event_data["data"]["escrow"]
                                                    hashlock = event_data["data"]["hashlock"]
                                                    taker = event_data["data"]["taker"]
                                                    
                                                    # Create or update swap in state manager
                                                    swap_id = hashlock  # Using hashlock as swap ID
                                                    self.state_manager.register_escrow(swap_id, 'near', escrow_address, hashlock)
                                                    
                                                elif event_type == "escrow_funded":
                                                    escrow_address = event_data["data"]["escrow"]
                                                    # Find swap by escrow address and update state
                                                    for swap_id, swap in self.state_manager.swaps.items():
                                                        if swap.near_escrow and swap.near_escrow.escrow_address == escrow_address:
                                                            self.state_manager.update_escrow_state(swap_id, 'near', EscrowState.FUNDED)
                                                            # Check if both escrows are funded
                                                            if self.state_manager.verify_escrow_states(swap_id):
                                                                print(f"🔄 Both escrows are funded for swap {swap_id}")
                                                            break
                                                            
                                                elif event_type == "secret_revealed":
                                                    escrow_address = event_data["data"]["escrow"]
                                                    secret = event_data["data"]["secret"]
                                                    # Find swap by escrow address
                                                    for swap_id, swap in self.state_manager.swaps.items():
                                                        if swap.near_escrow and swap.near_escrow.escrow_address == escrow_address:
                                                            self.state_manager.update_escrow_state(swap_id, 'near', EscrowState.SECRET_REVEALED)
                                                            print(f"🔑 Secret revealed for swap {swap_id}: {secret}")
                                                            break
                                            except json.JSONDecodeError:
                                                print("Failed to parse event log:", log)

                                except Exception as e:
                                    if "TooManyRequestsError" in str(e):
                                        self.switch_endpoint()
                                        await asyncio.sleep(1)
                                        raise
                                    print(f"Error processing interaction: {e}")

                        # if not found_events:
                        #     self.consecutive_empty_blocks += 1
                        #     if self.consecutive_empty_blocks % 10 == 0:
                        #         print(f"No events found in last {self.consecutive_empty_blocks} NEAR blocks...")
                        # else:
                        #     self.consecutive_empty_blocks = 0

                    except Exception as e:
                        if "TooManyRequestsError" in str(e):
                            self.switch_endpoint()
                            await asyncio.sleep(1)
                            continue
                        if "UNKNOWN_BLOCK" in str(e):
                            print(f"Block {height} not finalized yet, waiting...")
                            self.last_block_height = height - 10
                            break

                        print(f"Error processing block {height}: {e}")

                    await asyncio.sleep(0.1)

                self.last_block_height = finalized_block_height

        except Exception as e:
            print(f"Error processing NEAR events: {e}")
            self.switch_endpoint()
            await asyncio.sleep(2)

    async def listen(self):
        print("Starting NEAR event listener...")
        print("Monitoring contracts:")
        for contract in NEAR_CONTRACTS_TO_LISTEN:
            print(f"- {contract}")

        while True:
            await self.process_events()
            await asyncio.sleep(1)