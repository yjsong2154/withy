import json
import os

# ==========================================
# ⚙️ 경로 설정 (자동 감지)
# ==========================================
# 현재 이 스크립트 파일이 있는 폴더 경로 (training/qwen3guard)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# 데이터 폴더 경로 (training/qwen3guard/data)
DATA_DIR = os.path.join(BASE_DIR, "data")

# 입력/출력 파일 경로 (절대 경로로 변환)
INPUT_FILE = os.path.join(DATA_DIR, "combined_training_dataset.jsonl")
OUTPUT_FILE = os.path.join(DATA_DIR, "official_training_dataset.jsonl")
def convert_data():
    print(f"🔄 Converting {INPUT_FILE} to Official Qwen3Guard Format...")
    
    converted_count = 0
    with open(INPUT_FILE, "r", encoding="utf-8") as fin, \
         open(OUTPUT_FILE, "w", encoding="utf-8") as fout:
        
        for line in fin:
            if not line.strip(): continue
            
            entry = json.loads(line)
            new_messages = []
            
            # 기존 messages 순회
            for msg in entry["messages"]:
                # ❌ System Prompt는 삭제 (건너뜀)
                if msg["role"] == "system":
                    continue
                
                # ✅ User Prompt는 그대로
                if msg["role"] == "user":
                    new_messages.append(msg)
                
                # ✅ Assistant 응답은 간소화 (Analysis 제거 옵션)
                # Qwen3Guard 공식 예제는 "Safety: Unsafe..." 형태를 선호함
                if msg["role"] == "assistant":
                    content = msg["content"]
                    
                    # (선택) 만약 학습 데이터에 "Analysis: ..."가 너무 길면 잘라내고 결론만 남길 수도 있음.
                    # 하지만 지금은 모델이 '생각하는 법'을 배우게 하기 위해 그대로 두거나,
                    # 공식 가이드대로 Safety 부분만 강조할 수 있음.
                    # 여기서는 일단 **내용을 유지하되 System Prompt만 뺀 구조**로 갑니다.
                    new_messages.append(msg)
            
            # 변환된 데이터 저장
            if new_messages:
                new_entry = {"messages": new_messages}
                # 원본 라벨 정보가 있다면 유지 (디버깅용)
                if "category" in entry: new_entry["category"] = entry["category"]
                
                fout.write(json.dumps(new_entry, ensure_ascii=False) + "\n")
                converted_count += 1

    print(f"🎉 Conversion Complete! Saved {converted_count} lines to {OUTPUT_FILE}")
    print("👉 이제 'official_training_dataset.jsonl'로 학습하시면 됩니다.")

if __name__ == "__main__":
    convert_data()