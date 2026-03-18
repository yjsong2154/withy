import sys
import os
import asyncio
import httpx
import json

# 프로젝트 루트 경로 추가 (모듈 임포트용)
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../src")))

from translation_service import TranslationService

async def main():
    print("=== GMS Translation Test ===")
    
    api_key = os.getenv("GMS_API_KEY")
    if not api_key:
        print("⚠️  WARNING: GMS_API_KEY is not set in environment variables.")
        print("   Test might fail or return error.")
    else:
        print("✅ GMS_API_KEY found.")

async def main():
    print("=== GMS Translation API Endpoint Test ===")
    
    # 실제 서버가 켜져 있어야 테스트 가능 (Port 9900)
    url = "http://localhost:9900/api/v1/chats/translate"
    
    payload = {
        "chat_id": "test_chat_001",
        "party_id": "party_A",
        "user_id": "user_tester",
        "content": "Hello, this is an endpoint test.",
        "target_lang": "ko"
    }
    
    print(f"\n[Request] POST {url}")
    print(f"Payload: {json.dumps(payload, indent=2)}")
    
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(url, json=payload, timeout=10.0)
            
        print(f"\n[Response Status] {resp.status_code}")
        if resp.status_code == 200:
            print(f"[Response Body]\n{json.dumps(resp.json(), indent=2, ensure_ascii=False)}")
        else:
            print(f"[Error] {resp.text}")
            
    except Exception as e:
        print(f"\n❌ Connection Error: {e}")
        print("💡 Ensure Service B is running on port 9900")

if __name__ == "__main__":
    import sys
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
