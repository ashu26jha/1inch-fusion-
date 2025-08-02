/**
 * Example script demonstrating NEAR meta-transaction (gasless) flow for Fusion+
 * 
 * Flow:
 * 1. User (maker) signs a delegate action authorizing ft_transfer_call
 * 2. Resolver submits the transaction and pays gas
 * 3. Tokens move from user to source escrow
 */

import {
    transactions as tx,
    SignedDelegateAction
} from '@near-js/transactions';
import { getSignerFromPrivateKey } from "@near-js/client";
import { Account } from "@near-js/accounts";
import { JsonRpcProvider } from "@near-js/providers";

// Configuration
const config = {
    networkId: 'testnet',
    nodeUrl: 'https://rpc.testnet.near.org',
    walletUrl: 'https://wallet.testnet.near.org',
    helperUrl: 'https://helper.testnet.near.org',
};

// Example accounts (replace with your test accounts)
const MAKER_ACCOUNT_ID = "maker.testnet";
const MAKER_PRIVATE_KEY = "ed25519:..."; // Maker's private key

const RESOLVER_ACCOUNT_ID = "resolver.testnet";
const RESOLVER_PRIVATE_KEY = "ed25519:..."; // Resolver's private key

const TOKEN_CONTRACT_ID = "usdc.testnet"; // FT contract
const RESOLVER_ID = RESOLVER_ACCOUNT_ID; // Resolver receives tokens first

// Amount to transfer (with 6 decimals for USDC)
const AMOUNT = "1000000"; // 1 USDC

async function createSignedDelegateAction() {
    const provider = new JsonRpcProvider({ url: config.nodeUrl });
    const makerSigner = await getSignerFromPrivateKey(MAKER_PRIVATE_KEY);
    const makerAccount = new Account(MAKER_ACCOUNT_ID, provider, makerSigner);

    // Build the ft_transfer action to RESOLVER (not escrow!)
    // This avoids circular dependency - maker doesn't need to know escrow address
    const ftTransferAction = tx.functionCall(
        "ft_transfer",
        {
            receiver_id: RESOLVER_ID, // Transfer to resolver first!
            amount: AMOUNT,
            memo: "fusion+ NEAR->EVM deposit"
        },
        BigInt("30000000000000"), // 30 Tgas
        BigInt("1") // 1 yoctoNEAR deposit required by NEP-141
    );

    // Get current nonce for the access key
    const publicKey = (await makerSigner.getPublicKey()).toString();
    const accessKey = await provider.viewAccessKey(MAKER_ACCOUNT_ID, publicKey);
    const nonce = BigInt(accessKey.nonce) + BigInt(1);

    // Get current block for max_block_height
    const currentBlock = await provider.block({ finality: 'final' });
    const maxBlockHeight = BigInt(currentBlock.header.height) + BigInt(100); // 100 blocks TTL

    // Create the signed delegate action
    const delegateAction = {
        senderId: MAKER_ACCOUNT_ID,
        receiverId: TOKEN_CONTRACT_ID,
        actions: [ftTransferAction],
        nonce,
        maxBlockHeight,
        publicKey: await makerSigner.getPublicKey(),
    };

    // Sign the delegate action
    const signedDelegateAction = await makerAccount.signedDelegate(delegateAction);

    console.log('Signed Delegate Action created:');
    console.log(JSON.stringify(signedDelegateAction, null, 2));

    return signedDelegateAction;
}

async function submitDelegateAction(signedDelegateAction) {
    const provider = new JsonRpcProvider({ url: config.nodeUrl });
    const resolverSigner = await getSignerFromPrivateKey(RESOLVER_PRIVATE_KEY);
    const resolverAccount = new Account(RESOLVER_ACCOUNT_ID, provider, resolverSigner);

    // Wrap the signed delegate action in a transaction
    const outcome = await resolverAccount.signAndSendTransaction({
        receiverId: signedDelegateAction.delegateAction.senderId,
        actions: [tx.signedDelegate(signedDelegateAction)],
    });

    console.log('Transaction submitted by resolver:');
    console.log('Transaction hash:', outcome.transaction.hash);
    console.log('Status:', outcome.status);

    return outcome;
}

async function main() {
    try {
        console.log('=== NEAR Meta-Transaction Example for Fusion+ ===\n');

        // Step 1: Maker signs the delegate action (no gas paid)
        console.log('Step 1: Maker signing delegate action...');
        const signedDelegateAction = await createSignedDelegateAction();
        console.log('✓ Delegate action signed by maker\n');

        // In a real implementation, the maker would send this to the resolver
        // via an API or through the Fusion+ order system

        // Step 2: Resolver submits the transaction (pays gas)
        console.log('Step 2: Resolver submitting transaction...');
        const outcome = await submitDelegateAction(signedDelegateAction);
        console.log('✓ Transaction submitted successfully\n');

        console.log('Result: Tokens transferred from maker to escrow without maker paying gas!');
        console.log(`Check transaction: https://testnet.nearblocks.io/txns/${outcome.transaction.hash}`);

    } catch (error) {
        console.error('Error:', error);
        process.exit(1);
    }
}

// Helper function to verify escrow received tokens
async function checkEscrowBalance() {
    const provider = new JsonRpcProvider({ url: config.nodeUrl });

    try {
        const balance = await provider.query({
            request_type: 'call_function',
            account_id: TOKEN_CONTRACT_ID,
            method_name: 'ft_balance_of',
            args_base64: Buffer.from(JSON.stringify({ account_id: SRC_ESCROW_ID })).toString('base64'),
            finality: 'final',
        });

        const balanceStr = JSON.parse(Buffer.from(balance.result).toString());
        console.log(`Escrow balance: ${balanceStr} (${parseInt(balanceStr) / 1000000} USDC)`);
    } catch (error) {
        console.log('Could not fetch balance:', error.message);
    }
}

// Run the example
if (import.meta.url === `file://${process.argv[1]}`) {
    main().then(() => {
        console.log('\nChecking escrow balance...');
        return checkEscrowBalance();
    }).catch(console.error);
}