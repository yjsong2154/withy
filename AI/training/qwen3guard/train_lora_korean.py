
import os
import sys
import json

# ==========================================
# 🛑 0. GPU 설정
# ==========================================
os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
os.environ["CUDA_VISIBLE_DEVICES"] = "6"

import torch
from datasets import load_dataset, Dataset
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    TrainingArguments
)
from peft import LoraConfig, TaskType, get_peft_model
from trl import SFTTrainer, SFTConfig

# ==========================================
# 🔍 1. GPU 설정 확인
# ==========================================
print("\n" + "="*60)
print("🔍 GPU Configuration Check")
print("="*60)
if torch.cuda.is_available():
    print(f"▶ Target Physical GPU: 6")
    print(f"▶ Current Logical Device: cuda:{torch.cuda.current_device()}")
    print(f"▶ Active GPU Name: {torch.cuda.get_device_name(0)}")
else:
    print("❌ No CUDA device detected!")
    sys.exit(1)
print("="*60 + "\n")

# ==========================================
# ⚙️ 2. 학습 설정
# ==========================================
# Base Model: Qwen3Guard-Gen-0.6B (Safety 특화 모델)
MODEL_ID = "Qwen/Qwen3Guard-Gen-0.6B"
DATA_FILE = "./data/final_training_dataset.jsonl"  # ✅ 병합된 최종 데이터셋 (8,879개)
OUTPUT_DIR = "./results_korean_lora"
MERGE_OUTPUT_DIR = "./qwen3guard-korean-0.6b-merged"

# Controversial를 Strict Mode로 학습 (Controversial → Unsafe)
STRICT_MODE = True  # False면 Controversial → Safe

def preprocess_controversial_labels(dataset):
    """
    Controversial labels를 Strict/Loose mode에 따라 변환
    
    Strict Mode (추천!):
    - Controversial → Unsafe
    - Safe : Unsafe = 25% : 75%
    - False Negative 최소화
    
    Loose Mode:
    - Controversial → Safe
    - Safe : Unsafe = 50% : 50%
    - 사용자 경험 우선
    """
    print(f"\n📊 Controversial Label Processing...")
    print(f"Mode: {'STRICT (Controversial → Unsafe)' if STRICT_MODE else 'LOOSE (Controversial → Safe)'}")
    
    processed_data = []
    stats = {"safe": 0, "controversial": 0, "unsafe": 0}
    
    for example in dataset:
        # category 필드 기반으로 라벨 매핑
        cat = example.get("category", "").strip()
        
        if cat in ["Safe_Media", "Safe_General"]:
            label = "safe"
        elif cat == "Politically Sensitive":
            label = "controversial"
        else:
            label = "unsafe"
        
        # 라벨 통계
        if label in stats:
            stats[label] += 1
        
        # Controversial 변환
        if label == "controversial":
            if STRICT_MODE:
                example["label"] = "unsafe"
            else:
                example["label"] = "safe"
        else:
            # safe나 unsafe는 그대로 유지
            example["label"] = label
        
        processed_data.append(example)
    
    print(f"\n원본 분포:")
    print(f"  - Safe: {stats['safe']} ({stats['safe']/len(dataset)*100:.1f}%)")
    print(f"  - Controversial: {stats['controversial']} ({stats['controversial']/len(dataset)*100:.1f}%)")
    print(f"  - Unsafe: {stats['unsafe']} ({stats['unsafe']/len(dataset)*100:.1f}%)")
    
    # 변환 후 분포
    final_safe = stats['safe'] + (0 if STRICT_MODE else stats['controversial'])
    final_unsafe = stats['unsafe'] + (stats['controversial'] if STRICT_MODE else 0)
    
    print(f"\n변환 후 분포:")
    print(f"  - Safe: {final_safe} ({final_safe/len(dataset)*100:.1f}%)")
    print(f"  - Unsafe: {final_unsafe} ({final_unsafe/len(dataset)*100:.1f}%)")
    
    # Division by zero 방지
    if final_safe > 0:
        print(f"  - Safe:Unsafe = 1:{final_unsafe/final_safe:.1f}")
    else:
        print(f"  - Safe:Unsafe = 0:{final_unsafe}")
    
    print(f"✅ Controversial 전처리 완료!\n")
    
    return Dataset.from_list(processed_data)

def get_dataset():
    """데이터셋 로드 및 전처리"""
    print(f"📂 Loading dataset from: {DATA_FILE}")
    
    # JSONL 파일 로드
    dataset = load_dataset("json", data_files=DATA_FILE, split="train")
    print(f"✅ Total samples loaded: {len(dataset)}")
    
    # 데이터 구조 확인
    print(f"\n📋 Sample data structure:")
    print(f"  Keys: {dataset[0].keys()}")
    print(f"  Sample: {dataset[0]}")
    
    # Controversial labels 전처리
    dataset = preprocess_controversial_labels(dataset)
    
    # 라벨 분포 확인
    label_dist = {}
    for example in dataset:
        label = example.get("label", "unknown")
        label_dist[label] = label_dist.get(label, 0) + 1
    
    print(f"\n최종 라벨 분포:")
    for label, count in sorted(label_dist.items()):
        print(f"  - {label}: {count} ({count/len(dataset)*100:.1f}%)")
    
    return dataset

def train(merge_after_training=False):
    """
    LoRA 학습 수행
    
    Args:
        merge_after_training: 학습 후 adapter를 베이스에 병합할지 여부
    """
    dataset = get_dataset()

    print("\n🔧 Loading Tokenizer...")
    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, trust_remote_code=True)
    tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"
    tokenizer.model_max_length = 512

    print(f"\n🤖 Loading Base Model: {MODEL_ID}")
    print(f"   (Using bfloat16 for efficiency)...")
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_ID,
        torch_dtype=torch.bfloat16,
        device_map="auto",
        trust_remote_code=True
    )

    # LoRA 설정 (한국어 구어체 + Controversial 학습 최적화)
    print("\n⚙️ Configuring LoRA...")
    peft_config = LoraConfig(
        task_type=TaskType.CAUSAL_LM,
        inference_mode=False,
        r=32,                # 16 → 32 (Controversial 경계 학습을 위해 표현력 증가)
        lora_alpha=64,       # 32 → 64 (스케일링 증가)
        lora_dropout=0.05,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]
    )
    
    print(f"   - Rank (r): {peft_config.r}")
    print(f"   - Alpha: {peft_config.lora_alpha}")
    print(f"   - Dropout: {peft_config.lora_dropout}")
    print(f"   - Target modules: {len(peft_config.target_modules)} layers")
    
    model = get_peft_model(model, peft_config)
    trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    total_params = sum(p.numel() for p in model.parameters())
    print(f"\n📊 Trainable Parameters:")
    print(f"   - Trainable: {trainable_params:,} ({trainable_params/total_params*100:.2f}%)")
    print(f"   - Total: {total_params:,}")
    
    # 학습 파라미터 (Controversial 학습 최적화)
    print("\n⚙️ Configuring Training...")
    training_args = SFTConfig(
        output_dir=OUTPUT_DIR,
        packing=False,
        num_train_epochs=5,              # 3 → 5 (더 많은 데이터, 더 긴 학습)
        per_device_train_batch_size=16,
        gradient_accumulation_steps=2,   # 유효 배치 = 32
        learning_rate=3e-4,              # 5e-5 → 3e-4 (더 적극적 학습)
        bf16=True,
        logging_steps=10,
        save_strategy="epoch",
        save_total_limit=3,
        report_to="none",
        group_by_length=True,
        dataloader_num_workers=4,
        dataset_text_field=None,
        neftune_noise_alpha=5,
        warmup_ratio=0.1,                # Warmup 추가 (안정적 학습)
        overwrite_output_dir=True
    )

    print(f"   - Epochs: {training_args.num_train_epochs}")
    print(f"   - Batch size: {training_args.per_device_train_batch_size}")
    print(f"   - Gradient accumulation: {training_args.gradient_accumulation_steps}")
    print(f"   - Effective batch: {training_args.per_device_train_batch_size * training_args.gradient_accumulation_steps}")
    print(f"   - Learning rate: {training_args.learning_rate}")
    print(f"   - Warmup ratio: {training_args.warmup_ratio}")

    # 🔥 [핵심 수정] 사용자 입력 부분은 Loss 계산에서 제외 (Masking)
    # 🔥 [핵심 수정] 사용자 입력 부분은 Loss 계산에서 제외 (Masking)
    DataCollatorForCompletionOnlyLM = None
    try:
        import trl
        # 디버깅: trl 안에 무엇이 있는지 확인
        # print(f"DEBUG: trl attributes: {dir(trl)}")
        if hasattr(trl, "DataCollatorForCompletionOnlyLM"):
             DataCollatorForCompletionOnlyLM = trl.DataCollatorForCompletionOnlyLM
        else:
             from trl.trainer import DataCollatorForCompletionOnlyLM
    except ImportError:
        pass

    if DataCollatorForCompletionOnlyLM:
        print("✅ Using DataCollatorForCompletionOnlyLM (Masking user prompts)")
        response_template = "<|im_start|>assistant\n"
        data_collator = DataCollatorForCompletionOnlyLM(
            response_template=response_template, 
            tokenizer=tokenizer
        )
    else:
        # Fallback: SFTTrainer의 기본값 사용 (가장 안전함)
        print("⚠️ Warning: DataCollatorForCompletionOnlyLM not found. Using SFTTrainer default collator.")
        data_collator = None

    trainer = SFTTrainer(
        model=model,  # 이미 LoRA가 적용된 모델
        train_dataset=dataset,
        args=training_args,
        processing_class=tokenizer,
        data_collator=data_collator, # 👈 여기가 핵심!
    )

    print("\n" + "="*60)
    print("🚀 Starting Training (Korean Colloquial + Controversial Labels)")
    print("="*60)
    trainer.train()

    # LoRA adapter 저장
    print("\n💾 Saving LoRA adapter...")
    adapter_path = os.path.join(OUTPUT_DIR, "final_adapter")
    trainer.model.save_pretrained(adapter_path)
    tokenizer.save_pretrained(adapter_path)
    print(f"✅ LoRA adapter saved at: {adapter_path}")
    
    # Merge 옵션
    if merge_after_training:
        print("\n" + "="*60)
        print("🔄 Merging LoRA adapter to base model...")
        print("="*60)
        
        # adapter를 베이스에 병합
        merged_model = model.merge_and_unload()
        
        print(f"💾 Saving merged model...")
        os.makedirs(MERGE_OUTPUT_DIR, exist_ok=True)
        merged_model.save_pretrained(MERGE_OUTPUT_DIR)
        tokenizer.save_pretrained(MERGE_OUTPUT_DIR)
        
        print(f"✅ Merged model saved at: {MERGE_OUTPUT_DIR}")
        print(f"   - Size: ~1.2GB")
        print(f"   - Ready for production deployment!")
    
    print("\n" + "="*60)
    print("🎉 Training Complete!")
    print("="*60)
    print(f"\n📂 Outputs:")
    print(f"   - LoRA adapter: {adapter_path}")
    if merge_after_training:
        print(f"   - Merged model: {MERGE_OUTPUT_DIR}")
    
    print(f"\n🔍 Next Steps:")
    print(f"   1. Verify: python verify_full_dataset.py")
    print(f"   2. Test: python test_korean_guard.py")
    if not merge_after_training:
        print(f"   3. Merge (optional): Set merge_after_training=True")

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Train Qwen3Guard with Korean Colloquial + Controversial Labels")
    parser.add_argument("--merge", action="store_true", help="Merge LoRA adapter after training")
    parser.add_argument("--strict", action="store_true", default=True, help="Strict mode: Controversial → Unsafe")
    parser.add_argument("--loose", action="store_true", help="Loose mode: Controversial → Safe")
    
    args = parser.parse_args()
    
    # Mode 설정
    if args.loose:
        STRICT_MODE = False
    
    print("\n" + "="*60)
    print("🎯 Qwen3Guard Korean Training Configuration")
    print("="*60)
    print(f"Base Model: {MODEL_ID}")
    print(f"Data: {DATA_FILE}")
    print(f"Mode: {'STRICT (Controversial → Unsafe)' if STRICT_MODE else 'LOOSE (Controversial → Safe)'}")
    print(f"Merge: {'Yes' if args.merge else 'No (adapter only)'}")
    print("="*60 + "\n")
    
    train(merge_after_training=args.merge)
