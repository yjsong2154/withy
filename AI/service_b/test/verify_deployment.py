import json
import re
import requests
import time
import statistics
import asyncio
from typing import List, Dict

# Configuration
API_URL = "https://dino-granulocytic-lyda.ngrok-free.dev/api/v1/spoiler/check"
DATA_FILE = "training/qwen2.5-3b/data/val.jsonl"
MAX_ITEMS = 50  # Test first 50 items to save time

def parse_chat_log(chat_log_text: str) -> List[Dict]:
    """Parses standard chat log format into list of dicts."""
    messages = []
    lines = chat_log_text.strip().split('\n')
    for i, line in enumerate(lines):
        if ": " in line:
            user_id, content = line.split(": ", 1)
            messages.append({
                "id": f"msg_{i}",
                "user_id": user_id.strip(),
                "content": content.strip()
            })
    return messages

def parse_val_data(file_path: str):
    """Parses val.jsonl to extract Inputs and Ground Truth."""
    test_cases = []
    
    with open(file_path, 'r', encoding='utf-8') as f:
        for i, line in enumerate(f):
            if i >= MAX_ITEMS: break
            
            try:
                item = json.loads(line)
                user_content = item['messages'][1]['content']
                assistant_content = item['messages'][2]['content']
                
                # 1. Extract Context & Chat Log
                # Regex for [Movie Context] ... [Chat Log] ... matches
                match = re.search(r"\[Movie Context\]\s*(.*?)\s*\[Chat Log\]\s*(.*)", user_content, re.DOTALL)
                if not match:
                    # Alternative format check if needed, or skip
                    continue
                    
                movie_plot = match.group(1).strip()
                chat_log_text = match.group(2).strip()
                
                # Remove "Analyze this conversation." suffix if present
                chat_log_text = chat_log_text.replace("Analyze this conversation.", "").strip()

                parsed_messages = parse_chat_log(chat_log_text)
                
                # 2. Extract Ground Truth
                ground_truth_json = json.loads(assistant_content)
                ground_truth_label = ground_truth_json.get("classification")
                
                test_cases.append({
                    "movie_plot": movie_plot,
                    "messages": parsed_messages,
                    "ground_truth": ground_truth_label,
                    "full_item": item
                })
                
            except Exception as e:
                print(f"⚠️ Skipping line {i}: {e}")
                
    return test_cases

def run_test():
    print(f"🚀 Starting Deployment Verification")
    print(f"   Target: {API_URL}")
    print(f"   Data: {DATA_FILE}")
    print("-" * 50)
    
    test_cases = parse_val_data(DATA_FILE)
    print(f"✅ Loaded {len(test_cases)} test cases.")
    
    correct_count = 0
    latencies = []
    
    for idx, case in enumerate(test_cases):
        payload = {
            "movie_plot": case['movie_plot'],
            "party_id": f"test_party_{idx}",
            "messages": case['messages']
        }
        
        
        # 1. Measure Caching Time (Context Cache)
        cache_start = time.time()
        cache_url = API_URL.replace("/spoiler/check", "/context/cache")
        cache_payload = {"movie_plot": case['movie_plot']}
        
        try:
            requests.post(cache_url, json=cache_payload, timeout=90)
        except Exception as e:
            print(f"⚠️ Cache Failed: {e}")
            
        cache_latency = (time.time() - cache_start) * 1000 # ms

        # 2. Measure Inference Time (Spoiler Check)
        start_time = time.time()
        try:
            # Note: verify_deployment.py usually has API_URL ending in /spoiler/check
            response = requests.post(API_URL, json=payload, timeout=120)
            latency = (time.time() - start_time) * 1000 # ms
            latencies.append(latency)
            
            if response.status_code == 200:
                result = response.json()
                api_results = result.get("results", [])
                any_flagged = any(r.get("is_spoiler", False) for r in api_results)
                
                # GT Logic
                gt_label = case['ground_truth']
                expected_flag = (gt_label in ["SPOILER", "TROLLING"])
                
                is_correct = (any_flagged == expected_flag)
                if is_correct:
                    correct_count += 1
                    status_icon = "✅"
                else:
                    status_icon = "❌"
                 
                pred_label = "SPOILER/TROLL" if any_flagged else "SAFE"
                print(f"{status_icon} [{idx+1}/{len(test_cases)}] GT: {gt_label:<8} | Pred: {pred_label:<13} | Cache: {cache_latency:6.2f}ms | Infer: {latency:6.2f}ms")
                
            else:
                print(f"⚠️ [{idx+1}/{len(test_cases)}] HTTP {response.status_code}: {response.text}")

        except Exception as e:
            print(f"❌ [{idx+1}/{len(test_cases)}] Request Failed: {e}")
            
    # Summary
    if not latencies:
        print("No successful requests.")
        return

    accuracy = (correct_count / len(test_cases)) * 100
    avg_latency = statistics.mean(latencies)
    
    print("-" * 50)
    print(f"📊 Test Summary")
    print(f"   Accuracy: {accuracy:.2f}% ({correct_count}/{len(test_cases)})")
    print(f"   Avg Latency: {avg_latency:.2f}ms")
    print("-" * 50)

if __name__ == "__main__":
    run_test()
