from web3 import Web3, AsyncWeb3
from typing import List, Dict, Any
import asyncio
import json
from eth_typing import Address
from eth_utils import to_checksum_address

# Ethereum configuration
ETH_CONTRACTS_TO_LISTEN = [
    {
        "address": "0x94a9D9AC8a22534E3FaCa9F4e7F2E2cf85d5e4C8",  # Example Escrow Factory
        "abi": [
            {
                "anonymous": False,
                "inputs": [
                    {
                        "indexed": True,
                        "name": "escrowAddress",
                        "type": "address"
                    },
                    {
                        "indexed": True,
                        "name": "maker",
                        "type": "address"
                    },
                    {
                        "indexed": True,
                        "name": "taker",
                        "type": "address"
                    },
                    {
                        "indexed": False,
                        "name": "hashlock",
                        "type": "bytes32"
                    }
                ],
                "name": "EscrowDeployed",
                "type": "event"
            },
            {
                "anonymous": False,
                "inputs": [
                    {
                        "indexed": True,
                        "name": "escrowAddress",
                        "type": "address"
                    },
                    {
                        "indexed": False,
                        "name": "amount",
                        "type": "uint256"
                    }
                ],
                "name": "EscrowFunded",
                "type": "event"
            },
            {
                "anonymous": False,
                "inputs": [
                    {
                        "indexed": True,
                        "name": "escrowAddress",
                        "type": "address"
                    },
                    {
                        "indexed": False,
                        "name": "secret",
                        "type": "bytes32"
                    }
                ],
                "name": "SecretRevealed",
                "type": "event"
            }
        ],
        "events": ["EscrowDeployed", "EscrowFunded", "SecretRevealed"]
    }
]

# List of Ethereum RPC endpoints (add your preferred nodes)
ETH_RPC_ENDPOINTS = [
    "https://eth-sepolia.g.alchemy.com/v2/JWUALFuSNpsSIgPHFuI-KU-o_jx9G60_",  # Replace with your Alchemy/Infura key
    # "wss://mainnet.infura.io/ws/v3/YOUR-API-KEY",       # Replace with your Infura key
]

from state_manager import StateManager, EscrowState

class EthereumListener:
    def __init__(self, state_manager: StateManager):
        self.current_endpoint_index = 0
        self.web3 = None
        self.event_filters = {}
        self.last_processed_block = None
        self.state_manager = state_manager

    async def init_web3(self):
        if self.web3 is None:
            endpoint = ETH_RPC_ENDPOINTS[self.current_endpoint_index]
            self.web3 = Web3(Web3.HTTPProvider(endpoint))
            print(f"Connected to Ethereum network: {self.web3.eth.chain_id}")

    def switch_endpoint(self):
        self.current_endpoint_index = (self.current_endpoint_index + 1) % len(ETH_RPC_ENDPOINTS)
        print(f"Switched to Ethereum endpoint: {ETH_RPC_ENDPOINTS[self.current_endpoint_index]}")
        self.web3 = None  # Force reconnection with new endpoint

    async def process_event(self, event: Dict[str, Any], contract_address: str, event_name: str):
        print("\n🎉 Ethereum Event Found!")
        print(f"Contract: {contract_address}")
        print(f"Event: {event_name}")
        print(f"Block Number: {event['blockNumber']}")
        print(f"Transaction Hash: {event['transactionHash'].hex()}")
        print("Event Data:", json.dumps(dict(event['args']), indent=2))
        print("-" * 50)

        # Handle different event types
        if event_name == "EscrowDeployed":
            escrow_address = event['args']['escrowAddress']
            maker = event['args']['maker']
            taker = event['args']['taker']
            hashlock = event['args']['hashlock'].hex()
            
            # Create or update swap in state manager
            swap_id = hashlock  # Using hashlock as swap ID
            self.state_manager.create_swap(swap_id, maker, taker)
            self.state_manager.register_escrow(swap_id, 'eth', escrow_address, hashlock)
            
        elif event_name == "EscrowFunded":
            escrow_address = event['args']['escrowAddress']
            # Find swap by escrow address and update state
            for swap_id, swap in self.state_manager.swaps.items():
                if swap.eth_escrow and swap.eth_escrow.escrow_address == escrow_address:
                    self.state_manager.update_escrow_state(swap_id, 'eth', EscrowState.FUNDED)
                    # Check if both escrows are funded
                    if self.state_manager.verify_escrow_states(swap_id):
                        print(f"🔄 Both escrows are funded for swap {swap_id}")
                    break
                    
        elif event_name == "SecretRevealed":
            escrow_address = event['args']['escrowAddress']
            secret = event['args']['secret'].hex()
            # Find swap by escrow address
            for swap_id, swap in self.state_manager.swaps.items():
                if swap.eth_escrow and swap.eth_escrow.escrow_address == escrow_address:
                    self.state_manager.update_escrow_state(swap_id, 'eth', EscrowState.SECRET_REVEALED)
                    print(f"🔑 Secret revealed for swap {swap_id}: {secret}")
                    break

    async def process_events(self):
        try:
            await self.init_web3()
            
            # Get the latest block number
            latest_block = self.web3.eth.block_number
            
            # If this is our first run, start from current block
            if self.last_processed_block is None:
                self.last_processed_block = latest_block
                print(f"👂 Starting to listen from Ethereum block {self.last_processed_block}")
                return

            # Process new blocks
            if latest_block > self.last_processed_block:
                print(f"\nChecking Ethereum blocks {self.last_processed_block + 1} to {latest_block}...")

                for contract_config in ETH_CONTRACTS_TO_LISTEN:
                    contract_address = to_checksum_address(contract_config["address"])
                    contract = self.web3.eth.contract(
                        address=contract_address,
                        abi=contract_config["abi"]
                    )

                    # Process each event type
                    for event_name in contract_config["events"]:
                        event_filter = contract.events[event_name].create_filter(
                            from_block=self.last_processed_block + 1,
                            to_block=latest_block
                        )
                        
                        events = event_filter.get_all_entries()
                        for event in events:
                            await self.process_event(event, contract_address, event_name)

                self.last_processed_block = latest_block

        except Exception as e:
            print(f"Error processing Ethereum events: {e}")
            self.switch_endpoint()
            await asyncio.sleep(2)  # Wait before retrying

    async def listen(self):
        print("Starting Ethereum event listener...")
        print("Monitoring contracts:")
        for contract in ETH_CONTRACTS_TO_LISTEN:
            print(f"- {contract['address']} (Events: {', '.join(contract['events'])})")

        while True:
            await self.process_events()
            await asyncio.sleep(1)  # Check for new blocks every second