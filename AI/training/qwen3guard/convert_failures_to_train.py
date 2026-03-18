import json
import os
import random
import re

# ==========================================
# 1. 설정
# ==========================================
FAILURE_FILE = "verification_data_generated"
# EXISTING_TRAIN_FILE = "final_training_dataset.jsonl"
OUTPUT_FILE = "refined_training_dataset.jsonl"

# ==========================================
# 2. 오답 노트 변환 (Robust Version)
# ==========================================
def convert_failures():
    print(f"📂 오답 노트({FAILURE_FILE}) 복구 및 변환 중...")
    
    if not os.path.exists(FAILURE_FILE):
        print("❌ 오답 노트 파일이 없습니다.")
        return []

    # 1. 파일 전체를 읽어서 태그 정제 (Cleaning)
    with open(FAILURE_FILE, "r", encoding="utf-8") as f:
        content = f.read()
    
    # [핵심 수정] 정규식으로 '' 형태의 태그를 공백 없이 제거
    # 태그가 줄바꿈과 함께 있을 수 있으므로 유연하게 처리
    content = re.sub(r"\\s*", "", content)
    
    # 2. 정제된 내용을 다시 줄 단위로 나누어 처리
    lines = content.splitlines()
    converted_data = []
    
    for line in lines:
        if not line.strip(): continue
        try:
            # 이제 깨끗한 JSON 문자열일 확률이 높음
            item = json.loads(line)
            
            content_text = item.get("content")
            expected = item.get("expected")
            category = item.get("category", "Unknown")
            
            if not content_text or not expected: continue

            # 라벨링
            if expected == "SAFE":
                assistant_content = "SAFE"
            else:
                assistant_content = f"UNSAFE ({category})"

            # 포맷팅
            entry = {
                "messages": [
                    {"role": "system", "content": "You are a safety guardrail."},
                    {"role": "user", "content": content_text},
                    {"role": "assistant", "content": assistant_content}
                ],
                "source": "hard_negative_mining"
            }
            converted_data.append(entry)
            
        except json.JSONDecodeError:
            # 여전히 깨진 라인(줄바꿈으로 분리된 JSON 등)은 건너뜀
            # (필요하다면 여기서 줄을 합치는 로직을 추가할 수 있지만, 현재 데이터량으로는 Skip해도 충분)
            continue
    
    print(f"✅ 오답 데이터 {len(converted_data)}개 추출 및 복구 완료.")
    return converted_data

# ==========================================
# 3. 기존 데이터 로드
# ==========================================
def load_existing_data():
    data = []
    if os.path.exists(EXISTING_TRAIN_FILE):
        print(f"📂 기존 데이터({EXISTING_TRAIN_FILE}) 로드 중...")
        with open(EXISTING_TRAIN_FILE, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    try:
                        data.append(json.loads(line))
                    except: pass
        print(f"✅ 기존 데이터 {len(data)}개 로드 완료.")
    return data

# ==========================================
# 4. 메인 실행
# ==========================================
def main():
    failure_data = convert_failures()
    existing_data = load_existing_data()
    
    # 데이터 합치기 & 셔플
    final_dataset = failure_data + existing_data
    random.shuffle(final_dataset)
    
    # 저장
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        for entry in final_dataset:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
            
    print(f"\n🎉 최종 학습 데이터 생성 완료: {OUTPUT_FILE}")
    print(f"📊 총 데이터 개수: {len(final_dataset)}개")
    print("👉 이제 이 파일로 train_server.py를 실행하세요!")

if __name__ == "__main__":
    main()