## 1inch Fusion+

### Running ETH -> NEAR test

```bash
pnpm i
```

```bash
npm test -- fusion-contracts/tests/eth-to-near.spec.ts
```

Deploy resolver contract:
```bash
near deploy  resolver-god.testnet --wasm-file fusion-contracts/fusion-plus-near/target/near/resolver/resolver.wasm
```

Add owner:
```bash
near contract call-function as-transaction resolver-god.testnet new json-args '{"owner":"resolver-god.testnet"}' prepaid-gas '300.0 Tgas' attached-deposit '0 NEAR' sign-as resolver-god.testnet network-config testnet sign-with-keychain send
```


near call resolver-god.testnet update_stored_contract \
     "$(cat escrow.b64)" \
     --base64 \
     --account-id resolver-god.testnet \
     --gas 30000000000000

near contract call-function as-transaction resolver-god.testnet deploy_dst file-args ./args.json prepaid-gas '300.0 Tgas' attached-deposit '2 NEAR' sign-as resolver-god.testnet network-config testnet sign-with-plaintext-private-key ed25519:2hLXEjebCrRZxqs5mLBkJ14PLJSd3SGqAgLmrs3kyV2pv4mHprha6jqBZqYYo8kXWESiSsefitAiGJ1batRdbUzp send