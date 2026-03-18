
import os
import sys

# ==========================================
# 🛑 0. GPU 설정
# ==========================================
os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
os.environ["CUDA_VISIBLE_DEVICES"] = "6"

import torch
from datasets import load_dataset
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer
)
from peft import LoraConfig, TaskType, get_peft_model
from trl import SFTTrainer, SFTConfig

# ==========================================
# 🔍 1. GPU 설정 확인
# ==========================================
print("\n" + "="*40)
print("🔍 GPU Configuration Check")
print("="*40)
if torch.cuda.is_available():
    print(f"▶ Target Physical GPU: 6")
    print(f"▶ Current Logical Device: cuda:{torch.cuda.current_device()}")
    print(f"▶ Active GPU Name: {torch.cuda.get_device_name(0)}")
else:
    print("❌ No CUDA device detected!")
    sys.exit(1)
print("="*40 + "\n")

# ==========================================
# ⚙️ 2. 학습 설정 (보수적 튜닝)
# ==========================================
MODEL_ID = "Qwen/Qwen3Guard-Gen-0.6B"
DATA_FILE = "./data/retrain_dataset_triplet.jsonl"
OUTPUT_DIR = "./results_server"

def get_dataset():
    print(f"📂 Loading dataset from: {DATA_FILE}")
    dataset = load_dataset("json", data_files=DATA_FILE, split="train")
    print(f"✅ Total training samples: {len(dataset)}")
    return dataset

def train():
    dataset = get_dataset()

    print("🔧 Loading Tokenizer...")
    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, trust_remote_code=True)
    tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"
    tokenizer.model_max_length = 512 

    print(f"🤖 Loading Base Model: {MODEL_ID} (in bfloat16)...")
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_ID,
        torch_dtype=torch.bfloat16,
        device_map="auto",
        trust_remote_code=True
    )

    # [수정: LoRA 설정 최적화 - Base Model 지식 보존]
    # Rank(r)를 낮추고(64->16), Alpha도 낮춰서(32->32 유지 or 16),
    # 모델이 기존 지식을 덜 까먹고, 새로운 데이터에만 '살짝' 적응하도록 유도합니다.
    peft_config = LoraConfig(
        task_type=TaskType.CAUSAL_LM,
        inference_mode=False,
        r=16,            # 64 -> 16 (표현력 제한 -> 과적합 방지, 기본 지식 보존)
        lora_alpha=32,   # 스케일링 팩터
        lora_dropout=0.05,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]
    )
    
    # [수정: 학습 파라미터 - 보수적 접근]
    training_args = SFTConfig(
        output_dir=OUTPUT_DIR,
        packing=False,
        num_train_epochs=3,              # 5 -> 3 (과적합 방지)
        per_device_train_batch_size=16,  # 배치 사이즈 조정 (메모리 안정성)
        gradient_accumulation_steps=2,   # 1 -> 2 (유효 배치 32 유지)
        learning_rate=5e-5,              # 2e-4 -> 5e-5 (천천히 학습 -> 급격한 변화 방지)
        bf16=True,
        logging_steps=5,
        save_strategy="epoch",
        save_total_limit=2,
        report_to="none",
        group_by_length=True,
        dataloader_num_workers=4,
        dataset_text_field=None,
        neftune_noise_alpha=5,           # [추가] NEFTune: 임베딩에 노이즈를 섞어 일반화 성능 향상
        overwrite_output_dir=True        # [추가] 덮어쓰기 허용
    )

    trainer = SFTTrainer(
        model=model,
        peft_config=peft_config,
        train_dataset=dataset,
        args=training_args,
        processing_class=tokenizer,
    )

    print("🚀 Starting Training (Conservative Tuning)...")
    trainer.train()

    print("💾 Saving final model adapter...")
    final_path = os.path.join(OUTPUT_DIR, "final_adapter")
    trainer.model.save_pretrained(final_path)
    tokenizer.save_pretrained(final_path)
    print(f"🎉 Training Done! Adapter saved at: {final_path}")

if __name__ == "__main__":
    train()
