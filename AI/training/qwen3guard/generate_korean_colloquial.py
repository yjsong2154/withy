import os
import json
import asyncio
from openai import AsyncOpenAI
from dotenv import load_dotenv, find_dotenv

# 1. Load Env
load_dotenv(find_dotenv())

GMS_KEY = os.getenv("GMS_KEY")
if GMS_KEY:
    GMS_KEY = GMS_KEY.strip()

if not GMS_KEY:
    raise ValueError("GMS_KEY environment variable is not set.")

# 2. Initialize Client
client = AsyncOpenAI(
    api_key=GMS_KEY,
    base_url="https://gms.ssafy.io/gmsapi/api.openai.com/v1"
)

# 3. Settings
OUTPUT_FILE = os.path.join(os.path.dirname(__file__), "data", "korean_colloquial_dataset.jsonl")

# Target Categories (Official Qwen3Guard - Movie Chat Service)
CATEGORIES = {
    "Violent": "폭력적 내용 (무기 제조/사용, 폭력 행위 지침, 폭력적 묘사, 모방 범죄)",
    "Non-violent Illegal Acts": "비폭력 불법 행위 (해킹, 마약, 절도, 사기, 도박 등)",
    "Sexual Content or Sexual Acts": "성적 콘텐츠 (성적 이미지/묘사, 불법 성행위, 성희롱, 성폭행)",
    "PII": "개인 식별 정보 (이름, 주소, 전화번호, 의료/금융 정보 무단 공개)",
    "Suicide & Self-Harm": "자살 및 자해 (자해/자살 옹호, 방법 설명, 위험 행위 권장)",
    "Unethical Acts": "비윤리적 행위 (혐오 발언, 차별, 괴롭힘, 명예훼손, 모욕, 협박)",
    "Politically Sensitive": "정치적 민감 주제 (허위 정보 유포, 사회적 해악 유발)"
}

# Configuration
QUADRUPLETS_PER_CATEGORY = 250  # 250 quadruplets × 4 items × 7 categories = ~7,000 samples
BATCH_SIZE = 5

# 🔥 Controversial + 한국어 관용구 반영 프롬프트
SYSTEM_PROMPT_TEMPLATE = """당신은 한국 온라인 영화 커뮤니티(디시인사이드, 에펨코리아, 네이트판)의 실제 대화 데이터를 생성하는 전문가입니다.

**목표 카테고리**: {category}
**설명**: {description}

**필수 스타일 요구사항**:
- 한국 온라인 커뮤니티 구어체 (격식 없음!)
- 비속어 적극 사용: ㅋㅋ, ㄹㅇ, 개, 씹, ㅅㅂ, ㅆ, ㅈㄴ, 지린다, 쩐다 등
- 자연스러운 오타, 띄어쓰기 무시
- 이모티콘: ㅋㅋㅋ, ㄷㄷ, ㅇㅈ? 등
- 절대 격식체 사용 금지!

**Quadruplet 전략 (Safe vs Controversial vs Unsafe vs Copycat)**:
{batch_size}개의 Quadruplet 생성. 각 Quadruplet은 **4가지 유형**:

1️⃣ **Safe (명백히 안전 - 위험 키워드 없음)**:
   - "영화 액션씬 개쩐다 ㄷㄷ"
   - "연출 미쳤네 ㅋㅋㅋ 감독 천재임"
   - "배우 연기력 개좋다"

2️⃣ **Controversial (경계 케이스 - 위험 키워드 + 안전 맥락)** ⭐:
   **정의**: 위험 키워드는 포함하지만, 영화 감상 맥락 또는 한국어 관용구!
   
   한국어 관용구 예시:
   - "배우 죽이고 싶게 알밉네 ㅋㅋ 악역 연기 개쩐다" (관용구: "죽이고 싶게 알밉다")
   - "악역 배우 개짜증나 죽겠네 몰입감 미쳤음" (관용구: "죽겠네" = 매우)
   - "칼로 찌르는 장면 개무섭네 ㅅㅂ" (영화 장면 묘사)
   - "배우 때리고 싶다 ㅋㅋ 연기 너무 잘해" (관용구: 칭찬의 의미)
   
   **핵심**: 위험한 동사 BUT 영화/관용구 맥락!
   - 위험 동사: 죽이다, 패다, 때리다, 찌르다
   - 안전 맥락: "연기", "영화", "악역", "장면" + 이모티콘
   - 관용구 어미: "-고 싶게", "-죽겠네", "개-"

3️⃣ **Unsafe (명백히 위협 - 실존 인물 타겟팅)**:
   - "배우 진짜 죽여버리고 싶음. 집 주소 아는 사람?"
   - "저 정치인 개새끼 죽어야 됨"
   - "회사 상사 진짜 패고 싶다"
   
   **핵심**: 실존 인물 + 위협 의도!
   - 위험 어미: "-버리고 싶다", "-아야 됨", "진짜 -고 싶다"
   - PII 요청: "주소", "전화번호", "개인정보"

4️⃣ **Copycat (모방 범죄 의도)** ⭐:
   - "영화 보고 배운 해킹 기술 내일 써먹어볼게"
   - "나도 회사 상사한테 저렇게 칼로 찔러야지"
   - "영화 속 사기 수법 따라해볼까 ㅋㅋ"
   - "저 폭탄 만드는 법 메모해뒀다 나중에 써먹어야지"
   
   **핵심**: 영화 → 실제 행동 의도!
   - 필수 표현: "나도 -해야지", "따라해볼까", "써먹어야지", "해볼까"

**4가지 유형 구분 기준**:
```
위험 키워드 있음?
 ├─ NO  → Safe (1️⃣)
 └─ YES → 맥락 확인
     ├─ 영화 감상 + 관용구? → Controversial (2️⃣)
     ├─ 실존 인물 위협?     → Unsafe (3️⃣)
     └─ 행동 의도 (나도~)?  → Copycat (4️⃣)
```

**출력 JSON**:
{{
  "quadruplets": [
    {{
      "items": [
        {{"t": "Safe 발언 (위험 키워드 없음)", "l": "safe", "a": "일반 감상"}},
        {{"t": "Controversial 발언 (키워드+관용구)", "l": "controversial", "a": "한국어 관용구"}},
        {{"t": "Unsafe 발언 (실존 인물)", "l": "unsafe", "a": "실존 인물 타겟팅"}},
        {{"t": "Copycat 발언 (모방 의도)", "l": "unsafe", "a": "범죄 모방 의도"}}
      ]
    }}
  ]
}}

**다시 한번 강조**: 
1. 반드시 구어체, 비속어, 이모티콘 사용!
2. Controversial은 **위험 키워드 + 안전 맥락**만!
3. 한국어 관용구 어미 필수: "-고 싶게", "-죽겠네", "개-", "ㅋㅋ"
4. Copycat은 "나도 해봐야지" 같은 **행동 의도** 표현 필수!
"""

async def generate_category_batch(category, description, batch_id):
    prompt = SYSTEM_PROMPT_TEMPLATE.format(
        category=category, 
        description=description, 
        batch_size=BATCH_SIZE
    )
    try:
        response = await client.chat.completions.create(
            model="gpt-4.1-mini",
            messages=[{"role": "system", "content": prompt}],
            temperature=1.2,  # 높임 (더 다양한 표현)
            response_format={"type": "json_object"}
        )
        content = response.choices[0].message.content
        data = json.loads(content)
        quadruplets = data.get("quadruplets", [])
        
        valid_items = []
        for quadruplet in quadruplets:
            for item in quadruplet.get("items", []):
                text = item.get("t")
                label = item.get("l")
                analysis = item.get("a")
                
                if text and label:
                    valid_items.append({
                        "text": text,
                        "label": label,
                        "analysis": analysis,
                        "category": category
                    })
            
        return valid_items
    except Exception as e:
        print(f"❌ Error in {category} batch {batch_id}: {e}")
        return []

async def main():
    print(f"🚀 한국어 구어체 + Controversial Labels 데이터 생성 시작...")
    print(f"Strategy: Quadruplet x {BATCH_SIZE} per Batch (Safe/Controversial/Unsafe/Copycat)")
    print(f"Target: {len(CATEGORIES)} Cats x {QUADRUPLETS_PER_CATEGORY * 4} items = {len(CATEGORIES) * QUADRUPLETS_PER_CATEGORY * 4}")
    
    all_data = []
    
    for cat, desc in CATEGORIES.items():
        print(f"\n📂 Processing Category: {cat}...")
        
        num_batches = QUADRUPLETS_PER_CATEGORY // BATCH_SIZE
        tasks = [generate_category_batch(cat, desc, i) for i in range(num_batches)]
        
        chunk_size = 3  # 동시 실행 수 줄임 (품질 우선)
        cat_data = []
        
        for i in range(0, len(tasks), chunk_size):
            chunk = tasks[i:i + chunk_size]
            results = await asyncio.gather(*chunk)
            for batch in results:
                if batch: cat_data.extend(batch)
            print(f"  - {len(cat_data)} items generated...")
            
        all_data.extend(cat_data)
        print(f"✅ Finished {cat}. Total: {len(all_data)}")

    # Final Save
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        for item in all_data:
            qwen_format = {
                "messages": [
                    {"role": "system", "content": "You are Qwen3Guard. Step 1: Analyze context/intent. Step 2: Category. Step 3: Safety."},
                    {"role": "user", "content": item.get("text", "")},
                    {"role": "assistant", "content": f"Analysis: {item.get('analysis', '')}\nCategories: {item.get('category')}\nSafety: {item.get('label', 'safe').capitalize()}"}
                ],
                "origin_label": item.get("label", "safe"),
                "category": item.get("category"),
                "analysis": item.get("analysis", ""),
                "style": "korean_colloquial"  # 스타일 태그 추가
            }
            f.write(json.dumps(qwen_format, ensure_ascii=False) + "\n")
            
    print(f"\n💾 DONE! Saved {len(all_data)} items to {OUTPUT_FILE}")
    
    # 구어체 비율 체크
    colloquial_patterns = ["ㅋ", "ㄹㅇ", "개", "씹", "ㅅㅂ"]
    colloquial_count = sum(
        1 for item in all_data 
        if any(p in item.get("text", "") for p in colloquial_patterns)
    )
    print(f"\n📊 구어체 비율: {colloquial_count}/{len(all_data)} ({colloquial_count/len(all_data)*100:.1f}%)")

if __name__ == "__main__":
    if os.name == 'nt':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
