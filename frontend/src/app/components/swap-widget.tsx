'use client'

import React, { useState } from 'react';
import { approveToken } from '../lib/metamask';
import { useNearWalletStore } from '../stores/useNearWalletStore';

interface SwapWidgetProps {
  walletInfo: any;
}

const SwapWidget: React.FC<SwapWidgetProps> = ({ walletInfo }) => {
  const [fromToken, setFromToken] = useState('');
  const [toToken, setToToken] = useState('');
  const [fromAmount, setFromAmount] = useState('');
  const [toAmount, setToAmount] = useState('');
  const [isApproving, setIsApproving] = useState(false);
  const [isRegistering, setIsRegistering] = useState(false);
  const { accountId, balance: nearBalance, wallet } = useNearWalletStore();

  // Contract addresses for both chains
  const ETH_SPENDER_ADDRESS = "0x1111111111111111111111111111111111111111"; // Replace with actual ETH contract
  const NEAR_SPENDER_ADDRESS = "swap.1inch-fusion.near"; // Replace with actual NEAR contract

  // Helper to determine if we're swapping from ETH or NEAR
  const isFromEthereum = walletInfo?.address;
  const isFromNear = !!accountId;

  // Helper to check if token is registered (for NEAR)
  const checkTokenRegistration = async (tokenAddress: string) => {
    if (!wallet || !accountId) {
      throw new Error('NEAR wallet not initialized');
    }
    try {
      // First check if the contract has storage_balance_of method
      const result = await wallet.viewMethod({
        method: 'storage_balance_of',
        args: { account_id: accountId },
        contractId: tokenAddress
      });
      console.log('Storage balance result:', result);
      return result !== null;
    } catch (err) {
      console.error('Failed to check token registration:', err);
      // If the method doesn't exist, assume token doesn't need registration
      return true;
    }
  };

  const handleApproval = async () => {
    if (!fromToken || !fromAmount) return;

    try {
      if (isFromEthereum) {
        // For Ethereum - do token approval
        setIsApproving(true);
        const txHash = await approveToken(
          fromToken,
          ETH_SPENDER_ADDRESS,
          fromAmount
        );
        console.log('ETH Approval tx:', txHash);
      } else if (isFromNear && wallet) {
                // For NEAR - check registration and register if needed
        try {
          const isRegistered = await checkTokenRegistration(fromToken);
          if (!isRegistered) {
            setIsRegistering(true);
            try {
              // Get minimum storage deposit amount
              const storageBalance = await wallet.viewMethod({
                method: 'storage_balance_bounds',
                args: {},
                contractId: fromToken
              });
              console.log('Storage balance bounds:', storageBalance);

              if (storageBalance && storageBalance.min) {
                // Register account with token contract using minimum required amount
                await wallet.callMethod({
                  method: 'storage_deposit',
                  args: {
                    account_id: accountId,
                    registration_only: true
                  },
                  contractId: fromToken,
                  deposit: storageBalance.min
                });
                console.log('NEAR token registration complete');
              } else {
                console.log('Token does not require registration');
              }
            } catch (err) {
              console.error('Failed to get storage bounds or register:', err);
              // If storage_balance_bounds fails, token might not need registration
            }
          } else {
            console.log('Account already registered with token');
          }

          // After registration (or if already registered), call ft_approve
          try {
            await wallet.callMethod({
              method: 'ft_approve',
              args: {
                account_id: NEAR_SPENDER_ADDRESS,
                amount: fromAmount
              },
              contractId: fromToken,
              deposit: "1" // Attach 1 yoctoNEAR for security
            });
            console.log('NEAR token approval complete');
          } catch (err) {
            console.error('Failed to approve NEAR token:', err);
            throw new Error('Failed to approve NEAR token. Make sure the token contract supports approvals.');
          }
        } catch (err) {
          console.error('NEAR token operation failed:', err);
          throw err;
        }
      } else {
        throw new Error('NEAR wallet not initialized');
      }
    } catch (err: any) {
      console.error('Approval/Registration failed:', err.message);
    } finally {
      setIsApproving(false);
      setIsRegistering(false);
    }
  };

  return (
    <div className="w-[480px] bg-[#0D1117] rounded-2xl p-4 shadow-lg border border-gray-800">
      {/* From Section */}
      <div className="mb-4">
        <div className="flex justify-between mb-2">
          <span className="text-gray-400">You pay</span>
          <span className="text-gray-400">Balance: {isFromEthereum ? `${walletInfo?.balance || '0'} ETH` : `${nearBalance || '0'} NEAR`}</span>
        </div>
        <div className="bg-[#1C2127] rounded-lg p-4">
          <div className="flex items-center gap-4">
            <button className="flex items-center gap-2 bg-[#2D3139] px-3 py-2 rounded-lg">
              <img src="/globe.svg" alt={isFromEthereum ? "ETH" : "NEAR"} className="w-5 h-5" />
              <span className="text-white">{isFromEthereum ? "ETH" : "NEAR"}</span>
              <span className="text-gray-400">▼</span>
            </button>
            <input
              type="text"
              value={fromAmount}
              onChange={(e) => setFromAmount(e.target.value)}
              placeholder="0"
              className="bg-transparent text-white text-right flex-1 outline-none"
            />
          </div>
          <input
            type="text"
            value={fromToken}
            onChange={(e) => setFromToken(e.target.value)}
            placeholder="Enter token address"
            className="mt-2 w-full bg-[#2D3139] text-white px-3 py-2 rounded-lg outline-none"
          />
        </div>
      </div>

      {/* Swap Direction Button */}
      <div className="flex justify-center -my-2">
        <button className="bg-[#1C2127] p-2 rounded-lg hover:bg-[#2D3139] transition-all">
          ↓
        </button>
      </div>

      {/* To Section */}
      <div className="mb-4">
        <div className="flex justify-between mb-2">
          <span className="text-gray-400">You receive</span>
          <span className="text-gray-400">Balance: {!isFromEthereum ? `${walletInfo?.balance || '0'} ETH` : `${nearBalance || '0'} NEAR`}</span>
        </div>
        <div className="bg-[#1C2127] rounded-lg p-4">
          <div className="flex items-center gap-4">
            <button className="flex items-center gap-2 bg-[#2D3139] px-3 py-2 rounded-lg">
              <img src="/globe.svg" alt={!isFromEthereum ? "ETH" : "NEAR"} className="w-5 h-5" />
              <span className="text-white">{!isFromEthereum ? "ETH" : "NEAR"}</span>
              <span className="text-gray-400">▼</span>
            </button>
            <input
              type="text"
              value={toAmount}
              onChange={(e) => setToAmount(e.target.value)}
              placeholder="0"
              className="bg-transparent text-white text-right flex-1 outline-none"
            />
          </div>
          <input
            type="text"
            value={toToken}
            onChange={(e) => setToToken(e.target.value)}
            placeholder="Enter token address"
            className="mt-2 w-full bg-[#2D3139] text-white px-3 py-2 rounded-lg outline-none"
          />
        </div>
      </div>

      {/* Trade Button */}
      <button 
                    onClick={handleApproval}
            disabled={!fromToken || !fromAmount || (!isFromEthereum && !isFromNear) || isApproving || isRegistering}
            className="w-full bg-[#aefff0] text-black py-3 rounded-lg font-medium hover:bg-[#aefff0] transition-all disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {isApproving ? 'Approving...' : 
             isRegistering ? 'Registering...' : 
             isFromEthereum ? 'Approve Token' : 'Register Token'}
      </button>
    </div>
  );
};

export default SwapWidget;