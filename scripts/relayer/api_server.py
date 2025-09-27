from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
import uvicorn
from typing import Optional
import hashlib
from state_manager import StateManager, EscrowState
import aiohttp
import json

app = FastAPI(title="1inch Fusion+ Relayer API")

class SecretSubmission(BaseModel):
    swap_id: str
    secret: str
    maker_signature: str  # Signature to verify maker's authority

class SecretRequest(BaseModel):
    swap_id: str
    resolver_signature: str  # Signature to verify resolver's authority

# State manager is imported from state_manager.py

class RelayerAPI:
    def __init__(self, state_manager: StateManager):
        self.state_manager = state_manager
        self.temp_storage = {}  # Very temporary storage during verification

    async def verify_maker_signature(self, swap_id: str, signature: str) -> bool:
        # TODO: Implement proper signature verification
        return True  # Placeholder

    async def verify_resolver_signature(self, swap_id: str, signature: str) -> bool:
        # TODO: Implement proper signature verification
        return True  # Placeholder

    async def notify_resolver(self, chain: str, swap_id: str, secret: str):
        """Notify resolver about the secret"""
        async with aiohttp.ClientSession() as session:
            try:
                endpoint = self.state_manager.resolver_endpoints[chain]
                payload = {
                    "swap_id": swap_id,
                    "secret": secret
                }
                async with session.post(f"{endpoint}/submit_secret", json=payload) as response:
                    if response.status != 200:
                        raise HTTPException(status_code=500, detail=f"Failed to notify {chain} resolver")
            except Exception as e:
                print(f"Error notifying {chain} resolver: {e}")
                raise HTTPException(status_code=500, detail=str(e))

# Global objects will be initialized when starting the server
app = FastAPI()
api = None  # Will be initialized with state_manager

def init_api(state_manager: StateManager):
    global api
    api = RelayerAPI(state_manager)

@app.post("/submit_secret")
async def submit_secret(
    submission: SecretSubmission,
    background_tasks: BackgroundTasks
):
    """
    Endpoint for makers to submit their secret after escrows are funded
    """
    if api is None:
        raise HTTPException(status_code=500, detail="API not initialized")

    try:
        # Verify maker's signature
        if not await api.verify_maker_signature(submission.swap_id, submission.maker_signature):
            raise HTTPException(status_code=403, detail="Invalid maker signature")

        # Verify escrow states
        swap = api.state_manager.get_swap_details(submission.swap_id)
        if not swap:
            # Create a new swap if it doesn't exist
            swap = api.state_manager.create_swap(submission.swap_id)

        if not api.state_manager.verify_escrow_states(submission.swap_id):
            print("Warning: Escrows not ready, but proceeding with secret storage")

        # Verify hashlock matches if escrows exist
        if swap.eth_escrow or swap.near_escrow:
            secret_hash = hashlib.sha256(submission.secret.encode()).hexdigest()
            if not api.state_manager.verify_hashlock(submission.swap_id, secret_hash):
                raise HTTPException(status_code=400, detail="Invalid secret")

        # Temporarily store secret
        api.state_manager.store_secret_temporarily(submission.swap_id, submission.secret)

        # Notify resolvers in background
        background_tasks.add_task(api.notify_resolver, 'eth', submission.swap_id, submission.secret)
        background_tasks.add_task(api.notify_resolver, 'near', submission.swap_id, submission.secret)

        return {"status": "success", "message": "Secret submitted and being processed"}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/request_secret")
async def request_secret(request: SecretRequest):
    """
    Endpoint for resolvers to request the secret
    """
    if api is None:
        raise HTTPException(status_code=500, detail="API not initialized")

    try:
        # Verify resolver's signature
        if not await api.verify_resolver_signature(request.swap_id, request.resolver_signature):
            raise HTTPException(status_code=403, detail="Invalid resolver signature")

        # Get swap details
        swap = api.state_manager.get_swap_details(request.swap_id)
        if not swap:
            raise HTTPException(status_code=404, detail="Swap not found")

        # Check if secret is available
        secret = swap.secret
        if not secret:
            raise HTTPException(status_code=404, detail="Secret not available")

        # Clear secret after sending
        api.state_manager.clear_secret(request.swap_id)

        return {"secret": secret}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/swap_state/{swap_id}")
async def get_swap_state(swap_id: str):
    """
    Get the current state of a swap
    """
    if api is None:
        raise HTTPException(status_code=500, detail="API not initialized")

    swap = api.state_manager.get_swap_details(swap_id)
    if not swap:
        raise HTTPException(status_code=404, detail="Swap not found")

    return {
        "swap_id": swap_id,
        "eth_escrow": {
            "address": swap.eth_escrow.escrow_address if swap.eth_escrow else None,
            "state": swap.eth_escrow.state.value if swap.eth_escrow else None
        },
        "near_escrow": {
            "address": swap.near_escrow.escrow_address if swap.near_escrow else None,
            "state": swap.near_escrow.state.value if swap.near_escrow else None
        },
        "secret_available": swap.secret is not None
    }

def start_api_server(state_manager: StateManager):
    init_api(state_manager)
    uvicorn.run(app, host="0.0.0.0", port=8000)