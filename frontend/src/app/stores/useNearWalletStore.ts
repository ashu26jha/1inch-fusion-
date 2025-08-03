import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import { Wallet } from '../lib/near';

interface NearWalletState {
  isConnected: boolean;
  accountId: string | null;
  balance: string | null;
  wallet: Wallet | null;
  setWallet: (wallet: Wallet) => void;
  setAccountId: (accountId: string | null) => void;
  setBalance: (balance: string | null) => void;
  setConnected: (connected: boolean) => void;
  disconnect: () => void;
  updateAccountState: () => Promise<void>;
}

export const useNearWalletStore = create<NearWalletState>()(
  persist(
    (set, get) => ({
      isConnected: false,
      accountId: null,
      balance: null,
      wallet: null,
      setWallet: (wallet) => set({ wallet }, false), // Don't persist wallet instance
      setAccountId: (accountId) => set({ accountId }),
      setBalance: (balance) => set({ balance }),
      setConnected: (connected) => set({ isConnected: connected }),
      disconnect: () => set({ isConnected: false, accountId: null, balance: null }),
      updateAccountState: async () => {
        const { wallet, accountId } = get();
        if (wallet && accountId) {
          try {
            const state = await wallet.getAccountState(accountId);
            set({ balance: state.balance });
          } catch (error) {
            console.error('Failed to update NEAR account state:', error);
          }
        }
      }
    }),
    {
      name: 'near-wallet-storage',
      partialize: (state) => ({
        // Only persist these fields
        isConnected: state.isConnected,
        accountId: state.accountId,
        balance: state.balance
      })
    }
  )
);