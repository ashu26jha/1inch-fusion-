#!/usr/bin/env python3
import base64
import sys

def hex_to_base64(hex_string):
    """Convert hex string to base64 for NEAR withdraw function"""
    # Remove 0x prefix if present
    if hex_string.startswith('0x'):
        hex_string = hex_string[2:]
    
    # Convert hex to bytes
    secret_bytes = bytes.fromhex(hex_string)
    
    # Convert to base64
    base64_secret = base64.b64encode(secret_bytes).decode('utf-8')
    
    return base64_secret

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 hex_to_base64.py <hex_secret>")
        print("Example: python3 hex_to_base64.py 0x43dc49e7063bc78737e5e6ba1ed5480989397d861b3d43646b2673d7b6f5b485")
        sys.exit(1)
    
    hex_secret = sys.argv[1]
    base64_secret = hex_to_base64(hex_secret)
    
    print(f"Hex secret: {hex_secret}")
    print(f"Base64 secret for NEAR withdraw: {base64_secret}")
    print(f"\nNEAR CLI command:")
    print(f'near call <escrow_account> withdraw \'{{"secret": "{base64_secret}"}}\' --accountId <taker_account>') 