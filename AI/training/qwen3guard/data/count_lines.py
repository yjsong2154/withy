import json

print("데이터셋 라인 수 확인\n")

files = [
    'augmented_safe_final.jsonl',
    'official_training_dataset.jsonl', 
    'general_safe_dataset.jsonl'
]

for f in files:
    try:
        count = 0
        with open(f, 'r', encoding='utf-8') as file:
            for line in file:
                if line.strip():
                    count += 1
        print(f"{f}: {count} lines")
    except:
        print(f"{f}: NOT FOUND")
