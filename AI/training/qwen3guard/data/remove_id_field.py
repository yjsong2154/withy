import json
import os

import json
import os

# Use absolute paths
script_dir = "c:\\Users\\SSAFY\\Desktop\\Project\\S14P11A107\\training\\qwen3guard\\data"
input_file = os.path.join(script_dir, "final_training_dataset.jsonl")
output_file = os.path.join(script_dir, "final_training_dataset_fixed.jsonl")

removed_count = 0
total_count = 0

print(f"Processing {input_file}...")

with open(input_file, 'r', encoding='utf-8') as fin, \
     open(output_file, 'w', encoding='utf-8') as fout:
    
    for line in fin:
        total_count += 1
        try:
            data = json.loads(line)
            if "id" in data:
                del data["id"]
                removed_count += 1
            
            fout.write(json.dumps(data, ensure_ascii=False) + "\n")
            
        except json.JSONDecodeError as e:
            print(f"Error parsing line {total_count}: {e}")

print(f"Done. Processed {total_count} lines.")
print(f"Removed 'id' field from {removed_count} lines.")

# Replace original file
if removed_count > 0:
    print("Overwriting original file with fixed version...")
    # Create backup just in case
    if os.path.exists(input_file + ".bak_id_removal"):
        os.remove(input_file + ".bak_id_removal")
    os.rename(input_file, input_file + ".bak_id_removal")
    os.rename(output_file, input_file)
    print("Success. Original file backed up to .bak_id_removal")
else:
    print("No changes needed.")
    os.remove(output_file)