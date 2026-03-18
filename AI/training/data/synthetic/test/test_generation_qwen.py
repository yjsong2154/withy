import sys
import os
import json

# Add parent directory to path to import sibling modules
current_dir = os.path.dirname(os.path.abspath(__file__))
qwen_scripts_dir = os.path.join(current_dir, '..', 'qwen', 'scripts')
sys.path.append(qwen_scripts_dir)

from gms_client import GMSClient
from generator import QwenScenarioGenerator

def run_test():
    # 1. Setup (Dependency Injection)
    client = GMSClient(model_name="gpt-5.2")
    generator = QwenScenarioGenerator(client) # Inject client into generator
    
    # 2. Target Movies (Test Dataset)
    movies = [
        "기생충 (Parasite)",
        "범죄도시 3 (The Roundup: No Way Out)",
        "서울의 봄 (12.12: The Day)",
        "명량 (The Admiral: Roaring Currents)",
        "부산행 (Train to Busan)",
        "오징어 게임 (Squid Game)",
        "더 글로리 (The Glory)",
        "아이언맨 (Iron Man)",
        "어벤져스: 엔드게임 (Avengers: Endgame)",
        "해리 포터와 마법사의 돌 (Harry Potter and the Sorcerer's Stone)"
    ]

    results = []
    
    print(f"Starting Test Generation for {len(movies)} movies...")

    for idx, movie in enumerate(movies):
        print(f"[{idx+1}/{len(movies)}] Generating chats for: {movie}")
        
        # 3. Use Shared Logic via Interface
        data = generator.create_batch(movie)
        
        if data:
            # 4. Save/Log Result
            entry = {
                "movie": movie,
                "generated_batch": data
            }
            results.append(entry)
            print(" -> Success")
        else:
            print(f" -> Failed to generate for {movie}")

    # 5. Save final report
    output_path = os.path.join(current_dir, 'test_result_10_movies.json')
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    print(f"\nTest Complete! Saved results to {output_path}")

if __name__ == "__main__":
    run_test()
