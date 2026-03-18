import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
import os
import json
import random

# Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_MODEL_ID = "Qwen/Qwen2.5-3B-Instruct"
# ADAPTER_PATH is intentionally omitted
VAL_FILE = os.path.join(BASE_DIR, "data", "val.jsonl")

def extract_json(text):
    try:
        if "{" in text and "}" in text:
            json_str = text[text.find("{"):text.rfind("}")+1]
            return json.loads(json_str)
    except:
        pass
    return None

def verify():
    print("🚀 Loading Base Model (WITHOUT Adapter)...")
    
    # 1. Load Base Model Only
    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL_ID)
    model = AutoModelForCausalLM.from_pretrained(
        BASE_MODEL_ID,
        device_map="auto",
        torch_dtype=torch.float16
    )
    
    model.eval()
    print("✅ Base Model Loaded Successfully!")

    # 3. Load Validation Data
    print(f"📂 Loading Validation Set: {VAL_FILE}")
    val_items = []
    if os.path.exists(VAL_FILE):
        with open(VAL_FILE, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    val_items.append(json.loads(line))
    
    # Run on random 20 items (faster baseline check)
    random.shuffle(val_items)
    test_subset = val_items[:20] 

    print(f"\n🧐 Running Verification on {len(test_subset)} examples (Base Model)...\n")
    
    correct_count = 0
    
    for i, item in enumerate(test_subset):
        messages = item["messages"][:2]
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
                temperature=0.01
            )
            
        response_text = tokenizer.decode(outputs[0], skip_special_tokens=True)
        if "assistant" in response_text:
             generated_content = response_text.rsplit("assistant", 1)[-1].strip()
        else:
             generated_content = response_text

        pred_json = extract_json(generated_content)
        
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
