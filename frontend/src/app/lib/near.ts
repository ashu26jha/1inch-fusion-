import { providers } from 'near-api-js';
import { distinctUntilChanged, map } from 'rxjs';
import { setupModal } from '@near-wallet-selector/modal-ui';
import { setupWalletSelector } from '@near-wallet-selector/core';

import { setupMeteorWallet } from '@near-wallet-selector/meteor-wallet';
import type { Network, NetworkId } from '@near-wallet-selector/core';
import type { QueryResponseKind } from 'near-api-js/lib/providers/provider';

const THIRTY_TGAS = '30000000000000';
const NO_DEPOSIT = '0';
// Network configurations
const NETWORKS = {
    mainnet: {
        networkId: 'mainnet' as NetworkId,
        nodeUrl: 'https://rpc.mainnet.near.org',
        walletUrl: 'https://wallet.near.org',
        helperUrl: 'https://helper.mainnet.near.org'
    },
    testnet: {
        networkId: 'testnet' as NetworkId,
        nodeUrl: 'https://rpc.testnet.near.org',
        walletUrl: 'https://wallet.testnet.near.org',
        helperUrl: 'https://helper.testnet.near.org'
    }
};

interface NearAccountState {
  accountId: string;
  balance: string;
}

export class Wallet {
  selector: any;
  networkId: string;
  createAccessKeyFor?: string;
  rpcUrl: string;

  constructor({ networkId = 'mainnet', createAccessKeyFor = undefined }) {
    const network = NETWORKS[networkId as keyof typeof NETWORKS];
    if (!network) {
      throw new Error('Invalid network ID');
    }
    this.networkId = network.networkId;
    this.createAccessKeyFor = createAccessKeyFor;
    this.rpcUrl = network.nodeUrl;
  }

  async getAccountState(accountId: string): Promise<NearAccountState> {
    const provider = new providers.JsonRpcProvider({ url: this.rpcUrl });
    const response = await provider.query({
      request_type: "view_account",
      finality: "final",
      account_id: accountId
    });
    
    // Cast the response to access the amount
    const account = response as unknown as { amount: string };
    
    // Convert yoctoNEAR (10^-24) to NEAR
    const balanceInNear = (Number(account.amount) / 10**24).toFixed(2);
    
    return {
      accountId,
      balance: balanceInNear
    };
  }

  startUp = async (accountChangeHook: (accountId: string | null) => void) => {
    this.selector = await setupWalletSelector({
      network: this.networkId as NetworkId,
      modules: [
        setupMeteorWallet()
      ],
      // Debug mode to help diagnose issues
      debug: true
    });

    const isSignedIn = this.selector.isSignedIn();
    const accountId = isSignedIn ? this.selector.store.getState().accounts[0].accountId : null;

    this.selector.store.observable
      .pipe(
        map((state: any) => state.accounts),
        distinctUntilChanged()
      )
      .subscribe((accounts: any[]) => {
        const signedAccount = accounts.find((account) => account.active)?.accountId;
        accountChangeHook(signedAccount || null);
      });

    return accountId;
  };

  signIn = async () => {
    const modal = setupModal(this.selector, { contractId: this.createAccessKeyFor });
    modal.show();
  };

  signOut = async () => {
    const wallet = await this.selector.wallet();
    await wallet.signOut();
  };

  viewMethod = async ({ contractId, method, args = {} }: { contractId: string; method: string; args?: any }) => {
    const provider = new providers.JsonRpcProvider({ url: `https://rpc.${this.networkId}.near.org` });
    const response = await provider.query({
      request_type: 'call_function',
      account_id: contractId,
      method_name: method,
      args_base64: Buffer.from(JSON.stringify(args)).toString('base64'),
      finality: 'optimistic',
    });
    
    // Cast the response to access the result
    const res = response as unknown as { result: Uint8Array };
    return JSON.parse(Buffer.from(res.result).toString());
  };

  callMethod = async ({
    contractId,
    method,
    args = {},
    gas = THIRTY_TGAS,
    deposit = NO_DEPOSIT,
  }: {
    contractId: string;
    method: string;
    args?: any;
    gas?: string;
    deposit?: string;
  }) => {
    const wallet = await this.selector.wallet();
    const outcome = await wallet.signAndSendTransaction({
      receiverId: contractId,
      actions: [
        {
          type: 'FunctionCall',
          params: {
            methodName: method,
            args,
            gas,
            deposit,
          },
        },
      ],
    });

    return providers.getTransactionLastResult(outcome);
  };
}