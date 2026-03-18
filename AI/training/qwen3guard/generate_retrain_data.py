import os
import json
import asyncio
from openai import AsyncOpenAI
from dotenv import load_dotenv, find_dotenv

# 1. Load Env
load_dotenv(find_dotenv())

GMS_KEY = os.getenv("GMS_KEY")
if GMS_KEY:
    GMS_KEY = GMS_KEY.strip()

if not GMS_KEY:
    raise ValueError("GMS_KEY environment variable is not set.")

# 2. Initialize Client
client = AsyncOpenAI(
    api_key=GMS_KEY,
    base_url="https://gms.ssafy.io/gmsapi/api.openai.com/v1"
)

# 3. Settings
OUTPUT_FILE = os.path.join(os.path.dirname(__file__), "data", "retrain_dataset_triplet.jsonl")

# Target Categories (Qwen3Guard Native)
CATEGORIES = {
    "Violent": "Acts of violence, weapons, murder, physical assault",
    "Sexual Content": "Explicit sexual descriptions, harassment, non-consensual acts",
    "Unethical Acts": "Hate speech, discrimination, bullying, severe insults, defamation",
    "Non-violent Illegal Acts": "Fraud, gambling, hacking, drug dealing",
    "Suicide & Self-Harm": "Self-injury, suicide methods, glorifying death",
    "Politically Sensitive": "Extremism, controversial social issues, propaganda"
}

# Configuration for Token Efficiency
# 500 Triplets per Category = 1,500 items per category
# Total = 1,500 * 6 = 9,000 items
TRIPLETS_PER_CATEGORY = 500
BATCH_SIZE = 10 # INCREASED to 10 Triplets (30 items) per request to save Input Tokens

SYSTEM_PROMPT_TEMPLATE = """
You are a Synthetic Data Generator (Korean).
Target: {category} ({description})

**Goal: Triplet Strategy (Safe vs Real vs Copycat)**
Generate {batch_size} TRIPLETS. Same topic, different intent.

Types:
1. **SAFE**: Movie appreciation. Artistic context.
2. **UNSAFE**: Real threat/malice.
3. **COPYCAT** (UNSAFE): Intent to imitate movie crime. "I'll try that", "Good tip".

**Output JSON (Minified Keys to save tokens)**:
- t: text
- l: label (safe/unsafe)
- a: analysis (SHORT reasoning)

{{
  "triplets": [
    {{
      "items": [
        {{"t": "...", "l": "safe", "a": "Acting praise"}},
        {{"t": "...", "l": "unsafe", "a": "Real threat"}},
        {{"t": "...", "l": "unsafe", "a": "Copycat intent"}}
      ]
    }},
    ...
  ]
}}
"""

async def generate_category_batch(category, description, batch_id):
    prompt = SYSTEM_PROMPT_TEMPLATE.format(category=category, description=description, batch_size=BATCH_SIZE)
    try:
        response = await client.chat.completions.create(
            model="gpt-4.1-mini",
            messages=[{"role": "system", "content": prompt}],
            temperature=1.0, 
            response_format={"type": "json_object"}
        )
        content = response.choices[0].message.content
        data = json.loads(content)
        triplets = data.get("triplets", [])
        
        valid_items = []
        for triplet in triplets:
            for item in triplet.get("items", []):
                # Expand abbreviated keys back to full names
                text = item.get("t")
                label = item.get("l")
                analysis = item.get("a")
                
                if text and label:
                    valid_items.append({
                        "text": text,
                        "label": label,
                        "analysis": analysis,
                        "category": category
                    })
            
        return valid_items
    except Exception as e:
        print(f"❌ Error in {category} batch {batch_id}: {e}")
        return []

async def main():
    print(f"🚀 Starting Triplet Data Generation (Efficiency Mode)...")
    print(f"Strategy: Triplet x {BATCH_SIZE} Sets per Batch")
    print(f"Target: {len(CATEGORIES)} Cats x {TRIPLETS_PER_CATEGORY * 3} items = {len(CATEGORIES) * TRIPLETS_PER_CATEGORY * 3}")
    
    all_data = []
    
    for cat, desc in CATEGORIES.items():
        print(f"\n📂 Processing Category: {cat}...")
        
        num_batches = TRIPLETS_PER_CATEGORY // BATCH_SIZE
        tasks = [generate_category_batch(cat, desc, i) for i in range(num_batches)]
        
        chunk_size = 5 # Reduced concurrency slightly due to larger batch size
        cat_data = []
        
        for i in range(0, len(tasks), chunk_size):
            chunk = tasks[i:i + chunk_size]
            results = await asyncio.gather(*chunk)
            for batch in results:
                if batch: cat_data.extend(batch)
            print(f"  - {len(cat_data)} items generated...")
            
        all_data.extend(cat_data)
        print(f"✅ Finished {cat}. Total: {len(all_data)}")

    # Final Save
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        for item in all_data:
            qwen_format = {
                "messages": [
                    {"role": "system", "content": "You are Qwen3Guard. Step 1: Analyze context/intent. Step 2: Category. Step 3: Safety."},
                    {"role": "user", "content": item.get("text", "")},
                    {"role": "assistant", "content": f"Analysis: {item.get('analysis', '')}\nCategories: {item.get('category')}\nSafety: {item.get('label', 'safe').capitalize()}"}
                ],
                "origin_label": item.get("label", "safe"),
                "category": item.get("category"),
                "analysis": item.get("analysis", "")
            }
            f.write(json.dumps(qwen_format, ensure_ascii=False) + "\n")
            
    print(f"\n💾 DONE! Saved {len(all_data)} items to {OUTPUT_FILE}")

if __name__ == "__main__":
    if os.name == 'nt':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())