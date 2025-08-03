from decimal import Decimal
from Crypto.Hash import keccak
import base58

def near_to_yocto(near_amount):
    """Convert NEAR to yoctoNEAR (1 NEAR = 10^24 yoctoNEAR)"""
    return int(Decimal(near_amount) * 10**24)

def yocto_to_near(yocto_amount):
    """Convert yoctoNEAR to NEAR (1 yoctoNEAR = 10^-24 NEAR)"""
    return int(Decimal(yocto_amount) * 10**-24)



def calculate_near_address(hashlock_hex, resolver_account):
    """
    Calculates a deterministic NEAR escrow address from a secret seed.

    Args:
        hashlock_hex (str): The hashlock as a 0x-prefixed hex string.
        resolver_account (str): The NEAR account ID of the resolver contract.

    Returns:
        dict: A dictionary containing the hashlock, base58 encoding, and final NEAR address.
    """
    if hashlock_hex.startswith("0x"):
        hashlock_hex = hashlock_hex[2:]

    hashlock_bytes = bytes.fromhex(hashlock_hex)
   
    # Encode the entire hashlock (32 bytes) into a Base58 string
    base58_encoded_hash = base58.b58encode(hashlock_bytes).decode('utf-8')

    # Truncate & lowercase to conform to NEAR sub-account rules
    #    * Destination escrow (dst) uses first 32 chars
    #    * Source escrow (src) uses first 28 chars (add "src-" prefix elsewhere)
    dst_sub_len = 32
    near_sub_account = base58_encoded_hash[:dst_sub_len].lower()

    # Combine with the resolver account to get the final address
    return f"{near_sub_account}.{resolver_account}"








    