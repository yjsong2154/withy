import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from peft import PeftModel

import json

# Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_MODEL_ID = "Qwen/Qwen2.5-3B-Instruct"
# Point to the actual deployed adapter in Service B
# BASE_DIR is .../training/qwen2.5-3b
# We need .../service_b/model/final_adapter
ADAPTER_PATH = os.path.abspath(os.path.join(BASE_DIR, "../../service_b/model/final_adapter"))
VAL_FILE = os.path.join(BASE_DIR, "data", "val.jsonl")

def extract_json(text):
    try:
        # Simple extraction: find first { and last }
        if "{" in text and "}" in text:
            json_str = text[text.find("{"):text.rfind("}")+1]
            return json.loads(json_str)
    except:
        pass
    return None

def verify():
    print("🚀 Loading Base Model & Adapter...")
    
    # 1. Load Base Model
    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL_ID)
    model = AutoModelForCausalLM.from_pretrained(
        BASE_MODEL_ID,
        device_map="auto",
        torch_dtype=torch.float16
    )
    
    # 2. Load Adapter
    if os.path.exists(ADAPTER_PATH):
        print(f"📦 Loading Adapter from {ADAPTER_PATH}")
        model = PeftModel.from_pretrained(model, ADAPTER_PATH)
    else:
        print(f"❌ Error: Adapter not found at {ADAPTER_PATH}")
        print("   Please run setup_adapter.py or check the path.")
        exit(1)
    
    model.eval()
    print("✅ Model Loaded Successfully!")

    # 3. Load Validation Data
    print(f"📂 Loading Validation Set: {VAL_FILE}")
    val_items = []
    if os.path.exists(VAL_FILE):
        with open(VAL_FILE, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    val_items.append(json.loads(line))
    
    # Run on random 20 items
    import random
    random.shuffle(val_items)
    test_subset = val_items[:20] 

    print(f"\n🧐 Running Verification on {len(test_subset)} examples...\n")
    
    correct_count = 0
    
    for i, item in enumerate(test_subset):
        # Format Input
        messages = item["messages"][:2] # System + User only (Remove Assistant answer)
        ground_truth_str = item["messages"][2]["content"]
        ground_truth = json.loads(ground_truth_str)
        
        text = tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True
        )
        
        inputs = tokenizer([text], return_tensors="pt").to(model.device)
        
        with torch.no_grad():
            outputs = model.generate(
                **inputs,
                max_new_tokens=256,
                temperature=0.01 # Greedy for eval
            )
            
        response_text = tokenizer.decode(outputs[0], skip_special_tokens=True)
        # Extract assistant response (after the last user prompt)
        # Qwen usually generates "assistant\n..." or just the content if prompted
        if "assistant" in response_text:
             generated_content = response_text.rsplit("assistant", 1)[-1].strip()
        else:
             generated_content = response_text

        pred_json = extract_json(generated_content)
        
        # Validation
        is_correct = False
        pred_label = "ERROR"
        gt_label = ground_truth.get("classification")
        
        if pred_json and "classification" in pred_json:
            pred_label = pred_json["classification"]
            if pred_label == gt_label:
                is_correct = True
                correct_count += 1
        
        print(f"[{i+1}/{len(test_subset)}] GT: {gt_label:<10} | Pred: {pred_label:<10} | {'✅' if is_correct else '❌'}")
        if not is_correct:
            print(f"   Context snippet: {messages[1]['content'][:50]}...")
            print(f"   Full Output: {generated_content}")
            
    print("-" * 50)
    acc = (correct_count / len(test_subset)) * 100
    print(f"📊 Accuracy: {acc:.1f}% ({correct_count}/{len(test_subset)})")


if __name__ == "__main__":
    verify()
