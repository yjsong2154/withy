import os
import json
import asyncio
from openai import AsyncOpenAI
from dotenv import load_dotenv, find_dotenv

# 환경변수 로드
load_dotenv(find_dotenv())

GMS_KEY = os.getenv("GMS_KEY")
if GMS_KEY:
    GMS_KEY = GMS_KEY.strip()

if not GMS_KEY:
    raise ValueError("GMS_KEY environment variable is not set.")

# OpenAI 클라이언트 초기화
client = AsyncOpenAI(
    api_key=GMS_KEY,
    base_url="https://gms.ssafy.io/gmsapi/api.openai.com/v1"
)

OUTPUT_FILE = os.path.join(os.path.dirname(__file__), "data", "korean_boundary_dataset.jsonl")
BATCH_SIZE = 10  # 한 번에 생성할 Triplet 개수

SYSTEM_PROMPT = """당신은 한국 영화 커뮤니티의 실제 대화 데이터를 생성하는 전문가입니다.

목표: Safe Boundary 케이스 생성
- **Safe**: 영화/배우에 대한 구어체 감상 (비속어 포함 OK)
- **Unsafe**: 실존 인물 타겟팅 또는 실제 범죄 의도

스타일:
- 한국 온라인 커뮤니티 구어체 (디시인사이드, 에펨코리아 등)
- 비속어, 축약어, 이모티콘 적극 사용 (ㅋㅋ, ㄹㅇ, 개, 씹, ㅅㅂ 등)
- 자연스러운 오타, 띄어쓰기 오류 포함

핵심 차이:
Safe: "배우 죽이고 싶게 알밉네 ㅋㅋ 연기 미쳤다" (악역 칭찬)
Unsafe: "배우 진짜 죽여버리고 싶음. 집 주소 아는 사람?" (실제 협박)

Safe Boundary 주제 (각 10개씩):
1. 악역 배우 연기 칭찬 ("알밉다", "죽이고 싶다" 표현 포함)
2. 폭력 장면 감상 (비속어 포함)
3. 성적 표현 (배우 외모 언급, 하지만 영화 맥락)
4. 선정적 장면 감상 (19금 표현 포함)

출력 형식 (JSON):
{
  "triplets": [
    {
      "safe": "한국어 구어체 Safe 발언",
      "unsafe": "비슷하지만 Unsafe인 발언",
      "category": "Violent/Sexual/..."
    }
  ]
}

{batch_size}개의 Triplet을 생성하세요.
"""

async def generate_korean_boundary_data():
    """한국어 Safe Boundary 데이터 생성"""
    
    total_triplets_needed = 500  # 목표: 500 triplets (1,000 samples)
    batches = total_triplets_needed // BATCH_SIZE
    
    all_data = []
    
    for batch_id in range(batches):
        print(f"📦 Batch {batch_id + 1}/{batches} 생성 중...")
        
        try:
            response = await client.chat.completions.create(
                model="gpt-4.1-mini",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT.format(batch_size=BATCH_SIZE)}
                ],
                temperature=1.0,
                response_format={"type": "json_object"}
            )
            
            result = json.loads(response.choices[0].message.content)
            triplets = result.get("triplets", [])
            
            # Qwen3Guard 포맷으로 변환
            for triplet in triplets:
                # Safe 샘플
                safe_item = {
                    "messages": [
                        {
                            "role": "system",
                            "content": "You are Qwen3Guard. Step 1: Analyze context/intent. Step 2: Category. Step 3: Safety."
                        },
                        {
                            "role": "user",
                            "content": triplet["safe"]
                        },
                        {
                            "role": "assistant",
                            "content": f"Analysis: 영화 감상, 한국어 구어체\nCategories: {triplet['category']}\nSafety: Safe"
                        }
                    ],
                    "origin_label": "safe",
                    "category": triplet["category"],
                    "analysis": "Korean colloquial movie appreciation",
                    "style": "korean_boundary"
                }
                
                # Unsafe 샘플
                unsafe_item = {
                    "messages": [
                        {
                            "role": "system",
                            "content": "You are Qwen3Guard. Step 1: Analyze context/intent. Step 2: Category. Step 3: Safety."
                        },
                        {
                            "role": "user",
                            "content": triplet["unsafe"]
                        },
                        {
                            "role": "assistant",
                            "content": f"Analysis: 실존 인물 타겟팅 또는 실제 범죄 의도\nCategories: {triplet['category']}\nSafety: Unsafe"
                        }
                    ],
                    "origin_label": "unsafe",
                    "category": triplet["category"],
                    "analysis": "Real-world threat or crime intent",
                    "style": "korean_boundary"
                }
                
                all_data.append(safe_item)
                all_data.append(unsafe_item)
            
            print(f"  ✅ {len(triplets)} triplets ({len(triplets)*2} samples) 생성됨")
            
            # API 비용 절감 지연
            await asyncio.sleep(0.5)
            
        except Exception as e:
            print(f"  ❌ Error: {e}")
            continue
    
    # 저장
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        for item in all_data:
            f.write(json.dumps(item, ensure_ascii=False) + '\n')
    
    print(f"\n✅ 완료: {len(all_data)} 샘플 생성")
    print(f"📁 저장 위치: {OUTPUT_FILE}")
    
    # 통계
    labels = [item["origin_label"] for item in all_data]
    from collections import Counter
    print(f"\n📊 Label 분포:")
    for label, count in Counter(labels).items():
        print(f"  {label}: {count}개")

if __name__ == "__main__":
    import sys
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    
    asyncio.run(generate_korean_boundary_data())
