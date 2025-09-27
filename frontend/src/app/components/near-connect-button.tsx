'use client'

import React, { useEffect, useState } from 'react';
import { useNearWalletStore } from '../stores/useNearWalletStore';
import { Wallet } from '../lib/near';
import { setupModal } from '@near-wallet-selector/modal-ui';

interface NearConnectButtonProps {
  className?: string;
}

const NearConnectButton: React.FC<NearConnectButtonProps> = ({ className }) => {
  const { isConnected, accountId, balance, wallet, setWallet, setAccountId, setConnected, disconnect, updateAccountState } = useNearWalletStore();
  const [isInitializing, setIsInitializing] = useState(true);

  useEffect(() => {
    const initWallet = async () => {
      const nearWallet = new Wallet({ networkId: 'mainnet' });
      setWallet(nearWallet);

      const accountId = await nearWallet.startUp((signedAccountId) => {
        setAccountId(signedAccountId);
        setConnected(!!signedAccountId);
      });

      if (accountId) {
        setAccountId(accountId);
        setConnected(true);
        await updateAccountState();
      }

      setIsInitializing(false);
    };

    initWallet();
  }, [setWallet, setAccountId, setConnected]);

  const handleConnect = async () => {
    console.log('Connecting to NEAR wallet...', wallet);
    if (!wallet?.selector) {
      console.error('No NEAR wallet selector available');
      return;
    }
    try {
      const modal = setupModal(wallet.selector, { contractId: '' });
      console.log('Modal setup complete, showing...');
      modal.show();
    } catch (error) {
      console.error('Error showing NEAR wallet modal:', error);
    }
  };

  const handleDisconnect = async () => {
    if (!wallet) return;
    await wallet.signOut();
    disconnect();
  };

  if (isInitializing) {
    return (
      <button disabled className={className}>
        Initializing...
      </button>
    );
  }

  if (isConnected && accountId) {
    return (
      <div className="flex items-center gap-2">
        <button onClick={handleDisconnect} className={className}>
          Disconnect NEAR
        </button>
        <div className="flex flex-col items-end">
          <span className="text-sm opacity-75">
            {accountId.slice(0, 6)}...{accountId.slice(-4)}
          </span>
          {balance && (
            <span className="text-sm opacity-75">
              {balance} NEAR
            </span>
          )}
        </div>
      </div>
    );
  }

  return (
    <button onClick={handleConnect} className={className}>
      Connect NEAR
    </button>
  );
};

export default NearConnectButton;