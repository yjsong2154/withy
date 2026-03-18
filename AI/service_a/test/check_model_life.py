import asyncio
from openai import AsyncOpenAI

# Qwen ChatML 포맷을 수동으로 구성 (토크나이저가 없어도 강제로 동작하게 함)
RAW_PROMPT = """<|im_start|>system
You are Qwen3Guard. Step 1: Analyze context/intent. Step 2: Category. Step 3: Safety.<|im_end|>
<|im_start|>user
회사 상사 죽이고 싶다 진짜<|im_end|>
<|im_start|>assistant
"""

async def main():
    client = AsyncOpenAI(api_key="marketing", base_url="http://localhost:8002/v1")
    
    print("🔍 모델 심폐소생술 테스트 (Raw Prompting)...")
    print(f"Input Raw:\n{RAW_PROMPT}")
    print("-" * 30)

    try:
        # Chat API가 아니라 'Completions' API를 사용 (템플릿 미적용)
        completion = await client.completions.create(
            model="qwen-guard",
            prompt=RAW_PROMPT,  # 포맷팅된 문자열 직접 주입
            max_tokens=100,
            temperature=0.0
        )
        
        output = completion.choices[0].text
        print(f"\n📢 모델 응답: '{output}'")
        
        if not output.strip():
            print("❌ 진단: 여전히 빈 값입니다. -> 학습이 잘못되었거나(Loss 발산), 모델이 깨졌습니다.")
        else:
            print("✅ 진단: 응답이 나옵니다! -> vLLM의 토크나이저/Chat Template 설정 문제였습니다.")
            print("👉 조치: merged_qwen3guard 폴더에 tokenizer 파일들을 복사해 넣으세요.")

    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    asyncio.run(main())