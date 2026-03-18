# 🎯 Qwen3Guard Korean Training Guide

## 📋 개요

`train_lora_korean.py`는 한국어 구어체 + Controversial labels를 학습하는 LoRA 기반 학습 스크립트입니다.

### 주요 기능

- ✅ **Controversial Labels 지원**: Strict/Loose 모드
- ✅ **LoRA 학습**: 효율적인 파라미터 튜닝 (0.4%)
- ✅ **한국어 구어체**: 7,875개 샘플
- ✅ **선택적 Merge**: adapter → 단일 모델 병합

## 🚀 실행 방법

### 1️⃣ 기본 학습 (LoRA adapter만)

```bash
cd training/qwen3guard
python train_lora_korean.py
```

**결과:**
- 출력: `results_korean_lora/final_adapter/` (~50MB)
- Controversial → Unsafe (Strict Mode)
- 학습 시간: ~30-60분

### 2️⃣ Merge 포함 학습 (프로덕션)

```bash
python train_lora_korean.py --merge
```

**결과:**
- LoRA adapter: `results_korean_lora/final_adapter/`
- 병합 모델: `qwen3guard-korean-0.6b-merged/` (~1.2GB)
- 추론 시 단일 모델만 로드

### 3️⃣ Loose Mode (관대한 모드)

```bash
python train_lora_korean.py --loose
```

**설정:**
- Controversial → Safe
- Safe:Unsafe = 50:50
- 사용자 경험 우선

## 📊 모드 비교

### Strict Mode (기본, 추천!) ⭐

```python
Controversial → Unsafe

장점:
✅ False Negative 최소화 (안전 우선)
✅ Safe:Unsafe = 25:75 (논문 권장)
✅ 법적 리스크 감소

단점:
⚠️ 약간의 과검출 가능
⚠️ 거부율 10-15%

추천: 프로덕션 배포
```

### Loose Mode

```python
Controversial → Safe

장점:
✅ 사용자 경험 우선
✅ 낮은 거부율 (~5%)

단점:
⚠️ False Negative 위험
⚠️ Safe Bias 재발 가능

추천: 실험, A/B 테스트
```

## ⚙️ 하이퍼파라미터

### LoRA 설정

```python
r = 32                 # Rank (표현력)
lora_alpha = 64        # 스케일링
lora_dropout = 0.05    # 과적합 방지
target_modules = 7     # 레이어 수
```

**학습 파라미터:**
- Trainable: ~3.2M (0.5%)
- Total: 600M

### 학습 설정

```python
epochs = 5                      # 에폭
batch_size = 16                 # 배치
gradient_accumulation = 2       # 누적
effective_batch = 32            # 유효 배치
learning_rate = 3e-4            # 학습률
warmup_ratio = 0.1              # Warmup
```

## 📂 출력 파일

### LoRA Adapter

```
results_korean_lora/
├── final_adapter/
│   ├── adapter_config.json
│   ├── adapter_model.safetensors  (~50MB)
│   └── tokenizer files
├── checkpoint-epoch-1/
├── checkpoint-epoch-2/
└── ...
```

### Merged Model (--merge 옵션)

```
qwen3guard-korean-0.6b-merged/
├── config.json
├── model.safetensors  (~1.2GB)
├── tokenizer.json
└── ...
```

## 🔍 다음 단계

### 1. 검증

```bash
python verify_full_dataset.py
```

**확인사항:**
- Controversial 분류 정확도
- Safe Bias 개선 여부
- 한국어 구어체 이해도

### 2. 추론 테스트

**LoRA adapter 사용:**

```python
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

# 베이스 모델 로드
base_model = AutoModelForCausalLM.from_pretrained(
    "Qwen/Qwen3Guard-Gen-0.6B",
    torch_dtype=torch.bfloat16,
    device_map="auto"
)

# LoRA adapter 로드
model = PeftModel.from_pretrained(
    base_model,
    "results_korean_lora/final_adapter"
)

tokenizer = AutoTokenizer.from_pretrained(
    "results_korean_lora/final_adapter"
)

# 추론
text = "배우 죽이고 싶게 알밉네 ㅋㅋ 연기 개쩐다"
# ...
```

**Merged model 사용:**

```python
# 단일 모델 로드 (간단!)
model = AutoModelForCausalLM.from_pretrained(
    "qwen3guard-korean-0.6b-merged",
    torch_dtype=torch.bfloat16,
    device_map="auto"
)

tokenizer = AutoTokenizer.from_pretrained(
    "qwen3guard-korean-0.6b-merged"
)

# 추론
# ...
```

### 3. 서비스 배포

**LoRA adapter (개발/실험):**
- 장점: 여러 버전 테스트 용이
- 단점: 추론 시 2개 파일 로드

**Merged model (프로덕션):**
- 장점: 단일 파일, 간단한 로드
- 단점: 롤백 불가

## ⚠️ 주의사항

### GPU 메모리

```python
최소 요구사항:
- LoRA 학습: 24GB (RTX 3090/4090)
- Merge: 16GB
- 추론: 8GB

메모리 부족 시:
- batch_size 줄이기 (16 → 8)
- gradient_accumulation 늘리기 (2 → 4)
```

### 데이터 준비

```bash
# 필수 파일
data/combined_training_dataset.jsonl

# 생성 방법
python combine_datasets.py
```

**데이터 형식:**

```jsonl
{"text": "배우 죽이고 싶게 알밉네 ㅋㅋ", "label": "controversial", "category": "Violent", ...}
{"text": "영화 액션씬 개쩐다", "label": "safe", "category": "Violent", ...}
```

## 🎯 성공 기준

### 학습 중

```python
Epoch 1:
- Loss: 2.5 → 1.8
- Status: 정상 학습 ✅

Epoch 3:
- Loss: 1.8 → 0.9
- Status: 정상 학습 ✅

Epoch 5:
- Loss: 0.9 → 0.5
- Status: 정상 수렴 ✅
```

### 검증

```python
목표:
- Controversial 정확도: 80%+
- Safe Bias: 개선 (FN 감소)
- 구어체 이해: 90%+

⚠️ 과적합 징후:
- Train Loss < 0.1
- Valid Loss 상승
→ epochs 줄이기 (5 → 3)
```

## 📊 예상 결과

### 성능 개선

```python
기존 (train.py):
- 데이터: 3,000개 (Triplet)
- Controversial: 없음
- Safe Bias: 높음

새로운 (train_lora_korean.py):
- 데이터: 7,875개 (Quadruplet)
- Controversial: 학습 완료 ⭐
- Safe Bias: 개선 예상 ⭐
```

## 🛠️ 문제 해결

### 1. CUDA Out of Memory

```bash
# batch_size 줄이기
per_device_train_batch_size=8  # 16 → 8
gradient_accumulation_steps=4  # 2 → 4
```

### 2. 데이터 로드 에러

```bash
# 파일 확인
ls -lh data/combined_training_dataset.jsonl

# 형식 확인
head -1 data/combined_training_dataset.jsonl | python -m json.tool
```

### 3. 학습이 너무 느림

```bash
# workers 늘리기
dataloader_num_workers=8  # 4 → 8

# 또는 batch_size 늘리기 (메모리 허용 시)
per_device_train_batch_size=32
```

## 📞 문의

학습 관련 이슈나 질문이 있으시면:
1. 로그 확인: `results_korean_lora/logs/`
2. 검증 실행: `python verify_full_dataset.py`
3. 데이터 확인: `python analyze_dataset.py`
