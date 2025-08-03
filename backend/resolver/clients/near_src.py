from pathlib import Path
from common.utils import calculate_near_address
from relayer.services.secrets import generate_hashlock, generate_secure_secret
from resolver.services.near_service import NearService
import asyncio





RPC_URL = "https://rpc.testnet.pagoda.co"
TOKEN_ACCOUNT_ID = "usdi.testnet"

RESOLVER_WASM_PATH = Path(__file__).parent.parent.parent.parent / Path(
    "fusion-contracts/fusion-plus-near/target/near/resolver/resolver.wasm"
)
ESCROW_WASM_PATH = Path(__file__).parent.parent.parent.parent / Path(
    "fusion-contracts/fusion-plus-near/target/near/escrow/escrow.wasm"
)

# NEED TO CHANGE FOR EACH ORDER
MAKER_ACCOUNT_ID = "mahim-resolver-1-test.testnet"
RESOLVER_ACCOUNT_ID = "mahim-maker.testnet"
RESOLVER_PRIVATE_KEY = "ed25519:3XhfZZRCfKETjfFnsqpENFvugvGT8ru3tbNfybfBysk662fvjyRmERW6C42KJQcyqq6EZo5B5wsGVTrz5XuPxdLj"

# secret = "851d224862e96d064b95541ff5a8da9d122410c5c7502feac854a552d81bc837"
secret = generate_secure_secret()
hashlock = generate_hashlock(secret)
AMOUNT = 120

async def run_resolver_near_src(resolver_account_id, resolver_private_key, rpc_url, resolver_wasm_path, escrow_wasm_path, maker_account_id, hashlock, token_account_id, amount):
    near_service = NearService(
        account_id=resolver_account_id,
        private_key=resolver_private_key,
        rpc_url=rpc_url,
        resolver_wasm_path=resolver_wasm_path,
        escrow_wasm_path=escrow_wasm_path,
        maker_account_id=maker_account_id,
        hashlock=hashlock,
        token_account_id=token_account_id,
        amount=amount,
    )

    await near_service.deploy_contract()
    await near_service.update_contract_owner(resolver_account_id)
    await near_service.update_contract_code(resolver_account_id)
    await near_service.ensure_storage_deposit()
    await near_service.deploy_escrow_contract(resolver_account_id)
    escrow_contract_id = calculate_near_address(hashlock, resolver_account_id)
    await near_service.withdraw_funds_to_maker(escrow_contract_id, secret)


if __name__ == "__main__":
    asyncio.run(run_resolver_near_src(
        resolver_account_id=RESOLVER_ACCOUNT_ID,
        resolver_private_key=RESOLVER_PRIVATE_KEY,
        rpc_url=RPC_URL,
        resolver_wasm_path=RESOLVER_WASM_PATH,
        escrow_wasm_path=ESCROW_WASM_PATH,
        maker_account_id=MAKER_ACCOUNT_ID,
        hashlock=hashlock,
        token_account_id=TOKEN_ACCOUNT_ID,
        amount=AMOUNT

    ))