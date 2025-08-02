## 1inch Fusion+

Important context from discord channel:

```txt
•⁠  ⁠Relayers are a backend service, they only share orders and secrets
•⁠  ⁠You can take inspiration from this [link](https://github.com/1inch/limit-order-protocol/blob/master/contracts/extensions/DutchAuctionCalculator.sol
you can make your own dutch auction with this contract, or deploy your own contract  with it's own dutch auction funcitonality) for dutch auction.
•⁠  ⁠HTLC: Hashed Timelock Contracts, this logic needs to be build on NON-EVM contracts
•⁠  ⁠The best starting point is the cross-chain-resolver-example repo, you can start using the SDK afterwards to generate sample quotes with different auctions for you to test with, or you can devise your own auction. 
•⁠  ⁠You will need your own relayer (like a database storing secrets and orders) and a resolver (some taker to fuflill the orders on the source and destination chains) since the official api only works with supported networks

Some solid explainations:

1.⁠ ⁠A separate Escrow contract is deployed for each fill call. If for one order (for example, for 1000 tokens) fill was called 3 times (for example, for amounts of 500, 200, and 300 tokens), then 3 different Escrow contracts will be created, possibly with different resolvers.

2.⁠ ⁠For multiple swaps verification through a Merkle tree is used, and yes, the number of parts is defined in advance. For example, for 1000 tokens you can set 4 parts of 250 tokens each, and the parts must always be equal. Then the secrets from which the Merkle tree is built will be 5 in total: one for each part plus a final one to cover the remainder. The fill amount does not have to be a multiple of the part size. Thus, for the above example (fills of 500, 200, 300 tokens), secret #2 would be used first, then secret #3, and then secret #5.

3.⁠ ⁠The only restriction imposed by the part sizes for partial fills is that two fills cannot use the same secret. That is, if the order was for 1000 tokens, split into 4 partial parts, and the resolver filled it for 400 tokens (thus using secret #2), the next minimum fill must be at least 101 tokens to use secret #3.

4.⁠ ⁠From the previous point follows the need for an additional secret. Someone could fill an order, say, for 950 tokens, thus using secret #4, leaving only 50 tokens unfilled, and all secrets seem to be used, since secret #4 cannot be reused. Therefore, for a complete fill the last secret is always used, with its index always equal to the number of partial parts plus one.

•⁠  ⁠Technically you are free to deploy an escrow contract outside the factory, but the backend won’t recognize it as escrow since it wasn’t created through limit orders and the factory

•⁠  ⁠Hey @Tanner so 1inch is not expecting us to have a limit order protocol on other chain right ?
Reply: Correct, if you are working on a non-EVM Fusion+ extension, you will simply create your own version of the escrow logic that uses HTLCs for fund management.
```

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

Register with storage first:

```bash
near contract call-function as-transaction usdi.testnet storage_deposit json-args '{"account_id": "resolver-new-1.testnet", "registration_only": true}' prepaid-gas '100.0 Tgas' attached-deposit '1 NEAR' sign-as 0xashu.testnet network-config testnet sign-with-keychain send
```

Transfer some funds to resolver:
```bash
near contract call-function as-transaction usdi.testnet ft_transfer json-args '{"receiver_id":"resolver-new-1.testnet","amount":"1000"}' prepaid-gas '100.0 Tgas' attached-deposit '1 yoctoNEAR' sign-as 0xashu.testnet network-config testnet sign-with-keychain send
```


node scripts/signer.js \
  --account-id wtf-ash.testnet \
  --private-key "ed25519:64KUNtiZ2H2gEDzoM5uEZhwP8ajgFkRmnoeUKpy7trZ23TeLagZHzzqp5enKdo9e4exjKConvKNc2GsJTiYsz6rn" \
  --token usdi.testnet \
  --escrow-id 0xashu.testnet \
  --amount 1000000 \
  --out delegate_action.json