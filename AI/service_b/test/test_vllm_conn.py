import httpx
import asyncio
import sys

async def check_vllm(url):
    print(f"Testing connection to: {url}")
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(f"{url}/models", timeout=5.0)
            print(f"Status Code: {resp.status_code}")
            print(f"Response: {resp.text[:100]}...")
            return True
    except Exception as e:
        print(f"Connection Failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    # Test localhost
    print("--- Test 1: localhost ---")
    await check_vllm("http://localhost:8001/v1")
    
    print("\n--- Test 2: 127.0.0.1 ---")
    await check_vllm("http://127.0.0.1:8001/v1")

if __name__ == "__main__":
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
