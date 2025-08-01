use near_sdk::serde::Serialize;
use near_sdk::serde_json;
use near_sdk::{env, near, AccountId, Gas, NearToken, PanicOnDefault, Promise, PromiseError};
use shared_fusion_data::Immutables;

/// Gas attached to the initialization call of the dst escrow contract (50 Tgas).
const GAS_FOR_INIT: Gas = Gas::from_tgas(50);
/// Cost of 1 byte of storage on NEAR (≈0.01 Ⓝ per KB).
const NEAR_PER_STORAGE: NearToken = NearToken::from_yoctonear(10u128.pow(19));

#[near(contract_state)]
#[derive(PanicOnDefault)]
pub struct ResolverContract {
    owner: AccountId,
    code: Option<Vec<u8>>, // Stored escrow contract code
}

/// NEP-297 events for the resolver contract.
#[derive(Serialize)]
#[serde(crate = "near_sdk::serde", tag = "event", content = "data")]
#[serde(rename_all = "snake_case")]
pub enum ResolverEvent<'a> {
    DeployDst { dst_account_id: &'a AccountId },
    OwnerChanged { new_owner: &'a AccountId },
}

#[near]
impl ResolverContract {
    #[init]
    pub fn new(owner: AccountId) -> Self {
        assert!(!env::state_exists(), "ERR_ALREADY_INITIALIZED");
        Self { owner, code: None }
    }

    /// Updates the stored escrow contract code. Only owner can call.
    /// The new contract code should be passed as raw bytes in the transaction input.
    #[private]
    pub fn update_stored_contract(&mut self) {
        self.assert_owner();
        let bytes = env::input().expect("No input provided");
        self.code = Some(bytes);
        env::log_str("Escrow contract code updated successfully");
    }

    /// Deploys the stored escrow contract to `dst_account_id` and initializes it with
    /// the provided `immutables` data.
    ///
    /// * The caller must attach enough deposit to cover storage staking for the new account.
    ///   The entire attached deposit will be forwarded to the new account's balance.
    #[payable]
    pub fn deploy_dst(&mut self, dst_account_id: AccountId, immutables: Immutables) -> Promise {
        self.assert_owner();

        // Get the stored contract code
        let code = self
            .code
            .as_ref()
            .expect("No escrow contract stored. Call update_stored_contract first.");

        let attached: NearToken = env::attached_deposit();
        // Ensure the caller attached enough deposit to cover contract storage plus a small buffer.
        let contract_bytes = code.len() as u128;
        let contract_storage_cost = NEAR_PER_STORAGE.saturating_mul(contract_bytes);
        let minimum_needed = contract_storage_cost.saturating_add(NearToken::from_millinear(100)); // +0.1 Ⓝ safety buffer
        assert!(
            attached >= minimum_needed,
            "ERR_DEPOSIT_TOO_LOW: attach at least {minimum_needed} yoctoNEAR"
        );

        // Create the new account, deploy the contract code and call its `new` initializer.
        let promise = Promise::new(dst_account_id.clone())
            .create_account()
            .transfer(attached)
            .deploy_contract(code.clone())
            .function_call(
                "new".to_string(),
                near_sdk::serde_json::json!({ "immutables": immutables })
                    .to_string()
                    .into_bytes(),
                NearToken::from_yoctonear(0),
                GAS_FOR_INIT,
            )
            // Add callback to refund funds in case of failure.
            .then(Self::ext(env::current_account_id()).deploy_dst_callback(
                dst_account_id.clone(),
                env::predecessor_account_id(),
                attached,
            ));

        // Log event.
        let event = ResolverEvent::DeployDst {
            dst_account_id: &dst_account_id,
        };
        let event_json = serde_json::to_string(&event).unwrap();
        env::log_str(&format!("EVENT_JSON:{}", event_json));

        promise
    }

    // --- Callback ---
    #[private]
    pub fn deploy_dst_callback(
        &mut self,
        dst_account_id: AccountId,
        caller: AccountId,
        attached: NearToken,
        #[callback_result] create_deploy_result: Result<(), PromiseError>,
    ) -> bool {
        if create_deploy_result.is_ok() {
            env::log_str(&format!("Successfully deployed escrow to {dst_account_id}"));
            true
        } else {
            env::log_str(&format!(
                "Error deploying {dst_account_id}, refunding {} yoctoNEAR to {caller}",
                attached.as_yoctonear()
            ));
            Promise::new(caller).transfer(attached);
            false
        }
    }

    /// Transfers ownership to `new_owner`.
    pub fn change_owner(&mut self, new_owner: AccountId) {
        self.assert_owner();
        self.owner = new_owner.clone();
        let event = ResolverEvent::OwnerChanged {
            new_owner: &new_owner,
        };
        let event_json = serde_json::to_string(&event).unwrap();
        env::log_str(&format!("EVENT_JSON:{}", event_json));
    }

    // --- View methods ---

    pub fn get_owner(&self) -> AccountId {
        self.owner.clone()
    }

    // --- Internal helpers ---

    fn assert_owner(&self) {
        assert_eq!(env::predecessor_account_id(), self.owner, "ERR_NOT_OWNER");
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use near_sdk::test_utils::{accounts, VMContextBuilder};
    use near_sdk::testing_env;
    use near_sdk::NearToken as NT;
    use shared_fusion_data::Timelocks;

    fn get_context(predecessor: AccountId, deposit: u128) -> VMContextBuilder {
        let mut builder = VMContextBuilder::new();
        builder
            .current_account_id(accounts(0))
            .signer_account_id(predecessor.clone())
            .predecessor_account_id(predecessor)
            .attached_deposit(NT::from_yoctonear(deposit));
        builder
    }

    #[test]
    fn test_change_owner() {
        let mut resolver = ResolverContract::new(accounts(0));
        let context = get_context(accounts(0), 0);
        testing_env!(context.build());
        resolver.change_owner(accounts(1));
        assert_eq!(resolver.get_owner(), accounts(1));
    }

    #[test]
    #[should_panic(expected = "ERR_NOT_OWNER")]
    fn test_change_owner_not_owner() {
        let mut resolver = ResolverContract::new(accounts(0));
        let context = get_context(accounts(1), 0);
        testing_env!(context.build());
        resolver.change_owner(accounts(2));
    }

    #[test]
    fn test_deploy_dst_logs_event() {
        let mut resolver = ResolverContract::new(accounts(0));
        // Store some dummy contract code first
        resolver.code = Some(vec![1, 2, 3, 4]); // Simulate stored contract

        let mut context = get_context(accounts(0), 1_000_000_000_000_000_000_000_000);
        context.block_timestamp(0);
        testing_env!(context.build());

        let immutables = Immutables {
            order_hash: vec![0; 32],
            hashlock: vec![0; 32],
            maker: accounts(1).to_string(),
            taker: accounts(2).to_string(),
            token: accounts(3).to_string(),
            amount: 1000,
            safety_deposit: 1000,
            timelocks: Timelocks {
                src_chain_finality: 10,
                src_withdrawal: 20,
                src_cancellation: 30,
                src_public_withdrawal: 40,
                dst_chain_id: 137u128,
                dst_withdrawal: 50,
                dst_cancellation: 60,
                dst_public_withdrawal: 70,
            },
        };

        // The promise returned is not executed in unit tests, but we can ensure it is created.
        resolver.deploy_dst(accounts(4), immutables);
    }
}
