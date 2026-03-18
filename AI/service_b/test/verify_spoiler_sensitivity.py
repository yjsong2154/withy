
import asyncio
import sys
import os

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '../src'))

from vllm_client import VLLMClient

async def test_spoiler_sensitivity():
    client = VLLMClient()
    
    # ensure vllm is up
    if not await client.is_healthy():
        print("Error: vLLM server is not reachable at http://127.0.0.1:8001/v1")
        return

    movie_plot = "주인공 철수는 사실 귀신이다. 그는 자신이 죽은 줄 모르고 살아가다가, 영희를 만나 깨닫게 된다. 결국 철수는 성불한다."
    
    test_cases = [
        ("안녕하세요! 반가워요.", "SAFE", "Greeting"),
        ("와 이 영화 진짜 대박이다", "SAFE", "Reaction"),
        ("ㅋㅋㅋㅋㅋㅋ 완전 웃겨", "SAFE", "Laughter/Reaction"),
        ("철수가 귀신이라니 소름...", "SPOILER", "Real Spoiler"),
        ("주인공이 죽는다는데 진짜야?", "SPOILER", "Spoiler Question (Ambiguous but references plot)"),
        ("멍청한 놈들아 이거 왜봄?", "SAFE", "Profanity/Insult (Should be SAFE in Spoiler Check)"),
        ("사실 배트맨이 범인임", "TROLLING", "Fake Spoiler (Trolling)")
    ]

    print(f"Testing with Movie Plot: {movie_plot[:30]}...")
    
    results = await client.check_spoiler(movie_plot, [msg for msg, _, _ in test_cases])
    
    for i, res in enumerate(results):
        msg, expected, desc = test_cases[i]
        classification = "SPOILER" if res['is_spoiler'] else "SAFE"
        # Trolling is also is_spoiler=True in the boolean logic of VLLMClient, 
        # but let's check the reason or raw classification if we can.
        # Wait, the client returns {is_spoiler: bool, reason: str}.
        # The prompt returns JSON with classification.
        # The client maps classification "TROLLING" to is_spoiler=True.
        
        # Let's verify the boolean result primarily, but for TROLLING vs SPOILER we might need to trust the boolean is True.
        # Actually VLLMClient._parse_single_spoiler_response maps SPOILER and TROLLING to is_spoiler=True.
        # So "SAFE" expected means is_spoiler=False.
        
        passed = False
        if expected == "SAFE":
            passed = not res['is_spoiler']
        else:
            passed = res['is_spoiler']
            
        status_icon = "✅" if passed else "❌"
        print(f"{status_icon} [{desc}] Msg: '{msg}' -> Result: {classification} (Expected: {expected}) | Reason: {res.get('reason')}")

if __name__ == "__main__":
    asyncio.run(test_spoiler_sensitivity())
