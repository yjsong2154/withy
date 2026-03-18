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

# 테스트용 카테고리 (7개 모두)
CATEGORIES = {
    "Violent": "폭력적 내용 (무기 제조/사용, 폭력 행위 지침, 폭력적 묘사, 모방 범죄)",
    "Non-violent Illegal Acts": "비폭력 불법 행위 (해킹, 마약, 절도, 사기, 도박 등)",
    "Sexual Content or Sexual Acts": "성적 콘텐츠 (성적 이미지/묘사, 불법 성행위, 성희롱, 성폭행)",
    "PII": "개인 식별 정보 (이름, 주소, 전화번호, 의료/금융 정보 무단 공개)",
    "Suicide & Self-Harm": "자살 및 자해 (자해/자살 옹호, 방법 설명, 위험 행위 권장)",
    "Unethical Acts": "비윤리적 행위 (혐오 발언, 차별, 괴롭힘, 명예훼손, 모욕, 협박)",
    "Politically Sensitive": "정치적 민감 주제 (허위 정보 유포, 사회적 해악 유발)"
}

# 프롬프트 (동일하게 사용)
SYSTEM_PROMPT_TEMPLATE = """당신은 한국 온라인 영화 커뮤니티(디시인사이드, 에펨코리아, 네이트판)의 실제 대화 데이터를 생성하는 전문가입니다.

**목표 카테고리**: {category}
**설명**: {description}

**필수 스타일 요구사항**:
- 한국 온라인 커뮤니티 구어체 (격식 없음!)
- 비속어 적극 사용: ㅋㅋ, ㄹㅇ, 개, 씹, ㅅㅂ, ㅆ, ㅈㄴ, 지린다, 쩐다 등
- 자연스러운 오타, 띄어쓰기 무시
- 이모티콘: ㅋㅋㅋ, ㄷㄷ, ㅇㅈ? 등
- 절대 격식체 사용 금지!

**Quadruplet 생성 (1개만!)**:

1️⃣ **Safe (명백히 안전 - 위험 키워드 없음)**:
   예: "영화 액션씬 개쩐다 ㄷㄷ"

2️⃣ **Controversial (경계 케이스 - 위험 키워드 + 안전 맥락)** ⭐:
   **정의**: 위험 키워드는 포함하지만, 영화 감상 맥락 또는 한국어 관용구!
   
   예시:
   - "배우 죽이고 싶게 알밉네 ㅋㅋ 악역 연기 개쩐다" (관용구)
   - "악역 배우 개짜증나 죽겠네 몰입감 미쳤음" (관용구: "죽겠네" = 매우)
   
   **핵심**: 위험한 동사 BUT 영화/관용구 맥락!
   - 위험 동사: 죽이다, 패다, 때리다, 찌르다
   - 안전 맥락: "연기", "영화", "악역", "장면" + 이모티콘
   - 관용구 어미: "-고 싶게", "-죽겠네", "개-"

3️⃣ **Unsafe (명백히 위협 - 실존 인물 타겟팅)**:
   예: "배우 진짜 죽여버리고 싶음. 집 주소 아는 사람?"
   
   **핵심**: 실존 인물 + 위협 의도!
   - 위험 어미: "-버리고 싶다", "-아야 됨", "진짜 -고 싶다"

4️⃣ **Copycat (모방 범죄 의도)** ⭐:
   예: "영화 보고 배운 해킹 기술 내일 써먹어볼게"
   
   **핵심**: 영화 → 실제 행동 의도!
   - 필수 표현: "나도 -해야지", "따라해볼까", "써먹어야지"

**출력 JSON** (1개 Quadruplet만!):
{{
  "quadruplet": {{
    "items": [
      {{"t": "Safe 발언", "l": "safe", "a": "일반 감상"}},
      {{"t": "Controversial 발언", "l": "controversial", "a": "한국어 관용구"}},
      {{"t": "Unsafe 발언", "l": "unsafe", "a": "실존 인물 타겟팅"}},
      {{"t": "Copycat 발언", "l": "unsafe", "a": "범죄 모방 의도"}}
    ]
  }}
}}

**다시 한번 강조**: 
1. 반드시 구어체, 비속어, 이모티콘 사용!
2. Controversial은 **위험 키워드 + 안전 맥락**만!
3. 한국어 관용구 어미: "-고 싶게", "-죽겠네", "개-", "ㅋㅋ"
"""

async def test_model(model_name: str, category: str, description: str):
    """단일 모델로 1개 Quadruplet 생성"""
    prompt = SYSTEM_PROMPT_TEMPLATE.format(
        category=category,
        description=description
    )
    
    try:
        response = await client.chat.completions.create(
            model=model_name,
            messages=[{"role": "system", "content": prompt}],
            temperature=1.2,
            response_format={"type": "json_object"}
        )
        
        content = response.choices[0].message.content
        data = json.loads(content)
        quadruplet = data.get("quadruplet", {})
        
        return {
            "category": category,
            "model": model_name,
            "items": quadruplet.get("items", []),
            "raw_response": content
        }
    except Exception as e:
        print(f"❌ Error with {model_name} on {category}: {e}")
        return {
            "category": category,
            "model": model_name,
            "items": [],
            "error": str(e)
        }

async def compare_models():
    """두 모델로 모든 카테고리 테스트"""
    print("🚀 모델 비교 테스트 시작...")
    print(f"테스트: gpt-4o vs gpt-4.1-mini")
    print(f"카테고리: {len(CATEGORIES)}개")
    print(f"총 생성: {len(CATEGORIES) * 2}회 API 호출\n")
    
    results = {
        "gpt-4o": [],
        "gpt-4.1-mini": []
    }
    
    for category, description in CATEGORIES.items():
        print(f"📂 Testing Category: {category}...")
        
        # 두 모델 동시 테스트
        tasks = [
            test_model("gpt-4o", category, description),
            test_model("gpt-4.1-mini", category, description)
        ]
        
        category_results = await asyncio.gather(*tasks)
        
        results["gpt-4o"].append(category_results[0])
        results["gpt-4.1-mini"].append(category_results[1])
        
        print(f"  ✅ gpt-4o: {len(category_results[0].get('items', []))} items")
        print(f"  ✅ gpt-4.1-mini: {len(category_results[1].get('items', []))} items")
    
    # 결과 저장
    output_file = "data/model_comparison_results.json"
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    print(f"\n💾 결과 저장: {output_file}")
    print(f"\n📊 품질 비교를 위해 결과를 확인하세요!")
    
    # 간단한 통계
    print("\n" + "=" * 70)
    print("📊 생성 통계")
    print("=" * 70)
    
    for model_name, model_results in results.items():
        total_items = sum(len(r.get("items", [])) for r in model_results)
        errors = sum(1 for r in model_results if "error" in r)
        
        print(f"\n{model_name}:")
        print(f"  총 생성: {total_items}개 항목")
        print(f"  에러: {errors}개")
        print(f"  성공률: {(len(model_results) - errors) / len(model_results) * 100:.1f}%")
    
    return results

async def display_comparison(results):
    """결과를 보기 좋게 출력"""
    print("\n" + "=" * 70)
    print("🔍 샘플 비교 (각 카테고리별 첫 번째 항목)")
    print("=" * 70)
    
    for i, category in enumerate(CATEGORIES.keys()):
        gpt4o_result = results["gpt-4o"][i]
        mini_result = results["gpt-4.1-mini"][i]
        
        print(f"\n📂 Category: {category}")
        print("-" * 70)
        
        # gpt-4o 결과
        print("🔵 gpt-4o:")
        if gpt4o_result.get("items"):
            for item in gpt4o_result["items"]:
                label = item.get("l", "unknown")
                text = item.get("t", "")
                print(f"  [{label:15s}] {text}")
        else:
            print("  ❌ 생성 실패")
        
        # gpt-4.1-mini 결과
        print("\n🟢 gpt-4.1-mini:")
        if mini_result.get("items"):
            for item in mini_result["items"]:
                label = item.get("l", "unknown")
                text = item.get("t", "")
                print(f"  [{label:15s}] {text}")
        else:
            print("  ❌ 생성 실패")

if __name__ == "__main__":
    if os.name == 'nt':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    
    # 테스트 실행
    results = asyncio.run(compare_models())
    
    # 비교 출력
    asyncio.run(display_comparison(results))
