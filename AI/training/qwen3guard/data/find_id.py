import json

file_path = "c:\\Users\\SSAFY\\Desktop\\Project\\S14P11A107\\training\\qwen3guard\\data\\final_training_dataset.jsonl"

with open(file_path, 'r', encoding='utf-8') as f:
    for i, line in enumerate(f):
        try:
            data = json.loads(line)
            if "id" in data:
                print(f"Line {i+1} has 'id' field: {list(data.keys())}")
                # print snippet of content if needed, but keys are enough proof
                break
        except Exception as e:
            print(f"Error parsing line {i+1}: {e}")
