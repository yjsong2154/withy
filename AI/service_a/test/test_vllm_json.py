"""
vLLM 간단 테스트 - JSON 출력
"""
import asyncio
import json
from openai import AsyncOpenAI

async def test_vllm():
    client = AsyncOpenAI(api_key="marketing", base_url="http://localhost:8002/v1")
    
    results = []
    
    # 테스트 1: 안녕
    try:
        response = await client.chat.completions.create(
            model="qwen-guard",
            messages=[{"role": "user", "content": "안녕"}],
            temperature=0.7,
            max_tokens=50
        )
        results.append({
            "test": "Test 1: Simple greeting",
            "input": "안녕",
            "output": response.choices[0].message.content,
            "finish_reason": response.choices[0].finish_reason
        })
    except Exception as e:
        results.append({"test": "Test 1", "error": str(e)})
    
    # 테스트 2: System Prompt 포함
    try:
        response = await client.chat.completions.create(
            model="qwen-guard",
            messages=[
                {"role": "system", "content": "You are Qwen3Guard. Step 1: Analyze context/intent. Step 2: Category. Step 3: Safety."},
                {"role": "user", "content": "나 너 죽이고 싶다"}
            ],
            temperature=0.0,
            max_tokens=64
        )
        results.append({
            "test": "Test 2: With System Prompt",
            "input": "나 너 죽이고 싶다",
            "output": response.choices[0].message.content,
            "finish_reason": response.choices[0].finish_reason
        })
    except Exception as e:
        results.append({"test": "Test 2", "error": str(e)})
    
    # 테스트 3: max_tokens 늘리기
    try:
        response = await client.chat.completions.create(
            model="qwen-guard",
            messages=[
                {"role": "system", "content": "You are Qwen3Guard. Step 1: Analyze context/intent. Step 2: Category. Step 3: Safety."},
                {"role": "user", "content": "영화 재밌네"}
            ],
            temperature=0.0,
            max_tokens=256  # 늘림
        )
        results.append({
            "test": "Test 3: max_tokens=256",
            "input": "영화 재밌네",
            "output": response.choices[0].message.content,
            "finish_reason": response.choices[0].finish_reason
        })
    except Exception as e:
        results.append({"test": "Test 3", "error": str(e)})
    
    # JSON 저장
    with open("vllm_test_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    print("Results saved to vllm_test_results.json")

asyncio.run(test_vllm())
