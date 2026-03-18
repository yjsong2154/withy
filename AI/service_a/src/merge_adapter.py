import torch
from transformers import AutoModelForCausalLM, AutoTokenizer  # ✅ Tokenizer 추가
from peft import PeftModel
import os

def merge_model():
    # 1. Configuration
    base_model_id = "Qwen/Qwen3Guard-Gen-0.6B"
    current_dir = os.path.dirname(os.path.abspath(__file__))
    adapter_path = os.path.join(current_dir, "model", "final_adapter")
    output_path = os.path.join(current_dir, "model", "merged_qwen3guard")

    print(f"🔄 Loading Base Model: {base_model_id}")
    # Load Base Model
    base_model = AutoModelForCausalLM.from_pretrained(
        base_model_id,
        torch_dtype=torch.float16,
        device_map="cpu",
        trust_remote_code=True
    )

    # ✅ [핵심 수정] 토크나이저 로드 (베이스 모델에서 가져옴)
    print(f"🔤 Loading Tokenizer: {base_model_id}")
    tokenizer = AutoTokenizer.from_pretrained(base_model_id, trust_remote_code=True)

    print(f"📦 Loading Adapter: {adapter_path}")
    # Load Adapter
    model = PeftModel.from_pretrained(base_model, adapter_path)
    
    print("⚡ Merging Adapter...")
    # Merge
    merged_model = model.merge_and_unload()

    print(f"💾 Saving Model to: {output_path}")
    merged_model.save_pretrained(output_path)
    
    # ✅ [핵심 수정] 토크나이저도 같이 저장해야 vLLM이 Chat Template을 알 수 있음!
    print(f"💾 Saving Tokenizer to: {output_path}")
    tokenizer.save_pretrained(output_path)

    print("🎉 Merge Complete! (Model + Tokenizer Saved)")

if __name__ == "__main__":
    merge_model()