import os
import torch
import json
from datasets import load_dataset
from transformers import (
    AutoTokenizer,
    AutoModelForCausalLM,
    TrainingArguments,
    DataCollatorForSeq2Seq
)
from peft import LoraConfig, get_peft_model, TaskType
from trl import SFTTrainer, SFTConfig

# Configuration
# Service B uses Qwen 2.5-3B
MODEL_ID = "Qwen/Qwen2.5-3B-Instruct"
OUTPUT_DIR = "training/checkpoints/service_b_adapter_v1"

# Data Paths (Relative to this script)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TRAIN_FILE = os.path.join(BASE_DIR, "data", "train.jsonl")
VAL_FILE = os.path.join(BASE_DIR, "data", "val.jsonl")

def train():
    print(f"🚀 Starting LoRA Training for {MODEL_ID}...")
    
    # 1. Load Tokenizer
    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, trust_remote_code=True)
    tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right" # Important for SFT

    # 2. Load Dataset
    print(f"📂 Loading data from {TRAIN_FILE}...")
    dataset = load_dataset("json", data_files={"train": TRAIN_FILE, "validation": VAL_FILE})

    # 3. Load Base Model (Quantized for 3B? 3B might fit in 16GB VRAM bf16)
    # Windows: bfloat16 might be unstable on some cards, but generally prefer float16 for compatibility
    print("🤖 Loading Base Model...")
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_ID,
        device_map="auto",
        dtype=torch.float16,
        trust_remote_code=True
    )
    
    # 4. LoRA Configuration
    peft_config = LoraConfig(
        task_type=TaskType.CAUSAL_LM,
        inference_mode=False,
        r=16,            # Rank
        lora_alpha=32,   # Scaling
        lora_dropout=0.05,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]
    )
    
    # model = get_peft_model(model, peft_config) # Removed: SFTTrainer handles this
    # model.print_trainable_parameters()         # Removed: SFTTrainer handles this

    # 5. Training Arguments
    # Use TrainingArguments to avoid SFTConfig version mismatches
    training_args = TrainingArguments(
        output_dir=OUTPUT_DIR,
        num_train_epochs=3,              # 3 Epochs for pilot
        per_device_train_batch_size=2,   # Small batch for VRAM safety
        gradient_accumulation_steps=4,   # Enhance effective batch size
        learning_rate=2e-4,
        fp16=True,                       # Use FP16 on Windows
        logging_steps=5,
        save_strategy="epoch",
        eval_strategy="epoch",
    )

    # 6. Trainer
    trainer = SFTTrainer(
        model=model,
        args=training_args,
        train_dataset=dataset["train"],
        eval_dataset=dataset["validation"],
        processing_class=tokenizer,
        peft_config=peft_config,
    )

    # 7. Start Training
    print("🔥 Training Started...")
    trainer.train()
    
    # 8. Save Final Adapter
    final_path = os.path.join(OUTPUT_DIR, "final_adapter")
    trainer.model.save_pretrained(final_path)
    tokenizer.save_pretrained(final_path)
    print(f"✅ Training Complete! Adapter saved to {final_path}")

if __name__ == "__main__":
    train()
