# NEAR → EVM Cross-Chain Swap Architecture

## Overview

This document describes the architecture for enabling NEAR → EVM swaps in the 1inch Fusion+ system, making the protocol bidirectional.

## Key Components

### 1. Smart Contracts

#### NEAR Contracts
- **Source Escrow Contract** (`escrow-src/`)
  - Locks fungible tokens on NEAR
  - Validates secret for withdrawal
  - Handles timelock-based cancellations
  - Implements NEP-141 `ft_on_transfer` for receiving tokens

- **Resolver Contract** (`resolver/`)
  - Deploys source escrow contracts deterministically
  - Stores escrow WASM code
  - Manages ownership and permissions
  - Computes escrow addresses from hashlocks

#### EVM Contracts (Existing)
- **Destination Escrow** (`EscrowDst.sol`)
  - Already implemented for EVM chains
  - Locks tokens until secret is revealed

### 2. Meta-Transaction Flow (Gasless)

The system uses NEAR's Signed Delegate Actions (NEP-366) to enable gasless transactions:

```
┌─────────────┐     ┌─────────────────┐     ┌─────────────┐     ┌─────────────┐
│ Maker(NEAR) │     │ Resolver/Relayer│     │ FT Contract │     │ Src Escrow  │
└──────┬──────┘     └────────┬────────┘     └──────┬──────┘     └──────┬──────┘
       │                     │                      │                     │
       │ Sign Delegate       │                      │                     │
       │ Action (to transfer │                      │                     │
       │ to resolver)        │                      │                     │
       ├─────────────────────>                      │                     │
       │                     │                      │                     │
       │                     │ Wrap & Submit TX     │                     │
       │                     │ (pays gas)           │                     │
       │                     ├─────────────────────>│                     │
       │                     │                      │                     │
       │                     │                      │ ft_transfer         │
       │                     │<─────────────────────┤ (to resolver)      │
       │                     │                      │                     │
       │                     │ Deploy Escrow        │                     │
       │                     ├──────────────────────────────────────────>│
       │                     │                      │                     │
       │                     │ Transfer tokens      │                     │
       │                     ├─────────────────────>│                     │
       │                     │                      │ ft_transfer_call    │
       │                     │                      ├────────────────────>│
       │                     │                      │                     │
       │ No gas charged! ✓   │                      │                     │
       │<─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─│
```

### 3. Full Swap Flow

```
┌────────────┐  ┌──────────┐  ┌────────────────┐  ┌────────────────┐  ┌─────────────┐
│Maker(NEAR) │  │ Resolver │  │NEAR Src Escrow │  │ EVM Dst Escrow │  │ Taker(EVM)  │
└─────┬──────┘  └────┬─────┘  └───────┬────────┘  └───────┬────────┘  └──────┬──────┘
      │              │                 │                    │                  │
      │◄─────────────── Phase 1: Order Creation ──────────────────────────────►│
      │              │                 │                    │                  │
      │ Create &     │                 │                    │                  │
      │ Sign Order   │                 │                    │                  │
      ├─────────────>│                 │                    │                  │
      │              │                 │                    │                  │
      │◄─────────────── Phase 2: Source Deployment (NEAR) ────────────────────►│
      │              │                 │                    │                  │
      │              │ Deploy Src      │                    │                  │
      │              │ Escrow          │                    │                  │
      │              ├────────────────>│                    │                  │
      │              │                 │                    │                  │
      │ Fund via     │                 │                    │                  │
      │ Delegate     │                 │                    │                  │
      │ Action       │                 │                    │                  │
      ├──────────────────────────────>│                    │                  │
      │              │                 │                    │                  │
      │              │                 │ Emit               │                  │
      │              │                 │ SrcEscrowCreated   │                  │
      │              │<────────────────┤                    │                  │
      │              │                 │                    │                  │
      │◄─────────────── Phase 3: Destination Deployment (EVM) ────────────────►│
      │              │                 │                    │                  │
      │              │ Wait for        │                    │                  │
      │              │ finality        │                    │                  │
      │              ├───┐             │                    │                  │
      │              │   │             │                    │                  │
      │              │<──┘             │                    │                  │
      │              │                 │                    │                  │
      │              │ Deploy Dst Escrow                    │                  │
      │              ├─────────────────────────────────────>│                  │
      │              │                 │                    │                  │
      │              │                 │                    │ Lock EVM tokens  │
      │              │                 │                    ├───┐              │
      │              │                 │                    │   │              │
      │              │                 │                    │<──┘              │
      │              │                 │                    │                  │
      │◄─────────────── Phase 4: Secret Exchange ─────────────────────────────►│
      │              │                 │                    │                  │
      │              │                 │                    │ Withdraw(secret) │
      │              │                 │                    │<─────────────────┤
      │              │                 │                    │                  │
      │              │                 │                    │ Transfer tokens  │
      │              │                 │                    ├─────────────────>│
      │              │                 │                    │                  │
      │              │                 │                    │ Emit             │
      │              │                 │                    │ Withdrawal       │
      │              │<─────────────────────────────────────┤ (secret)        │
      │              │                 │                    │                  │
      │◄─────────────── Phase 5: Complete Swap ───────────────────────────────►│
      │              │                 │                    │                  │
      │              │ Extract secret  │                    │                  │
      │              │ from logs       │                    │                  │
      │              ├───┐             │                    │                  │
      │              │   │             │                    │                  │
      │              │<──┘             │                    │                  │
      │              │                 │                    │                  │
      │              │ Withdraw(secret)│                    │                  │
      │              ├────────────────>│                    │                  │
      │              │                 │                    │                  │
      │              │                 │ Transfer           │                  │
      │              │                 │ NEAR tokens        │                  │
      │              │<────────────────┤                    │                  │
      │              │                 │                    │                  │
```

## Implementation Details

### 1. Deterministic Addressing

Source escrows use deterministic addresses:
```
src-{base58(hashlock)[0:28]}.{resolver_account_id}
```

This allows all parties to compute the escrow address before deployment.

### 2. Timelock Stages

The source escrow respects all timelock stages:
- `src_withdrawal`: Taker can withdraw (private)
- `src_public_withdrawal`: Anyone can withdraw with secret
- `src_cancellation`: Taker can cancel (private)
- `src_public_cancellation`: Anyone can cancel

### 3. Meta-Transaction Structure

```javascript
{
  "senderId": "maker.near",
  "receiverId": "token.near",
  "actions": [{
    "functionCall": {
      "methodName": "ft_transfer_call",
      "args": {
        "receiver_id": "src-abc123.resolver.near",
        "amount": "1000000",
        "memo": "fusion+ deposit",
        "msg": ""
      },
      "gas": "30000000000000",
      "deposit": "1"
    }
  }],
  "nonce": 42,
  "maxBlockHeight": 123456789,
  "publicKey": "ed25519:...",
  "signature": "..."
}
```

### 4. Security Considerations

1. **Hashlock Security**: Uses keccak256 for compatibility with EVM
2. **Reentrancy Protection**: State changes before external calls
3. **Timelock Enforcement**: Strict validation of time windows
4. **Deterministic Deployment**: Prevents address manipulation

### 5. Gas Optimization

- Users pay zero gas on NEAR (via meta-transactions)
- Resolver batches operations where possible
- Efficient event emission for indexing

## Deployment Guide

### 1. Build Contracts

```bash
cd fusion-contracts/fusion-plus-near
cargo build --target wasm32-unknown-unknown --release
```

### 2. Deploy Resolver

```bash
# Deploy resolver
near deploy resolver.testnet \
  --wasmFile target/wasm32-unknown-unknown/release/resolver.wasm \
  --initFunction new \
  --initArgs '{"owner": "owner.testnet"}'

# Upload escrow code
near call resolver.testnet update_stored_src_contract \
  --accountId owner.testnet \
  --base64 $(base64 < escrow_src.wasm)
```

### 3. Create Source Escrow

```javascript
// Via resolver
await resolver.deploy_src({
  immutables: {
    order_hash: [...],
    hashlock: [...],
    maker: "alice.near",
    taker: "resolver.near",
    token: "usdc.near",
    amount: "1000000",
    safety_deposit: "1000000000000000000000000",
    timelocks: {...}
  }
});
```

## Testing Checklist

- [ ] Source escrow deployment
- [ ] Meta-transaction token transfer
- [ ] Secret validation and withdrawal
- [ ] Timelock enforcement
- [ ] Cancellation flows
- [ ] Event emission
- [ ] Gas estimation

## Future Enhancements

1. **Batch Operations**: Deploy multiple escrows in one transaction
2. **Cross-Contract Calls**: Direct integration with DEXs
3. **Advanced Meta-Transactions**: Support for more complex delegation patterns
4. **Light Client Verification**: Trustless cross-chain proofs