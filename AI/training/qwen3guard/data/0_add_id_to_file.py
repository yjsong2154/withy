import json

INPUT_FILE = "official_training_dataset.jsonl"
OUTPUT_FILE = "official_training_dataset_with_id.jsonl"

def add_ids():
    print("🆔 데이터셋에 영구 ID 부여 중...")
    with open(INPUT_FILE, 'r', encoding='utf-8') as infile, \
         open(OUTPUT_FILE, 'w', encoding='utf-8') as outfile:
        
        for i, line in enumerate(infile):
            try:
                item = json.loads(line)
                # 기존에 id가 없으면 새로 부여
                if 'id' not in item:
                    item['id'] = i
                outfile.write(json.dumps(item, ensure_ascii=False) + "\n")
            except json.JSONDecodeError:
                continue
                
    print(f"✅ 완료! '{OUTPUT_FILE}' 파일이 생성되었습니다.")
    print("이제부터는 이 파일을 사용하세요.")

if __name__ == "__main__":
    add_ids()