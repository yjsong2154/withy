import os
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

# ==========================================
# 🔧 경로 설정
# ==========================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ADAPTER_PATH = os.path.join(BASE_DIR, "results_korean_lora", "final_adapter")
OUTPUT_DIR = os.path.join(BASE_DIR, "model", "merged_qwen3guard")
BASE_MODEL_ID = "Qwen/Qwen3Guard-Gen-0.6B"

def merge_lora_adapter():
    """
    이미 학습된 LoRA 어댑터를 베이스 모델과 병합
    """
    print("\n" + "="*60)
    print("🔄 LoRA Adapter Merging Script")
    print("="*60)
    
    # 경로 확인
    if not os.path.exists(ADAPTER_PATH):
        print(f"❌ Error: 어댑터 경로를 찾을 수 없습니다!")
        print(f"   경로: {ADAPTER_PATH}")
        return
    
    print(f"✅ Adapter Path: {ADAPTER_PATH}")
    print(f"📂 Output Directory: {OUTPUT_DIR}")
    
    # 1. 베이스 모델 로드
    print("\n🤖 Loading Base Model...")
    base_model = AutoModelForCausalLM.from_pretrained(
        BASE_MODEL_ID,
        torch_dtype=torch.bfloat16,
        device_map="auto",
        trust_remote_code=True
    )
    
    # 2. LoRA 어댑터 로드
    print("⚙️ Loading LoRA Adapter...")
    model = PeftModel.from_pretrained(base_model, ADAPTER_PATH)
    
    # 3. 병합
    print("🔄 Merging adapter with base model...")
    merged_model = model.merge_and_unload()
    
    # 4. Tokenizer 로드
    print("📝 Loading Tokenizer...")
    tokenizer = AutoTokenizer.from_pretrained(ADAPTER_PATH, trust_remote_code=True)
    
    # 5. 저장
    print(f"💾 Saving merged model to: {OUTPUT_DIR}")
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    merged_model.save_pretrained(OUTPUT_DIR)
    tokenizer.save_pretrained(OUTPUT_DIR)
    
    print("\n" + "="*60)
    print("🎉 Merge Complete!")
    print("="*60)
    print(f"✅ Merged model saved at: {OUTPUT_DIR}")
    print(f"📦 Ready for production deployment!")
    
    # 파일 크기 확인
    total_size = sum(
        os.path.getsize(os.path.join(OUTPUT_DIR, f))
        for f in os.listdir(OUTPUT_DIR)
        if os.path.isfile(os.path.join(OUTPUT_DIR, f))
    )
    print(f"📊 Total Size: {total_size / (1024**3):.2f} GB")

if __name__ == "__main__":
    merge_lora_adapter()
