import { getSignerFromPrivateKey } from "@near-js/client";
import { Account } from "@near-js/accounts";
import { JsonRpcProvider } from "@near-js/providers";
import { actionCreators } from "@near-js/transactions";

const privateKey = "ed25519:";
const accountId = "0xashu.testnet";
const token = "usdi.testnet"; // The FT contract
const escrowId = "3pszxjxfrpq2bje5fbhcp2suscpqxzsz.resolver-new-3.testnet"; // The final recipient of tokens
const amount = "120";

const privateKeyRelayer = "ed25519:";

async function main() {
  const provider = new JsonRpcProvider({ url: "https://rpc.testnet.near.org" });
  const signer = await getSignerFromPrivateKey(privateKey);
  const account = new Account(accountId, provider, signer);

  const ftTransferCallAction = actionCreators.functionCall(
    "ft_transfer_call",
    {
      receiver_id: escrowId,
      amount: amount,
      memo: "fusion+ deposit",
      msg: ""
    },
    BigInt("300000000000000"),   // 300 Tgas
    BigInt("1")                 // 1 yocto deposit
  );

  const [_, signedDelegate] = await account.createSignedMetaTransaction(
    token,
    [ftTransferCallAction]
  );

  console.log('signedDelegate');

  const signerRelayer = getSignerFromPrivateKey(privateKeyRelayer);
  const relayer = new Account('resolver-new-3.testnet', provider, signerRelayer);


  console.log('relayer', relayer);

  const outcome = await relayer.signAndSendTransaction({
    receiverId: signedDelegate.delegateAction.senderId,
    actions: [actionCreators.signedDelegate(signedDelegate)],
    waitUntil: "FINAL",
  });

  console.log(outcome);
}

main().catch(error => {
  console.error(error);
  process.exit(1);
});
