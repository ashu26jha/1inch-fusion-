'use client'

import React, { useEffect, useState } from "react";
import ConnectButton from "./components/connect-button";
import NearConnectButton from "./components/near-connect-button";
import SwapWidget from "./components/swap-widget";
import { connectMetamask } from "./lib/metamask";
import { useWalletStore } from "./stores/useWalletStore";

export default function Home() {
  const { isConnected, walletInfo, disconnect } = useWalletStore();
  const [error, setError] = useState<string | null>(null);

  // Check connection state on mount
  useEffect(() => {
    const initializeWallet = async () => {
      if (isConnected && !walletInfo) {
        try {
          await connectMetamask();
        } catch (err) {
          console.error('Failed to reconnect:', err);
          disconnect();
        }
      }
    };

    initializeWallet();

    // Listen for account/chain changes
    if (window.ethereum) {
      const handleAccountsChanged = async (accounts: string[]) => {
        if (accounts.length === 0) {
          // User disconnected
          disconnect();
        } else if (isConnected) {
          // Only update if we're supposed to be connected
          try {
            await connectMetamask();
          } catch (err) {
            disconnect();
          }
        }
      };

      const handleChainChanged = async () => {
        if (isConnected) {
          try {
            await connectMetamask();
          } catch (err) {
            disconnect();
          }
        }
      };

      window.ethereum.on('accountsChanged', handleAccountsChanged);
      window.ethereum.on('chainChanged', handleChainChanged);

      return () => {
        window.ethereum.removeListener('accountsChanged', handleAccountsChanged);
        window.ethereum.removeListener('chainChanged', handleChainChanged);
      };
    }
  }, [isConnected, walletInfo, disconnect]);

  const connectMetaMask = async () => {
    try {
      setError(null);
      await connectMetamask();
    } catch (err: any) {
      setError(err.message);
      disconnect();
    }
  };

  const handleDisconnect = () => {
    disconnect();
    setError(null);
  };

  return (
    <div className="font-sans min-h-screen bg-[#02070A] text-white">
      {/* Header */}
      <header className="flex justify-between items-center border-b border-gray-800">
        <div className="flex items-center ">
          <div className="flex items-center">
            <img src="/image.png" alt="Fusion Flow Logo" className="h-18 w-72" />
            <h1 className="text-xl font-bold mr-14 absolute left-64 -translate-x-1/2">Fusion Flow</h1>
          </div>
        </div>
        <div className="flex items-center gap-4">
          {error && <div className="text-red-500 text-sm">{error}</div>}
          <div className="flex items-center gap-4">
            <ConnectButton 
              connectMetaMask={connectMetaMask}
              disconnectWallet={handleDisconnect}
              walletInfo={walletInfo}
            />
            <NearConnectButton 
              className="px-6 py-2 bg-[#aefff0] text-black font-medium rounded-lg hover:bg-[#aefff0] transition-all disabled:opacity-50 disabled:cursor-not-allowed"
            />
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex justify-center items-center py-12">
        <SwapWidget walletInfo={walletInfo} />
      </main>
    </div>
  );
}
