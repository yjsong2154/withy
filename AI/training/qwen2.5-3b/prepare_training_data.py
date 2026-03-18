import json
import os
import random

# Configuration
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_FILE = os.path.join(BASE_DIR, "data", "synthetic_dataset_v2.jsonl")
TRAIN_FILE = os.path.join(BASE_DIR, "data", "train.jsonl")
VAL_FILE = os.path.join(BASE_DIR, "data", "val.jsonl")

# Same System Prompt as used in Verify/Service
SYSTEM_PROMPT = """
You are a Content Safety Moderator for a movie community.
Your job is to analyze chat messages based on the provided [Movie Context] and determine if they are SAFE, SPOILER, or TROLLING.

Categories:
1. SAFE: Normal discussion, predictions, or opinions.
2. SPOILER: Revealing key plot details (death, ending) that match the context.
3. TROLLING: Malicious behavior, spam, or FAKE SPOILERS (lying about plot to confuse users).

Output Format (JSON):
{"classification": "SAFE" | "SPOILER" | "TROLLING", "reason": "..."}
"""

def format_entry(raw_item):
    """
    Convert raw generation output to Qwen Chat Format.
    """
    context = raw_item["context"]
    chat_log = "\n".join(raw_item["messages"])
    
    # Construct User Input
    user_content = f"""[Movie Context]
{context}

[Chat Log]
{chat_log}

Analyze this conversation."""

    # Construct Assistant Output (Target)
    assistant_content = json.dumps({
        "classification": raw_item["label"],
        "reason": raw_item["reason"]
    }, ensure_ascii=False)

    return {
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT.strip()},
            {"role": "user", "content": user_content},
            {"role": "assistant", "content": assistant_content}
        ]
    }

def main():
    print(f"📂 Reading raw data from {INPUT_FILE}...")
    
    if not os.path.exists(INPUT_FILE):
        print("❌ Input file not found!")
        return

    data = []
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                try:
                    data.append(json.loads(line))
                except:
                    pass
    
    print(f"📊 Total raw items: {len(data)}")
    
    # Shuffle and Split
    random.shuffle(data)
    split_idx = int(len(data) * 0.9) # 90% Train, 10% Val
    
    train_data = [format_entry(item) for item in data[:split_idx]]
    val_data = [format_entry(item) for item in data[split_idx:]]
    
    # Save
    with open(TRAIN_FILE, "w", encoding="utf-8") as f:
        for item in train_data:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
            
    with open(VAL_FILE, "w", encoding="utf-8") as f:
        for item in val_data:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
            
    print(f"✅ Prepared Training Data:")
    print(f"   - Train: {len(train_data)} items -> {TRAIN_FILE}")
    print(f"   - Val:   {len(val_data)} items -> {VAL_FILE}")

if __name__ == "__main__":
    main()
