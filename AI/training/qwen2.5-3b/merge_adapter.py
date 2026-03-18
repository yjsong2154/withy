import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from peft import PeftModel
import os
import shutil
import tarfile

# Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__)) # training/qwen2.5-3b
PROJECT_ROOT = os.path.dirname(os.path.dirname(BASE_DIR)) # S14P11A107

# New Target Location: service_b/model
MODEL_ROOT = os.path.join(PROJECT_ROOT, "service_b", "model")
ADAPTER_PARENT_DIR = MODEL_ROOT
ADAPTER_PATH = os.path.join(ADAPTER_PARENT_DIR, "final_adapter")
TAR_PATH = os.path.join(ADAPTER_PARENT_DIR, "Qwen2.5.tar.gz")

# Output: Service B's model directory
SERVICE_B_MODEL_DIR = os.path.join(MODEL_ROOT, "qwen2.5-3b-finetuned")

BASE_MODEL_ID = "Qwen/Qwen2.5-3B-Instruct"

def merge_and_save():
    print(f"🚀 Starting Merge Process...")
    print(f"   - Working Dir: {MODEL_ROOT}")
    
    # Ensure dir exists
    os.makedirs(MODEL_ROOT, exist_ok=True)
    
    # 0. Auto-Extract if tarball exists but folder doesn't
    if not os.path.exists(ADAPTER_PATH) and os.path.exists(TAR_PATH):
        print(f"📦 Found archive '{os.path.basename(TAR_PATH)}'. Extracting...")
        try:
            with tarfile.open(TAR_PATH, "r:gz") as tar:
                tar.extractall(path=ADAPTER_PARENT_DIR)
            print("✅ Extraction complete.")
        except Exception as e:
            print(f"❌ Extraction failed: {e}")
            return

    if not os.path.exists(ADAPTER_PATH):
        print(f"❌ Error: Adapter not found at {ADAPTER_PATH}")

        print("   Please download 'final_adapter' folder from server and place it there.")
        return

    # 1. Load Base Model
    print("⏳ Loading Base Model (CPU/RAM friendly if possible)...")
    # Load on CPU first to avoid OOM during merge if VRAM is tight
    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL_ID)
    model = AutoModelForCausalLM.from_pretrained(
        BASE_MODEL_ID,
        device_map="cpu", # Merge on CPU is safer for RAM 
        torch_dtype=torch.float16,
        low_cpu_mem_usage=True
    )

    # 2. Load Adapter & Merge
    print("🔗 Loading Adapter & Merging...")
    model = PeftModel.from_pretrained(model, ADAPTER_PATH)
    model = model.merge_and_unload() # The magic step

    # 3. Save
    print(f"💾 Saving to {SERVICE_B_MODEL_DIR}...")
    if os.path.exists(SERVICE_B_MODEL_DIR):
        shutil.rmtree(SERVICE_B_MODEL_DIR)
    os.makedirs(SERVICE_B_MODEL_DIR, exist_ok=True)
    
    model.save_pretrained(SERVICE_B_MODEL_DIR)
    tokenizer.save_pretrained(SERVICE_B_MODEL_DIR)
    
    print("✅ Merge Complete!")
    print(f"   Model ready at: {SERVICE_B_MODEL_DIR}")

if __name__ == "__main__":
    merge_and_save()
