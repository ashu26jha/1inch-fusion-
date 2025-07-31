// Find all our documentation at https://docs.near.org
use borsh::BorshSchema;
use near_sdk::borsh::{self, BorshDeserialize, BorshSerialize};
use near_sdk::json_types::Base64VecU8;
use near_sdk::serde::{Deserialize, Serialize};
use near_sdk::PanicOnDefault;
use schemars::JsonSchema;

// Based on TimelocksLib.sol
#[derive(
    BorshDeserialize, BorshSerialize, BorshSchema, Serialize, Deserialize, JsonSchema, Clone,
)]
#[serde(crate = "near_sdk::serde")]
pub struct Timelocks {
    pub src_chain_finality: u32,
    pub src_withdrawal: u32,
    pub src_cancellation: u32,
    pub src_public_withdrawal: u32,
    pub dst_chain_id: u128,
    pub dst_withdrawal: u32,
    pub dst_cancellation: u32,
    pub dst_public_withdrawal: u32,
}

// Based on IBaseEscrow.sol Immutables
#[derive(
    BorshDeserialize, BorshSerialize, BorshSchema, Serialize, Deserialize, JsonSchema, Clone,
)]
#[serde(crate = "near_sdk::serde")]
pub struct Immutables {
    pub order_hash: Vec<u8>,
    pub hashlock: Vec<u8>,
    pub maker: String,
    pub taker: String,
    pub token: String,
    pub amount: u128,
    pub safety_deposit: u128,
    pub timelocks: Timelocks,
}

#[cfg_attr(not(feature = "skip_main"), near(contract_state))]
#[cfg_attr(feature = "skip_main", allow(dead_code))]
#[derive(PanicOnDefault)]
pub struct Contract {
    immutables: Immutables,
    is_withdrawn: bool,
    is_cancelled: bool,
}

/// NEP-297 Events
#[derive(Serialize)]
#[serde(crate = "near_sdk::serde", tag = "event", content = "data")]
#[serde(rename_all = "snake_case")]
pub enum Event<'a> {
    Withdrawal { secret: &'a Base64VecU8 },
    EscrowCancelled,
}

#[cfg(not(feature = "skip_main"))]
#[near]
impl Contract {
    #[init]
    pub fn new(immutables: Immutables) -> Self {
        Self {
            immutables,
            is_withdrawn: false,
            is_cancelled: false,
        }
    }

    pub fn withdraw(&mut self, secret: Base64VecU8) {
        self.assert_not_withdrawn();
        self.assert_not_cancelled();
        self.assert_taker();

        let current_timestamp_sec = (env::block_timestamp() / 1_000_000_000) as u32;
        assert!(
            current_timestamp_sec >= self.immutables.timelocks.dst_withdrawal,
            "ERR_WITHDRAWAL_PERIOD_NOT_STARTED"
        );
        assert!(
            current_timestamp_sec < self.immutables.timelocks.dst_cancellation,
            "ERR_WITHDRAWAL_PERIOD_ENDED"
        );

        let hashed_secret = env::sha256(&secret.0);
        assert_eq!(
            self.immutables.hashlock.as_slice(),
            hashed_secret.as_slice(),
            "ERR_INVALID_SECRET"
        );

        let amount = NearToken::from_yoctonear(self.immutables.safety_deposit);
        Promise::new(env::predecessor_account_id()).transfer(amount);

        log!(
            "Intended FT transfer: {} of token {} to {}",
            self.immutables.amount,
            self.immutables.token,
            self.immutables.maker
        );

        self.is_withdrawn = true;

        let event_json = serde_json::to_string(&Event::Withdrawal { secret: &secret }).unwrap();
        log!("EVENT_JSON:{}", event_json);
    }

    pub fn cancel(&mut self) {
        self.assert_not_withdrawn();
        self.assert_not_cancelled();
        self.assert_taker();

        let current_timestamp_sec = (env::block_timestamp() / 1_000_000_000) as u32;
        assert!(
            current_timestamp_sec >= self.immutables.timelocks.dst_cancellation,
            "ERR_CANCELLATION_PERIOD_NOT_STARTED"
        );

        let amount = NearToken::from_yoctonear(self.immutables.safety_deposit);
        Promise::new(env::predecessor_account_id()).transfer(amount);

        log!(
            "Intended FT transfer (cancel): {} of token {} to {}",
            self.immutables.amount,
            self.immutables.token,
            self.immutables.taker
        );

        self.is_cancelled = true;
        let event_json = serde_json::to_string(&Event::EscrowCancelled).unwrap();
        log!("EVENT_JSON:{}", event_json);
    }

    // --- View methods ---

    pub fn get_immutables(&self) -> &Immutables {
        &self.immutables
    }

    pub fn is_withdrawn(&self) -> bool {
        self.is_withdrawn
    }

    pub fn is_cancelled(&self) -> bool {
        self.is_cancelled
    }

    // --- Private helpers ---

    fn assert_not_withdrawn(&self) {
        assert!(!self.is_withdrawn, "ERR_ALREADY_WITHDRAWN");
    }

    fn assert_not_cancelled(&self) {
        assert!(!self.is_cancelled, "ERR_ALREADY_CANCELLED");
    }

    fn assert_taker(&self) {
        assert_eq!(
            env::predecessor_account_id(),
            self.immutables.taker,
            "ERR_ONLY_TAKER"
        );
    }
}

#[cfg(all(test, not(feature = "skip_main")))]
mod tests {
    use super::*;
    use near_sdk::test_utils::{accounts, VMContextBuilder};
    use near_sdk::{testing_env, AccountId};
    use std::convert::TryInto;

    const MOCK_AMOUNT: u128 = 1_000_000_000_000_000_000_000_000;
    const MOCK_SAFETY_DEPOSIT: u128 = 1_000_000_000_000_000_000_000_000;

    fn get_context(predecessor_account_id: AccountId, block_timestamp: u64) -> VMContextBuilder {
        let mut builder = VMContextBuilder::new();
        builder
            .current_account_id(accounts(0))
            .signer_account_id(predecessor_account_id.clone())
            .predecessor_account_id(predecessor_account_id)
            .block_timestamp(block_timestamp);
        builder
    }

    fn sample_immutables(dst_withdrawal: u32, dst_cancellation: u32) -> Immutables {
        let secret = "secret".as_bytes();
        let hashlock_array: [u8; 32] = env::sha256(secret)
            .try_into()
            .expect("Hash must be 32 bytes");

        Immutables {
            order_hash: [0; 32].to_vec(),
            hashlock: hashlock_array.to_vec(),
            maker: accounts(1).to_string(),
            taker: accounts(2).to_string(),
            token: "token.near".parse().unwrap(),
            amount: MOCK_AMOUNT,
            safety_deposit: MOCK_SAFETY_DEPOSIT,
            timelocks: Timelocks {
                src_chain_finality: 10,
                src_withdrawal: 20,
                src_cancellation: 30,
                src_public_withdrawal: 40,
                dst_chain_id: 137u128,
                dst_withdrawal,
                dst_cancellation,
                dst_public_withdrawal: 60,
            },
        }
    }

    #[test]
    fn test_withdraw_ok() {
        let withdrawal_time = 1_600_000_000; // in seconds
        let cancellation_time = 1_600_000_100; // in seconds
        let immutables = sample_immutables(withdrawal_time, cancellation_time);
        let mut contract = Contract::new(immutables);

        let context = get_context(accounts(2), (withdrawal_time as u64 + 1) * 1_000_000_000);
        testing_env!(context.build());

        let secret = Base64VecU8("secret".as_bytes().to_vec());
        contract.withdraw(secret);
        assert!(contract.is_withdrawn());
    }

    #[test]
    #[should_panic(expected = "ERR_ONLY_TAKER")]
    fn test_withdraw_not_taker() {
        let immutables = sample_immutables(100, 200);
        let mut contract = Contract::new(immutables);

        let context = get_context(accounts(3), 101 * 1_000_000_000);
        testing_env!(context.build());

        let secret = Base64VecU8("secret".as_bytes().to_vec());
        contract.withdraw(secret);
    }

    #[test]
    #[should_panic(expected = "ERR_INVALID_SECRET")]
    fn test_withdraw_invalid_secret() {
        let immutables = sample_immutables(100, 200);
        let mut contract = Contract::new(immutables);

        let context = get_context(accounts(2), 101 * 1_000_000_000);
        testing_env!(context.build());

        let secret = Base64VecU8("wrong_secret".as_bytes().to_vec());
        contract.withdraw(secret);
    }

    #[test]
    #[should_panic(expected = "ERR_WITHDRAWAL_PERIOD_NOT_STARTED")]
    fn test_withdraw_too_early() {
        let immutables = sample_immutables(100, 200);
        let mut contract = Contract::new(immutables);

        let context = get_context(accounts(2), 99 * 1_000_000_000);
        testing_env!(context.build());

        let secret = Base64VecU8("secret".as_bytes().to_vec());
        contract.withdraw(secret);
    }

    #[test]
    #[should_panic(expected = "ERR_WITHDRAWAL_PERIOD_ENDED")]
    fn test_withdraw_too_late() {
        let immutables = sample_immutables(100, 200);
        let mut contract = Contract::new(immutables);

        let context = get_context(accounts(2), 201 * 1_000_000_000);
        testing_env!(context.build());

        let secret = Base64VecU8("secret".as_bytes().to_vec());
        contract.withdraw(secret);
    }

    #[test]
    fn test_cancel_ok() {
        let cancellation_time = 1_600_000_100; // in seconds
        let immutables = sample_immutables(1_600_000_000, cancellation_time);
        let mut contract = Contract::new(immutables);

        let context = get_context(accounts(2), (cancellation_time as u64 + 1) * 1_000_000_000);
        testing_env!(context.build());

        contract.cancel();
        assert!(contract.is_cancelled());
    }

    #[test]
    #[should_panic(expected = "ERR_ALREADY_WITHDRAWN")]
    fn test_cancel_after_withdraw() {
        let withdrawal_time = 1_600_000_000;
        let cancellation_time = 1_600_000_100;
        let immutables = sample_immutables(withdrawal_time, cancellation_time);
        let mut contract = Contract::new(immutables.clone());

        // Withdraw first
        let context = get_context(accounts(2), (withdrawal_time as u64 + 1) * 1_000_000_000);
        testing_env!(context.build());
        let secret = Base64VecU8("secret".as_bytes().to_vec());
        contract.withdraw(secret);

        // Then try to cancel
        let context = get_context(accounts(2), (cancellation_time as u64 + 1) * 1_000_000_000);
        testing_env!(context.build());
        contract.cancel();
    }
}
