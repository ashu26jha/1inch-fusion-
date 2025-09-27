from Crypto.Hash import keccak
import base58

def calculate_near_address(secret_seed_hex, resolver_account):
    """
    Calculates a deterministic NEAR escrow address from a secret seed.

    Args:
        secret_seed_hex (str): The secret seed as a 0x-prefixed hex string.
        resolver_account (str): The NEAR account ID of the resolver contract.

    Returns:
        dict: A dictionary containing the hashlock, base58 encoding, and final NEAR address.
    """
    # 1. Decode the 0x-prefixed hex secret into bytes
    if secret_seed_hex.startswith('0x'):
        secret_seed_hex = secret_seed_hex[2:]
    
    secret_bytes = bytes.fromhex(secret_seed_hex)

    # 2. Calculate the keccak256 hash of the secret bytes to get the hashlock
    k = keccak.new(digest_bits=256)
    k.update(secret_bytes)
    hashlock_bytes = k.digest()
    hashlock_hex = k.hexdigest()

    # 3. Encode the entire hashlock (32 bytes) into a Base58 string
    base58_encoded_hash = base58.b58encode(hashlock_bytes).decode('utf-8')

    # 4. Truncate & lowercase to conform to NEAR sub-account rules
    #    * Destination escrow (dst) uses first 32 chars
    #    * Source escrow (src) uses first 28 chars (add "src-" prefix elsewhere)
    dst_sub_len = 32
    near_sub_account = base58_encoded_hash[:dst_sub_len].lower()

    # 5. Combine with the resolver account to get the final address
    near_address = f"{near_sub_account}.{resolver_account}"

    return {
        "secret_seed_hex": '0x' + secret_seed_hex,
        "hashlock_hex": '0x' + hashlock_hex,
        "hashlock_bytes": list(hashlock_bytes),
        "base58_encoded_hash": base58_encoded_hash,
        "near_address": near_address
    }

# --- --- --- Example Usage --- --- ---

# Replace this with your actual secret seed
# This can be any 32-byte hex string. For example, the output of `randomBytes(32)`.
# Using the hash from your previous example as the secret seed for demonstration.
your_secret_seed = "0x43dc49e7063bc78737e5e6ba1ed5480989397d861b3d43646b2673d7b6f5b485"

# Replace with the actual resolver contract account ID
resolver = "resolver.testnet"

# Calculate and print the results
result = calculate_near_address(your_secret_seed, resolver)

print(f"Secret Seed:      {result['secret_seed_hex']}")
print("-" * 40)
print(f"Hashlock (Hex):   {result['hashlock_hex']}")
print(f"Hashlock (Bytes): {result['hashlock_bytes']}")
print("-" * 40)
print(f"Base58 Encoded:   {result['base58_encoded_hash']}")
print(f"NEAR Address:     {result['near_address']}") 