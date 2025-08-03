import { ethers } from 'ethers';

declare global {
    interface Window {
        ethereum?: any;
    }
}

export interface WalletInfo {
    address: string;
    balance: string;
    chainId: string;
    chainName: string;
}

interface EthereumProvider {
    isMetaMask?: boolean;
    isRabby?: boolean;
    request: (args: { method: string; params?: any[] }) => Promise<any>;
    on(event: string, callback: Function): void;
    removeListener(event: string, callback: Function): void;
    selectedAddress: string | null;
}

interface EIP6963ProviderDetail {
    info: {
        uuid: string;
        name: string;
        icon: string;
        rdns: string;
    };
    provider: EthereumProvider;
}

const CHAIN_NAMES: { [key: string]: string } = {
    '0x1': 'Ethereum Mainnet',
    '0x5': 'Goerli Testnet',
    '0xaa36a7': 'Sepolia Testnet',
};

const CHAIN_EXPLORERS: { [key: string]: string } = {
    '0x1': 'https://etherscan.io',
    '0x5': 'https://goerli.etherscan.io',
    '0xaa36a7': 'https://sepolia.etherscan.io',
};

import { useWalletStore } from '../stores/useWalletStore';

const getMetaMaskProvider = async (): Promise<EthereumProvider> => {
    if (!window.ethereum) {
        throw new Error('MetaMask wallet is not installed.');
    }

    let provider;

    // Check for EIP-6963 providers
    if (window.ethereum.eip6963ProviderDetails) {
        const metamaskProvider = window.ethereum.eip6963ProviderDetails.find(
            (detail: EIP6963ProviderDetail) => detail.info.rdns === 'io.metamask'
        );
        provider = metamaskProvider?.provider;
    } else if (window.ethereum.isMetaMask) {
        provider = window.ethereum;
    }

    if (!provider) {
        throw new Error('MetaMask wallet is not installed.');
    }

    return provider;
};

export const connectMetamask = async (): Promise<WalletInfo> => {
    try {
        const provider = await getMetaMaskProvider();

        let accounts;
        try {
            // Force a new connection request
            await provider.request({
                method: 'wallet_requestPermissions',
                params: [{ eth_accounts: {} }]
            });

            // Request accounts
            accounts = await provider.request({
                method: 'eth_requestAccounts'
            });
        } catch (error: any) {
            // Handle user rejection (code 4001) and other errors
            if (error.code === 4001) {
                throw new Error('Connection rejected. Please approve the connection in MetaMask.');
            }
            throw error;
        }

        if (!accounts || accounts.length === 0) {
            throw new Error('No accounts found. Please connect to MetaMask.');
        }

        const ethersProvider = new ethers.BrowserProvider(provider);
        const signer = await ethersProvider.getSigner();
        
        const address = await signer.getAddress();
        
        // Get balance and format it to max 4 decimal places
        const rawBalance = await ethersProvider.getBalance(address);
        const balance = (+ethers.formatEther(rawBalance)).toFixed(4);
        
        const network = await ethersProvider.getNetwork();
        const chainId = network.chainId.toString(16);
        const chainIdHex = `0x${chainId}`;
        const chainName = CHAIN_NAMES[chainIdHex] || 'Unknown Network';

        const walletInfo = {
            address,
            balance,
            chainId: chainIdHex,
            chainName,
        };

        // Update wallet store
        useWalletStore.getState().setWalletInfo(walletInfo);
        useWalletStore.getState().setConnected(true);
        return walletInfo;
    } catch (error: any) {
        // Clear wallet store on error
        useWalletStore.getState().disconnect();
        throw new Error(error.message);
    }
};


export const sendMetamaskTransaction = async (recipientAddress: string, amount: string): Promise<string> => {
    try {
        const provider = await getMetaMaskProvider();
        
        // Request accounts
        const accounts = await provider.request({
            method: 'eth_requestAccounts'
        });

        const ethersProvider = new ethers.BrowserProvider(provider);
        const signer = await ethersProvider.getSigner();

        // Convert amount from ETH to Wei
        const amountInWei = ethers.parseEther(amount);

        const tx = {
            to: recipientAddress,
            value: amountInWei,
        };

        const transaction = await signer.sendTransaction(tx);
        
        // Wait for transaction to be mined
        const receipt = await transaction.wait();
        
        return receipt?.hash || transaction.hash;
    } catch (error: any) {
        throw new Error(error.message);
    }
};

export const approveToken = async (
    tokenAddress: string,
    spenderAddress: string,
    amount: string
): Promise<string> => {
    try {
        const provider = await getMetaMaskProvider();
        
        // Request accounts
        const accounts = await provider.request({
            method: 'eth_requestAccounts'
        });

        const ethersProvider = new ethers.BrowserProvider(provider);
        const signer = await ethersProvider.getSigner();

        // ERC20 Token Contract ABI for approval
        const erc20Abi = [
            "function approve(address spender, uint256 amount) public returns (bool)"
        ];

        // First get token decimals
        const erc20AbiWithDecimals = [
            "function approve(address spender, uint256 amount) public returns (bool)",
            "function decimals() view returns (uint8)"
        ];

        const tokenContract = new ethers.Contract(tokenAddress, erc20AbiWithDecimals, signer);
        
        // Get token decimals
        const decimals = await tokenContract.decimals();
        console.log('Token decimals:', decimals);
        
        // Parse amount with correct decimals
        const amountInWei = ethers.parseUnits(amount, decimals);

        const tx = await tokenContract.approve(spenderAddress, amountInWei);
        const receipt = await tx.wait();

        return receipt?.hash || tx.hash;
    } catch (error: any) {
        throw new Error(error.message);
    }
};

export const getMetamaskExplorerUrl = (chainId: string, txHash: string): string => {
    const baseUrl = CHAIN_EXPLORERS[chainId] || 'https://etherscan.io';
    return `${baseUrl}/tx/${txHash}`;
};
