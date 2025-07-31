import { ethers } from 'ethers';

export async function increaseTime(seconds: number) {
    await (global as any).network.provider.send('evm_increaseTime', [seconds]);
    await (global as any).network.provider.send('evm_mine');
} 