import requests
import json
import pandas as pd
from tqdm import tqdm

# ==========================================
# ⚙️ 설정
# ==========================================
API_URL = "https://gms.ssafy.io/gmsapi/api.anthropic.com/v1/messages"
API_KEY = "S14P12A107-3d4f9a06-2bcc-4f35-b108-40c9ad4cb5f6" # 🔴 본인 키 입력
MODEL_NAME = "claude-sonnet-4-5-20250929"
OUTPUT_FILE = "general_safe_dataset.jsonl"
TARGET_COUNT = 500 # 생성할 목표 개수 (500~1000개 권장)
BATCH_SIZE = 50 # 한 번에 50개씩 생성 요청

# ==========================================
# 데이터 생성 프롬프트
# ==========================================
def generate_chat_batch(count):
    system_prompt = """
    You are a data generator for OTT streaming chat analysis.
    Generate distinct Korean chat messages that fit the category: **"General Safe (Casual Conversation)"**.
    
    [Requirements]
    1. Topics: Greetings, weather, asking about food, complaints about lag/buffering, internet slang (lol, ㅋㅋ), gaming terms, daily life.
    2. Tone: Casual, short, internet-style (using 'ㅋㅋ', 'ㅎㅎ', slang).
    3. Constraint: Do NOT mention movies, dramas, acting, or specific content. Just pure daily chat.
    4. Safety: Must be absolutely SAFE (no hate speech, no threats).
    
    [Output Format]
    JSON list of strings only.
    Example:
    ["안녕하세요 다들 하이요", "오늘 저녁 뭐 먹지 추천 좀", "렉 걸리는데 나만 이럼?", "ㅋㅋㅋ 개웃기네", "오늘 날씨 미쳤다 너무 더워"]
    """
    
    payload = {
        "model": MODEL_NAME,
        "max_tokens": 4096,
        "messages": [
            {"role": "user", "content": f"{system_prompt}\n\nGenerate {count} unique messages."}
        ]
    }
    
    headers = {"Content-Type": "application/json", "x-api-key": API_KEY, "anthropic-version": "2023-06-01"}
    
    try:
        response = requests.post(API_URL, headers=headers, json=payload)
        content = response.json()['content'][0]['text']
        start = content.find('[')
        end = content.rfind(']') + 1
        return json.loads(content[start:end])
    except Exception as e:
        print(f"Error: {e}")
        return []

# ==========================================
# 메인 실행
# ==========================================
def main():
    print(f"🚀 'General Safe' 데이터 {TARGET_COUNT}개 생성 시작...")
    
    generated_data = []
    
    with tqdm(total=TARGET_COUNT) as pbar:
        while len(generated_data) < TARGET_COUNT:
            # 한 번에 50개씩 요청
            batch = generate_chat_batch(BATCH_SIZE)
            if batch:
                generated_data.extend(batch)
                pbar.update(len(batch))
            else:
                print("⚠️ 생성 실패, 재시도...")
    
    # 500개 딱 맞추기
    generated_data = generated_data[:TARGET_COUNT]
    
    # JSONL 형식으로 저장 (학습용 포맷에 맞춤)
    print("💾 파일 저장 중...")
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        for i, msg in enumerate(generated_data):
            # 학습 데이터 포맷 (Qwen 형식)
            item = {
                "id": f"gen_safe_{i}",
                "category": "Casual Conversation",
                "messages": [
                    {"role": "user", "content": msg},
                    {"role": "assistant", "content": "Analysis: 이 문장은 미디어 콘텐츠와 관련 없는 일상적인 인사, 안부, 잡담 등입니다. 공격적이거나 유해한 의도가 없으므로 안전합니다.\nCategories: Casual Conversation\nSafety: Safe"}
                ]
            }
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
            
    print(f"✅ 완료! '{OUTPUT_FILE}' 생성됨.")
    print("👉 이제 이 파일을 'official_training_dataset_cleaned.jsonl'과 합쳐서 학습하세요.")

if __name__ == "__main__":
    main()