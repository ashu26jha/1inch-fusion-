import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type { WalletInfo } from '../lib/metamask';

interface WalletState {
  isConnected: boolean;
  walletInfo: WalletInfo | null;
  setWalletInfo: (info: WalletInfo | null) => void;
  setConnected: (connected: boolean) => void;
  disconnect: () => void;
}

export const useWalletStore = create<WalletState>()(
  persist(
    (set) => ({
      isConnected: false,
      walletInfo: null,
      setWalletInfo: (info) => set({ walletInfo: info }),
      setConnected: (connected) => set({ isConnected: connected }),
      disconnect: () => set({ isConnected: false, walletInfo: null }),
    }),
    {
      name: 'wallet-storage',
    }
  )
);