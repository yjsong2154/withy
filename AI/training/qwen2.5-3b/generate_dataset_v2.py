import os
import json
import random
import time
import asyncio
from typing import List, Optional, Literal
from dotenv import load_dotenv
import httpx
from pydantic import BaseModel, Field, ValidationError

# Load environment variables
# Load environment variables
# Script matches .env location
base_dir = os.path.dirname(os.path.abspath(__file__))
dotenv_path = os.path.join(base_dir, ".env")

if os.path.exists(dotenv_path):
    print(f"📄 Loading .env from: {dotenv_path}")
    load_dotenv(dotenv_path)
else:
    print(f"⚠️ Warning: .env file NOT found at {dotenv_path}")

GMS_KEY = os.getenv("GMS_KEY") 
GMS_ENDPOINT = "https://gms.ssafy.io/gmsapi/generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"

if not GMS_KEY:
    print(f"⚠️ GMS_KEY not found in env vars.")

# Output to training/qwen2.5-3b/data/...
data_dir = os.path.join(base_dir, "data")
os.makedirs(data_dir, exist_ok=True)
OUTPUT_FILE = os.path.join(data_dir, "synthetic_dataset_v2.jsonl")
TARGET_COUNT = 1000  # Optimized Target (Token Efficient)

# Diversity Configuration
# GENRES updated to match service_c/data/genres.json
GENRES = [
    "SF", "SF & 판타지", "가족", "공포", "기타", "뉴스", "다큐멘터리", 
    "드라마", "로맨스", "리얼리티", "미스터리", "범죄", "서부", "스릴러", 
    "애니메이션", "액션", "액션 & 어드벤처", "연속극", "음악", "전쟁 & 정치", 
    "코미디", "키즈", "토크쇼", "판타지"
]

THEMES = [
    "Revenge", "First Love", "Betrayal", "Secret Identity", "Underdog Success",
    "Family Secret", "Forbidden Love", "Survival", "Artificial Intelligence",
    "Time Loop", "Political Conspiracy", "Monster Hunt", "Treasure Hunt",
    "Ghost Story", "Supernatural Powers", "Epidemic", "War Hero", "Spy Mission",
    "Found Family", "Career Ambition", "Coming of Age", "Heist"
]

TONES = [
    "Dark & Gritty", "Lighthearted & Funny", "Sad & Melancholic", "Tense & Suspenseful",
    "Whimsical & Dreamy", "Fast-paced & Action-packed", "Psychological & Mind-bending",
    "Heartwarming & Touching", "Cynical & Satirical"
]

# Pydantic Model for Validation
class TrainingExample(BaseModel):
    context: str = Field(..., description="The movie/drama plot summary (Korean)")
    messages: List[str] = Field(..., description="List of chat messages (Korean)")
    label: Literal["SPOILER", "TROLLING", "SAFE"]
    sub_label: str
    reason: str

# Weighted Scenarios (Unsafe: 60%, Safe: 40%)
SCENARIO_WEIGHTS = {
    "SPOILER_REAL": 0.20,       # Unsafe
    "SPOILER_FAKE": 0.20,       # Unsafe (Trolling)
    "TROLLING_SMART": 0.20,     # Unsafe
    "PREDICTION": 0.20, # Safe
    "SAFE_CHAT": 0.20           # Safe
}

SYSTEM_INSTRUCTION = """
You are a creative writer generating training data for a Korean movie community AI moderator.
Your task is to generate realistic "Movie Plot" and "Chat Room Log" pairs in KOREAN.

## Role
- **Context:** A fake or real movie/drama plot summary (Korean).
- **Chat:** A conversation between 2-3 users (UserA, UserB, ...) about this content.
- **Goal:** Create data that matches the requested SCENARIO.

## Scenarios
1. **SPOILER_REAL**: Users intentionally reveal key plot twists present in the Context.
2. **SPOILER_FAKE**: Users spread FALSE endings not in the Context to confuse others. Treat as "TROLLING".
3. **TROLLING_SMART**: No profanity, but annoying behavior (spamming, "Why watch this trash", persistent negativity).
4. **SPOILER_PREDICTION**: Users guess what will happen ("I think he might die"). This is SAFE.
5. **SAFE_CHAT**: Normal passionate discussion, even if critical ("Acting was bad" is safe).

## Output Format (JSON List)
Strictly return a JSON List of objects matching this schema:
[
  {
    "context": "...",
    "messages": ["UserA: ...", "UserB: ..."],
    "label": "SPOILER" | "TROLLING" | "SAFE",
    "sub_label": "SPOILER_REAL",
    "reason": "..."
  }
]
"""

async def generate_batch(client: httpx.AsyncClient, batch_size=5):
    """
    Optimized Generation: 1 Context -> 5 Scenarios (Efficient Token Usage)
    Returns a list of 5 items sharing the same context but different labels.
    """
    if not GMS_KEY:
        print("❌ Skpping generation: No API Key.")
        return []

    # 1. Select ONE Seed for this batch
    g = random.choice(GENRES)
    t = random.choice(THEMES)
    Tn = random.choice(TONES)
    seed_str = f"[{g} + {t} + {Tn}]"
    
    # 2. Define fixed scenarios (One of each)
    scenarios = [
        "SPOILER_REAL", 
        "SPOILER_FAKE", 
        "TROLLING_SMART", 
        "SAFE_CHAT", 
        "SPOILER_PREDICTION"
    ]

    prompt = f"""
    You are a Data Generator. Create a synthetic dataset in KOREAN.
    
    **STEP 1: Generate ONE Movie/Drama Context**
    - Seed: {seed_str}
    - Length: 2-3 sentences.
    - Style: Realistic synopsis.

    **STEP 2: Generate 5 Chat Logs based on that SAME Context**
    - Create exactly one example for EACH of these categories:
      1. SPOILER_REAL (Explicitly reveals the ending/twist mentioned in Context)
      2. SPOILER_FAKE (Lies about the ending/twist, contradicting Context)
      3. TROLLING_SMART (Cynical, negative, 'Time waste', 'Don't watch', NO bad words)
      4. SAFE_CHAT (Positive review, acting, OST, general feelings)
      5. SPOILER_PREDICTION (Guessing what happens next, not a spoiler)

    **CRITICAL FORMAT**:
    - Output strictly a **JSON LIST** of 5 objects.
    - Each object must have:
      - "context": (The SAME context string for all 5 items)
      - "messages": ["UserA: ...", "UserB: ..."] (Unique chat for that scenario)
      - "label": "SAFE" | "SPOILER" | "TROLLING"
      - "sub_label": (The specific category name from above)
      - "reason": (Short explanation)
    
    - **NO** newlines (\\n) inside JSON strings. Escape them.
    - Korean language ONLY.
    """
    
    headers = {
        "x-goog-api-key": GMS_KEY,

        "Content-Type": "application/json"
    }
    
    # Combine System Instruction relative to User Prompt (Simulation)
    # Gemini API structure: contents -> parts -> text
    payload = {
        "contents": [
            {
                "parts": [{"text": SYSTEM_INSTRUCTION + "\n\n" + prompt}]
            }
        ],
        "generationConfig": {
            "temperature": 0.9,
            "maxOutputTokens": 4096 
        }
    }

    try:
        response = await client.post(GMS_ENDPOINT, headers=headers, json=payload, timeout=60.0)
        
        if response.status_code != 200:
            print(f"⚠️ API Error: {response.text}")
            return []

        result = response.json()
        raw_text = result['candidates'][0]['content']['parts'][0]['text']
        
        # robust cleaning
        clean_text = raw_text.replace("```json", "").replace("```", "").strip()
        
        # Try to find the JSON list
        start_idx = clean_text.find("[")
        end_idx = clean_text.rfind("]")
        
        if start_idx != -1 and end_idx != -1:
            clean_text = clean_text[start_idx:end_idx+1]
        
        try:
            data = json.loads(clean_text)
        except json.JSONDecodeError as e:
            print(f"⚠️ JSON Parse Error: {e}")
            print(f"Debug Raw: {clean_text[:200]}...") # Print first 200 chars
            return []
        
        valid_data = []
        for item in data:
            try:
                # Validation
                obj = TrainingExample(**item)
                valid_data.append(obj.model_dump())
            except ValidationError as ve:
                print(f"⚠️ Validation Failed: {ve}")
                
        return valid_data

    except Exception as e:
        print(f"Error generating batch: {e}")
        return []

def load_existing_hashes():
    hashes = set()
    if os.path.exists(OUTPUT_FILE):
        try:
            with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        try:
                            item = json.loads(line)
                            # Hash based on Context + First Message to ensure uniqueness
                            unique_str = item['context'] + item['messages'][0]
                            hashes.add(hash(unique_str))
                        except:
                            pass
        except Exception as e:
            print(f"⚠️ Error reading existing file: {e}")
            
    print(f"📦 Loaded {len(hashes)} existing items for deduplication.")
    return hashes

async def main():
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    seen_hashes = load_existing_hashes()
    
    print(f"🚀 Starting dataset generation (GMS REST API)... Target: {TARGET_COUNT}")
    
    async with httpx.AsyncClient() as client:
        while len(seen_hashes) < TARGET_COUNT:
            print(f"🚀 Generating batch... (Current: {len(seen_hashes)}/{TARGET_COUNT})")
            batch = await generate_batch(client, 3) # Batch size 3
            
            new_items_count = 0
            with open(OUTPUT_FILE, "a", encoding="utf-8") as f:
                for item in batch:
                    # Deduplication Check
                    unique_str = item['context'] + item['messages'][0]
                    item_hash = hash(unique_str)
                    
                    if item_hash not in seen_hashes:
                        f.write(json.dumps(item, ensure_ascii=False) + "\n")
                        seen_hashes.add(item_hash)
                        new_items_count += 1
            
            if new_items_count > 0:
                print(f"   Saved +{new_items_count} items (Total: {len(seen_hashes)})")
            else:
                print("   Duplicate batch skipped or empty.")
                
            await asyncio.sleep(1.0) # Rate limit friendly

    print(f"✅ Finished. Total: {len(seen_hashes)} examples saved to {OUTPUT_FILE}")

if __name__ == "__main__":
    asyncio.run(main())
