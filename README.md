## 1inch Fusion+

### Running ETH -> NEAR test

```bash
pnpm i
```

```bash
npm test -- fusion-contracts/tests/eth-to-near.spec.ts
```

```bash
cd fusion-contracts/fusion-plus-near/escrow
```

```bash
cargo near build
```

```bash
cd ../resolver
```

```bash
cargo near build
```

-> All now contracts have been build

Deploy resolver contract:
```bash
near contract deploy <NAME_OF_ACCOUNT> use-file fusion-contracts/fusion-plus-near/target/near/resolver/resolver.wasm without-init-call network-config testnet sign-with-keychain send
```

Add owner:
```bash
near contract call-function as-transaction <NAME_OF_ACCOUNT> new json-args '{"owner":"<NAME_OF_ACCOUNT>"}' prepaid-gas '300.0 Tgas' attached-deposit '0 NEAR' sign-as <NAME_OF_ACCOUNT> network-config testnet sign-with-keychain send
```

Update the escrow contract:
```bash
near call <NAME_OF_ACCOUNT> update_stored_contract \
    "$(cat escrow.b64)" \
    --base64 \
    --account-id <NAME_OF_ACCOUNT> \
    --gas 30000000000000
```

IMPORTANT: If you changed the escrow contract, re-create with `base64 -i escrow_contract -o escrow.b64`

```bash
near contract call-function as-transaction <NAME_OF_ACCOUNT> deploy_dst file-args ./args.json prepaid-gas '300.0 Tgas' attached-deposit '2.5 NEAR' sign-as <NAME_OF_ACCOUNT> network-config testnet sign-with-plaintext-private-key <PRIVATE_KEY> send
```