import asyncio
import threading
from near_listener import NearListener
from eth_listener import EthereumListener
from state_manager import StateManager
from api_server import start_api_server

async def main():
    # Create state manager
    state_manager = StateManager()
    
    # Create listeners with shared state manager
    near_listener = NearListener(state_manager)
    eth_listener = EthereumListener(state_manager)
    
    print("Starting Cross-Chain Relayer...")
    print("Monitoring for escrow events on both chains")
    print("State tracking enabled for atomic swaps")
    
    # Start API server in a separate thread
    api_thread = threading.Thread(target=start_api_server, args=(state_manager,))
    api_thread.daemon = True
    api_thread.start()
    print("API server started on http://0.0.0.0:8000")
    
    try:
        # Run both listeners concurrently
        await asyncio.gather(
            near_listener.listen(),
            eth_listener.listen()
        )
    finally:
        # Cleanup
        await near_listener.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nRelayer stopped by user")
    except Exception as e:
        print(f"Relayer encountered a fatal error: {e}")
        raise