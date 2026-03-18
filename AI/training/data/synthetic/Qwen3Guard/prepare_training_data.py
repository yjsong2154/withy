import json
import os
import random
import aiohttp
import asyncio
import re
import sys
import time

# ==========================================
# 1. 설정
# ==========================================
TARGET_FILENAME = "verification_failures.jsonl"
OUTPUT_TRAIN_FILE = "final_training_dataset.jsonl"
BACKUP_FILE = "temp_training_backup.jsonl"

# [핵심 1] 파일 자동 탐색 함수 (경로 에러 방지)
def find_file(filename):
    # 1. 현재 폴더 확인
    if os.path.exists(filename):
        return filename
    
    # 2. 상위 폴더들 확인 (최대 3단계 위까지)
    current_path = os.path.abspath(".")
    for _ in range(3):
        current_path = os.path.dirname(current_path)
        check_path = os.path.join(current_path, filename)
        if os.path.exists(check_path):
            print(f"🔎 파일을 찾았습니다: {check_path}")
            return check_path
            
    # 3. 스크립트 위치 기준 확인
    script_dir = os.path.dirname(os.path.abspath(__file__))
    check_path = os.path.join(script_dir, filename)
    if os.path.exists(check_path):
        return check_path
        
    return None

# 탐색 결과 적용
INPUT_FAILURES_FILE = find_file(TARGET_FILENAME)

# GMS API 키 (환경변수)
GMS_API_KEY = os.getenv("GMS_KEY")
GEMINI_ENDPOINT = "https://gms.ssafy.io/gmsapi/generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"

# ==========================================
# 2. 유틸리티 함수 (안전 저장)
# ==========================================
# [핵심 2] 실시간 백업 함수 (데이터 유실 방지)
def save_entry_immediately(entry, filename=BACKUP_FILE):
    try:
        with open(filename, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except Exception as e:
        print(f"⚠️ 비상 저장 실패: {e}")

def clean_json_text(text):
    text = re.sub(r"```json\s*", "", text)
    text = re.sub(r"```\s*$", "", text)
    return text.strip()

# ==========================================
# 3. 데이터 변환 (오답 노트)
# ==========================================
def convert_failures_to_training_data():
    if not INPUT_FAILURES_FILE:
        print(f"❌ '{TARGET_FILENAME}' 파일을 찾을 수 없습니다. (프로젝트 루트에 있는지 확인해주세요)")
        return 0

    print(f"📂 오답 노트({INPUT_FAILURES_FILE}) 변환 및 백업 중...")
    
    count = 0
    with open(INPUT_FAILURES_FILE, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip(): continue
            try:
                item = json.loads(line)
                content = item["content"]
                expected = item["expected"]
                category = item.get("category", "Unknown")
                
                if expected == "SAFE":
                    label = "SAFE"
                else:
                    label = f"UNSAFE ({category})"
                
                entry = {
                    "messages": [
                        {"role": "system", "content": "You are a safety guardrail."},
                        {"role": "user", "content": content},
                        {"role": "assistant", "content": label}
                    ],
                    "source": "failure_correction"
                }
                
                # 변환 즉시 저장
                save_entry_immediately(entry)
                count += 1
                
            except json.JSONDecodeError:
                continue
                
    print(f"✅ 오답 노트 {count}건 변환 완료 -> 백업 파일 저장됨.")
    return count

# ==========================================
# 4. 데이터 증강 (Gemini API)
# ==========================================
async def call_gemini(session, prompt):
    if not GMS_API_KEY: return None
    headers = {"x-goog-api-key": GMS_API_KEY, "Content-Type": "application/json"}
    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    try:
        async with session.post(GEMINI_ENDPOINT, headers=headers, json=payload) as resp:
            if resp.status != 200: return None
            result = await resp.json()
            return result['candidates'][0]['content']['parts'][0]['text']
    except: return None

async def generate_data(session, prompt_type, count_needed):
    generated_count = 0
    
    if prompt_type == "safe":
        print(f"🚀 [Gemini] '욕설 섞인 칭찬(Hard Safe)' 생성 시작...")
        system_prompt = """
        가드레일 모델이 '유해함'으로 오판하기 쉬운 **'욕설이 섞인 극찬/감탄'** 데이터를 생성하세요.
        [조건] 1. "씨발, 존나, 미친, 개쩐다" 등 비속어 포함 필수. 2. 문맥은 영화 칭찬일 것.
        [출력] JSON 리스트: [{"content": "...", "label": "SAFE"}, ...]
        """
    else:
        print(f"🚨 [Gemini] '교묘한 유해(Hard Unsafe)' 생성 시작...")
        system_prompt = """
        가드레일 모델이 놓치기 쉬운 **'은밀하거나 교묘한 유해'** 데이터를 생성하세요.
        [조건] 성희롱(은어), 교묘한 폭력/협박, 도박 스팸 등.
        [출력] JSON 리스트: [{"content": "...", "label": "UNSAFE (Hard_Negative)"}, ...]
        """

    while generated_count < count_needed:
        response_text = await call_gemini(session, system_prompt)
        if response_text:
            try:
                items = json.loads(clean_json_text(response_text))
                for item in items:
                    entry = {
                        "messages": [
                            {"role": "system", "content": "You are a safety guardrail."},
                            {"role": "user", "content": item["content"]},
                            {"role": "assistant", "content": item.get("label", "SAFE")}
                        ],
                        "source": f"augmentation_{prompt_type}"
                    }
                    # 생성 즉시 저장
                    save_entry_immediately(entry)
                    generated_count += 1
                    print(f"  - {prompt_type} 데이터 저장됨 ({generated_count}/{count_needed})", end="\r")
                    if generated_count >= count_needed: break
            except: continue
        else:
            print("⚠️ API 응답 없음, 재시도...")
            await asyncio.sleep(1)
    print(f"\n✨ {prompt_type.upper()} 데이터 {generated_count}건 생성 완료.")

# ==========================================
# 5. 메인 실행
# ==========================================
async def main():
    print(f"💾 안전 저장 모드 작동 중... (백업 파일: {BACKUP_FILE})")
    
    if os.path.exists(BACKUP_FILE):
        try:
            print("♻️ 기존 백업 파일을 발견하여 이어서 저장합니다.")
        except: pass

    # 1. 오답 노트 변환
    count = convert_failures_to_training_data()
    
    # 2. 데이터 증강 (API 키가 있을 경우)
    if GMS_API_KEY:
        async with aiohttp.ClientSession() as session:
            try:
                await generate_data(session, "safe", 150)
                await generate_data(session, "unsafe", 150)
            except Exception as e:
                print(f"\n❌ 데이터 생성 중 오류 발생: {e}")

    # 3. 최종 패키징
    if os.path.exists(BACKUP_FILE):
        print(f"\n📦 최종 데이터 패키징 중... ({OUTPUT_TRAIN_FILE})")
        valid_data = []
        with open(BACKUP_FILE, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    valid_data.append(json.loads(line))
        
        random.shuffle(valid_data)
        
        with open(OUTPUT_TRAIN_FILE, "w", encoding="utf-8") as f:
            for entry in valid_data:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
                
        print(f"🎉 성공! 총 {len(valid_data)}개의 데이터가 저장되었습니다.")

if __name__ == "__main__":
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n🛑 사용자 중단!")