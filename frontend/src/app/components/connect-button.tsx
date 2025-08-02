'use client'

import React, { useState } from 'react';
import { WalletInfo } from '../lib/metamask';

interface ConnectButtonProps {
    connectMetaMask: () => Promise<void>;
    disconnectWallet: () => void;
    walletInfo: WalletInfo | null;
}

const ConnectButton: React.FC<ConnectButtonProps> = ({ 
    connectMetaMask,
    disconnectWallet,
    walletInfo
}) => {
    const [isConnecting, setIsConnecting] = useState(false);

    const handleConnect = async () => {
        try {
            setIsConnecting(true);
            await connectMetaMask();
        } finally {
            setIsConnecting(false);
        }
    };

    if (walletInfo) {
        return (
            <div className="flex items-center gap-2">
                <button
                    onClick={disconnectWallet}
                    className="px-6 py-2 bg-gray-200 text-black font-medium shadow-lg hover:shadow-2xl active:scale-[0.98] transition-all duration-200"
                >
                    Disconnect
                </button>
                <span className="text-sm opacity-75">
                    {walletInfo.address.slice(0, 6)}...{walletInfo.address.slice(-4)}
                </span>
            </div>
        );
    }

    return (
                    <button
                onClick={handleConnect}
                disabled={isConnecting}
                className="px-6 py-2 bg-[#aefff0] text-black font-medium rounded-lg hover:bg-[#aefff0] transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed"
            >
                {isConnecting ? 'Connecting...' : 'Connect wallet'}
            </button>
    );
};

export default ConnectButton;