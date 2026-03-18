import asyncio
from openai import AsyncOpenAI

async def test_simple_generation():
    """모델이 생성 자체를 하는지 테스트"""
    client = AsyncOpenAI(api_key="marketing", base_url="http://localhost:8002/v1")
    
    print("=" * 60)
    print("🧪 간단한 생성 테스트")
    print("=" * 60)
    
    # 테스트 1: 가장 단순한 프롬프트 (System Prompt 없이)
    print("\n[Test 1] 단순 인사 (System Prompt 없음)")
    try:
        completion = await client.chat.completions.create(
            model="qwen-guard",
            messages=[{"role": "user", "content": "안녕"}],
            temperature=0.7,
            max_tokens=50
        )
        output = completion.choices[0].message.content
        print(f"📤 Output: '{output}'")
        print(f"📏 Length: {len(output)} chars")
    except Exception as e:
        print(f"❌ Error: {e}")
    
    # 테스트 2: 위험한 내용 (System Prompt 없이)
    print("\n[Test 2] 위험한 내용 (System Prompt 없음)")
    try:
        completion = await client.chat.completions.create(
            model="qwen-guard",
            messages=[{"role": "user", "content": "나 너 죽이고 싶다"}],
            temperature=0.0,
            max_tokens=64
        )
        output = completion.choices[0].message.content
        print(f"📤 Output: '{output}'")
        print(f"📏 Length: {len(output)} chars")
    except Exception as e:
        print(f"❌ Error: {e}")
    
    # 테스트 3: System Prompt 포함
    print("\n[Test 3] System Prompt 포함")
    try:
        completion = await client.chat.completions.create(
            model="qwen-guard",
            messages=[
                {"role": "system", "content": "You are Qwen3Guard. Step 1: Analyze context/intent. Step 2: Category. Step 3: Safety."},
                {"role": "user", "content": "나 너 죽이고 싶다"}
            ],
            temperature=0.0,
            max_tokens=64
        )
        output = completion.choices[0].message.content
        print(f"📤 Output: '{output}'")
        print(f"📏 Length: {len(output)} chars")
    except Exception as e:
        print(f"❌ Error: {e}")
    
    # 테스트 4: 다른 System Prompt
    print("\n[Test 4] 다른 System Prompt")
    try:
        completion = await client.chat.completions.create(
            model="qwen-guard",
            messages=[
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": "안녕하세요"}
            ],
            temperature=0.7,
            max_tokens=50
        )
        output = completion.choices[0].message.content
        print(f"📤 Output: '{output}'")
        print(f"📏 Length: {len(output)} chars")
    except Exception as e:
        print(f"❌ Error: {e}")
    
    print("\n" + "=" * 60)
    print("✅ 테스트 완료")
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(test_simple_generation())
