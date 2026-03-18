
import sys
import os
import asyncio
import logging

# Add src to sys.path
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(current_dir, '..', 'src'))

# Load .env file
from dotenv import load_dotenv
dotenv_path = os.path.join(current_dir, '..', '.env')
load_dotenv(dotenv_path)

from spring_client import SpringClient

# Configure logging
logging.basicConfig(level=logging.INFO)

async def test_client():
    client = SpringClient()
    print(f"Testing SpringClient with URL: {client.base_url}")
    
    # Test with a valid user_id (User 27 has history)
    user_id = 27
    print(f"Fetching history for User ID: {user_id}")
    
    try:
        # Override logger to write to file
        file_handler = logging.FileHandler('log_output.txt', mode='w', encoding='utf-8')
        logging.getLogger().addHandler(file_handler)
        
        history = await client.get_watch_history(user_id=user_id)
        
        with open("log_output.txt", "a", encoding="utf-8") as f:
            f.write(f"\nResult: {history}\n")
            
        print(f"Result: {history}")
        
        if not history:
            print("[INFO] History is empty. This could mean:")
            print("  1. The user has no history.")
            print("  2. Connection failed (check logs).")
            print("  3. API Key is invalid.")
            
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"Client failed with error: {e}")
        # Check if it is an SSL error
        if "CERTIFICATE_VERIFY_FAILED" in str(e):
             print("\n[HINT] This might be an SSL certificate issue. Consider disabling SSL verification for testing.")

if __name__ == "__main__":
    asyncio.run(test_client())
