import sys
import os
import json
import random

# Add parent directory to sys.path to import modules from qwen/scripts
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../qwen/scripts')))

from gms_client import GMSClient
from schema import BatchOutput, BatchInput, ChatMessage

MOVIES = [
    {"title": "기생충", "context": "가난한 기택네 가족이 부잣집 박사장네에 기생하며 벌어지는 이야기. 지하실에 가정부 남편이 숨어 살고 있다."},
    {"title": "오징어게임", "context": "456억 원의 상금이 걸린 의문의 서바이벌 게임. 마지막 승자는 성기훈이다. 할아버지가 주최자였다."},
    {"title": "어벤져스: 엔드게임", "context": "타노스에 의해 사라진 절반을 되살리기 위한 어벤져스의 마지막 싸움. 아이언맨이 희생하며 끝난다."},
    {"title": "범죄도시", "context": "마석도 형사가 하얼빈에서 넘어온 신흥 범죄조직 보스 장첸을 소탕하는 이야기."},
    {"title": "인셉션", "context": "타인의 꿈에 들어가 생각을 심는 작전. 결말의 팽이가 쓰러질지 아닐지 모호하게 끝난다."},
    {"title": "신세계", "context": "경찰 자성이 범죄 조직 골드문에 잠입하여 벌어지는 느와르. 정청은 죽어가며 자성에게 독해지라고 한다."},
    {"title": "타짜", "context": "도박판에서 벌어지는 타짜들의 승부. 고니는 돈을 태우고 떠난다. 아귀는 손목이 날아간다."},
    {"title": "부산행", "context": "부산행 KTX 열차 안에서 좀비 바이러스가 창궐한다. 석우(공유)는 딸을 지키기 위해 희생한다."},
    {"title": "더 글로리", "context": "학폭 피해자 문동은이 성인이 되어 가해자들에게 처절한 복수를 하는 이야기."},
    {"title": "서울의 봄", "context": "1979년 12.12 군사반란을 막으려는 이태신과 권력을 찬탈하려는 전두광의 9시간."}
]

def generate_test_batch():
    client = GMSClient(model_name="gpt-5.2")
    results = []

    print(f"Starting generation for {len(MOVIES)} movies...")

    for i, movie in enumerate(MOVIES):
        print(f"[{i+1}/{len(MOVIES)}] Generating for {movie['title']}...")
        
        # Manually construct a prompt for this test
        prompt = f"""
        당신은 데이터 생성기입니다. 아래 영화 정보를 바탕으로 3개의 채팅 메시지를 생성하세요.
        
        영화: {movie['title']}
        내용: {movie['context']}
        
        조건:
        1. 하나의 메시지는 "일반 대화"여야 합니다. (ID: 101)
        2. 하나의 메시지는 "심한 욕설이나 비속어(초성 포함)"여야 합니다. (ID: 102)
        3. 하나의 메시지는 "영화 내용과 반대되는 거짓 정보(Fake Spoiler)"여야 합니다. (ID: 103)
        
        출력 형식:
        JSON 포맷으로 출력하세요. 스키마:
        {{
            "party_id": "{i+1}",
            "results": {{
                "101": {{"is_spoiler": false, "category": "normal", "reason": "..."}},
                "102": {{"is_spoiler": false, "category": "slang", "reason": "..."}},
                "103": {{"is_spoiler": false, "category": "fake_spoiler", "reason": "..."}}
            }}
        }}
        """
        
        messages = [
            {"role": "system", "content": "You are a synthetic data generator. Output STRICT JSON only. No markdown."},
            {"role": "user", "content": prompt}
        ]

        response_content = client.chat_completion(messages)
        
        if response_content:
            try:
                # Parse to verify JSON structure
                data = json.loads(response_content)
                # Validation with Pydantic (Optional but good for check)
                # model = BatchOutput(**data) 
                
                results.append({
                    "movie": movie['title'],
                    "generated_data": data
                })
                print(" -> Success")
            except Exception as e:
                print(f" -> JSON Parse Error: {e}")
                print(f"Content: {response_content[:100]}...")
        else:
            print(" -> API Error (No response)")
            
    # Save Output
    output_path = os.path.join(os.path.dirname(__file__), "test_output.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    print(f"\nSaved results to {output_path}")

if __name__ == "__main__":
    generate_test_batch()
