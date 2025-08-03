import base64
import os
import asyncio
from pathlib import Path


from py_near.account import Account
from py_near.constants import DEFAULT_ATTACHED_GAS


from common.utils import calculate_near_address, near_to_yocto
from relayer.services.secrets import generate_hashlock

os.environ["NEAR_ENV"] = "testnet"




class NearService:
    def __init__(self, account_id, private_key, rpc_url, resolver_wasm_path, escrow_wasm_path, maker_account_id, hashlock, token_account_id, amount):
        self.account_id = account_id
        self.private_key = private_key
        self.rpc_url = rpc_url
        self.resolver_wasm_path = resolver_wasm_path
        self.escrow_wasm_path = escrow_wasm_path
        self.maker_account_id = maker_account_id
        self.hashlock = hashlock
        self.token_account_id = token_account_id
        self.amount = amount
        self.acc = Account(account_id, private_key, rpc_addr=rpc_url)
        self.acc.startup()

    async def deploy_contract(self):
        print(self.acc.account_id)

        balance = await self.acc.get_balance()
        print(balance)

        wasm_bytes = self.resolver_wasm_path.read_bytes()

        tx_result = await self.acc.deploy_contract(wasm_bytes, nowait=False)
        print("Deployed! transaction hash:", tx_result.transaction.hash)


    async def update_contract_owner(self, contract_id):
        # create an Account object that signs with your key
        # args for `new(owner: String)` in your contract
        args = {"owner": self.account_id}

        # py-near expects gas in ⌊gasUnits⌋; DEFAULT_ATTACHED_GAS is 300 TGas by default
        gas = DEFAULT_ATTACHED_GAS  # ≈ 300 TGas :contentReference[oaicite:0]{index=0}
        deposit = 0  # 0 NEAR attached

        # call the init function:
        # function_call(contract_id, method_name, args, gas=..., amount=..., nowait=False)
        result = await self.acc.function_call(
            contract_id, "new", args, gas=gas, amount=deposit, nowait=False
        )

        print("Transaction Hash:", result.transaction.hash)
        print("Logs:", result.logs)


    async def update_contract_code(self, contract_id):
        # exactly what `base64 -i escrow_contract -o escrow.b64` does:
        # wasm_b64 = base64.b64encode(wasm_bytes).decode("utf-8")
        wasm_b64 = base64.b64encode(self.escrow_wasm_path.read_bytes()).decode("utf-8")
        update_args = {"data": wasm_b64}

        result = await self.acc.function_call(
            contract_id,
            "update_stored_contract",
            update_args,
            gas=DEFAULT_ATTACHED_GAS,
            amount=0,
            nowait=False,
        )

        print("Transaction Hash:", result.transaction.hash)
        print("Logs:", result.logs)


    async def create_storage_deposit(self, account_to_create):
        storage_deposit_args = {"account_id": account_to_create, "registration_only": True}
        deposit = near_to_yocto("1")

        result = await self.acc.function_call(
            self.token_account_id,
            "storage_deposit",
            storage_deposit_args,
            gas=DEFAULT_ATTACHED_GAS,
            amount=deposit,
            nowait=False,
        )

        print("Transaction Hash:", result.transaction.hash)
        print("Logs:", result.logs)


    async def ensure_storage_deposit(self):
        dst_account_id = calculate_near_address(self.hashlock, self.account_id)
        await self.create_storage_deposit(dst_account_id)
        await self.create_storage_deposit(self.account_id)
        await self.create_storage_deposit(self.maker_account_id)


    async def deploy_escrow_contract(
        self, contract_id
    ):
        # 2.5 NEAR → yoctoⓃ
        deposit = near_to_yocto("2.5")
        byte_array = list(bytes.fromhex(self.hashlock))
        timelocks = {
            "dst_chain_id": 398,
            "dst_withdrawal": 50,
            "src_withdrawal": 20,
            "dst_cancellation": 60,
            "src_cancellation": 30,
            "src_chain_finality": 10,
            "dst_public_withdrawal": 70,
            "src_public_withdrawal": 40,
            "src_public_cancellation": 50,
        }
        deploy_dst_args = {
            "immutables": {
                "maker": self.maker_account_id,
                "taker": self.account_id,
                "token": self.token_account_id,
                "amount": self.amount,
                "hashlock": byte_array,
                "timelocks": timelocks,
                "order_hash": [
                    0,
                    0,
                    0,
                    0,
                    0,
                    0,
                    0,
                    0,
                    0,
                    0,
                    0,
                    0,
                    0,
                    0,
                    0,
                    0,
                    0,
                    0,
                    0,
                    0,
                    0,
                    0,
                    0,
                    0,
                    0,
                    0,
                    0,
                    0,
                    0,
                    0,
                    0,
                    0,
                ],
                "safety_deposit": 9223372036854775807,
            }
        }
        result = await self.acc.function_call(
            contract_id,
            "deploy_dst",
            deploy_dst_args,
            gas=DEFAULT_ATTACHED_GAS,
            amount=deposit,
            nowait=False,
        )
        print("TX Hash:", result.transaction.hash)
        print("Logs:", result.logs)


    async def withdraw_funds_to_maker(self, contract_id, secret):
        secret_bytes = bytes.fromhex(secret)
        secret_b64 = base64.b64encode(secret_bytes).decode("utf-8")
        withdraw_args = {
            "secret": secret_b64,
        }
        result = await self.acc.function_call(
            contract_id,
            "withdraw",
            withdraw_args,
            gas=DEFAULT_ATTACHED_GAS,
            amount=0,
            nowait=False,
        )
        print("TX Hash:", result.transaction.hash)
        print("Logs:", result.logs)
