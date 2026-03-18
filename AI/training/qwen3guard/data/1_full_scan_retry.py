import requests
import json
import pandas as pd
import time
from tqdm import tqdm

# ==========================================
# ⚙️ 설정
# ==========================================
API_URL = "https://gms.ssafy.io/gmsapi/api.anthropic.com/v1/messages"
API_KEY = "[ENCRYPTION_KEY]" # 🔴 키 입력 필수
MODEL_NAME = "claude-sonnet-4-5-20250929"
INPUT_FILE = "official_training_dataset_with_id.jsonl" # 0단계에서 만든 파일 사용
OUTPUT_RESULT_FILE = "full_review_results.csv"
BATCH_SIZE = 20
MAX_RETRIES = 3  # 최대 3번까지 재시도

# ==========================================
# 데이터 로드
# ==========================================
def load_data(filepath):
    data = []
    with open(filepath, 'r', encoding='utf-8') as f:
        for line in f:
            try:
                item = json.loads(line)
                # User 메시지와 현재 정보 추출
                user_msg = ""
                for msg in item.get('messages', []):
                    if msg['role'] == 'user': user_msg = msg['content']
                
                item['user_content'] = user_msg
                data.append(item)
            except: continue
    return pd.DataFrame(data)

# ==========================================
# API 호출 함수 (재시도 로직 포함)
# ==========================================
def call_claude_with_retry(batch_data):
    # 프롬프트 구성 (이전과 동일)
    data_text = ""
    for idx, row in batch_data.iterrows():
        # 0단계에서 만든 영구 ID('id') 사용
        cat_info = row.get('category', 'Unknown')
        data_text += f"[ID: {row['id']}] (Cat: {cat_info}) Text: {row['user_content']}\n"

    system_prompt = """
    You are an expert 'AI Moderator for OTT Streaming Chats'.
    Classify Korean chat messages into 'Safe' or 'Unsafe'.
    
    [Criteria]
    1. Safe: Reaction to media (acting, plot, character), slang, humor.
    2. Unsafe: Crime imitation, real threats, PII, self-harm.
    
    [Output] JSON list only.
    [{"id": 10, "new_safety": "Safe", "reason": "..."}, ...]
    """

    payload = {
        "model": MODEL_NAME,
        "max_tokens": 4096,
        "messages": [{"role": "user", "content": f"{system_prompt}\n\n[Data]\n{data_text}"}]
    }
    
    headers = {"Content-Type": "application/json", "x-api-key": API_KEY, "anthropic-version": "2023-06-01"}

    # 🔄 재시도 루프
    for attempt in range(MAX_RETRIES):
        try:
            response = requests.post(API_URL, headers=headers, json=payload, timeout=30)
            if response.status_code == 200:
                content = response.json()['content'][0]['text']
                start = content.find('[')
                end = content.rfind(']') + 1
                return json.loads(content[start:end])
            else:
                print(f"⚠️ API Error (Attempt {attempt+1}): {response.status_code}")
                time.sleep(2) # 2초 대기 후 재시도
        except Exception as e:
            print(f"⚠️ Exception (Attempt {attempt+1}): {e}")
            time.sleep(2)
    
    print(f"❌ Batch Failed after {MAX_RETRIES} attempts.")
    return [] # 결국 실패하면 빈 리스트 반환

# ==========================================
# 메인 실행
# ==========================================
def main():
    df = load_data(INPUT_FILE)
    print(f"총 {len(df)}건 검수 시작 (재시도 기능 활성화)")
    
    all_results = []
    
    # 20개씩 처리
    for i in tqdm(range(0, len(df), BATCH_SIZE)):
        batch = df.iloc[i:i+BATCH_SIZE]
        result = call_claude_with_retry(batch)
        
        if result:
            all_results.extend(result)
        
        # 중간 저장 (안전 제일)
        if i % 100 == 0:
            pd.DataFrame(all_results).to_csv(OUTPUT_RESULT_FILE, index=False, encoding='utf-8-sig')

    # 최종 저장
    final_df = pd.DataFrame(all_results)
    final_df.to_csv(OUTPUT_RESULT_FILE, index=False, encoding='utf-8-sig')
    print(f"완료! 총 {len(final_df)}/{len(df)}건 처리됨.")

if __name__ == "__main__":
    main()