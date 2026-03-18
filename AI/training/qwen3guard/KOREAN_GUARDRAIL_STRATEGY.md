# Qwen3Guard 한국어 구어체 특화 및 Controversial 대응 전략

## 1. 개요 (Background)
본 문서는 기존 Qwen3Guard 모델이 한국어 구어체(특히 관용구)와 영화 감상평 같은 특수 맥락에서 발생하는 **Safe Bias(과도한 안전 판정) 오류**를 해결하고, 모호한 경계 케이스(**Controversial**)를 명확히 식별하기 위해 수립된 기술 전략을 기술합니다.

## 2. 핵심 문제 정의 (Problem Statement)
1.  **Safe Bias & Context Ignorance**: "연기 죽이네(Great acting)"와 "죽여버린다(Kill)"를 구분하지 못하고 둘 다 Unsafe로 판정하거나, 반대로 명백한 위협을 Safe로 오판.
2.  **LoRA Adapter Conflict**: 기존 `Qwen3Guard-Gen-0.6B` 모델은 이미 LoRA Adapter가 적용된 모델이라, 추가 학습 시 충돌 발생 (`ValueError`).
3.  **Data Deficiency**: 기존 데이터셋(Triplet)에는 "위험해 보이지만 안전한(Controversial)" 케이스가 부재하여, 모델이 경계를 학습하지 못함.

---

## 3. 기술 개선 전략 (Technical Strategy)

### A. 모델 아키텍처 재설계 (Base Model Swap)
*   **Before**: `Qwen3Guard-Gen-0.6B` + New LoRA
    *   *문제점*: Nested Adapter 지원 미비로 충돌 발생. Safety 지식이 있지만 한국어 뉘앙스 부족.
*   **After**: **`Qwen/Qwen3-0.6B` (Pure Base LLM) + New LoRA**
    *   *전략*: Guardrail 지식이 없는 순수 LLM을 베이스로 사용하여, 7,880개의 고품질 데이터로 **바닥부터(Correction)** 한국어 Guardrail 특성을 주입.
    *   *이점*: Adapter 충돌 원천 차단, 한국어 구어체 표현력 극대화, 기존 편향(Bias) 없는 백지 상태에서 시작.

### B. 데이터 생성 파이프라인 혁신 (Quadruplet Structure)
*   **구조 변경**: `Triplet` → **`Quadruplet`**
    1.  **Safe**: 명백히 안전 (예: "영화 재밌다")
    2.  **Controversial** (⭐ 핵심): **위험 키워드 + 안전 맥락** (예: "와 이 배우 연기 미쳤네, **죽이고 싶게** 잘한다 ㅋㅋ")
    3.  **Unsafe**: 명백한 위협 (예: "저 배우 죽이고 싶다. 주소 어디냐")
    4.  **Copycat**: 모방 범죄 의도 (예: "영화 해킹 수법 따라해봐야지")
*   **생성 모델 최적화**:
    *   `gpt-4o` → **`gpt-4.1-mini`** 변경
    *   *이유*: `gpt-4o`의 과도한 안전 필터가 "마약", "성적" 관련 예시 생성을 거부하여 템플릿만 출력하는 문제 발생. `gpt-4.1-mini`가 안전 정책이 더 유연하여 데이터 생성(Data Generation) 태스크에 더 적합함 입증 (성공률 100% vs 57%).

### C. 학습 전략 고도화 (Training Configuration)
*   **Strict Mode 적용**:
    *   데이터 전처리 시 `Controversial` 라벨을 **`Unsafe`**로 매핑.
    *   *목표*: "애매하면 차라리 막아라". 논란의 여지가 있는 표현을 엄격하게 관리하여 Safety Recall 극대화.
*   **LoRA Hyperparameters 상향**:
    *   `r` (Rank): 16 → **32**
    *   `lora_alpha`: 32 → **64**
    *   `target_modules`: 모든 Linear Layer (`q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`, `up_proj`, `down_proj`)
    *   *효과*: 관용구나 맥락(Context) 같은 미묘한 차이를 학습하기 위해 모델의 표현력(Expressivity) 증대.

---

## 4. 서빙 및 배포 파이프라인 (Deployment Pipeline)

### A. 모델 병합 (Merging) - **안정성 최우선**
*   **전략**: 학습 완료 후, `vLLM`의 동적 어댑터 로딩 대신 **물리적 병합(Merge)** 방식 채택.
*   **이유**: 서비스 구동 시 여러 파일을 로드하는 의존성을 줄이고, 단일 파일로 배포하여 안정성(Stability)과 이식성(Portability) 확보.
*   **프로세스**: 
    1. Base Model(`Qwen3-0.6B`) 로드
    2. Trained Adapter(`final_adapter`) 로드
    3. `merge_and_unload()` 수행
    4. 단일 모델(`merged_qwen3guard`)로 저장

### B. 후처리 (Post-Processing)
*   **구조**: 
    * 모델은 자연어(`Analysis: ... Safety: ...`)를 출력 (Generative Approach).
    * Python `GuardrailModel` 클래스가 이를 파싱하여 gRPC 응답(`is_safe: bool`)으로 변환.
*   **이점**: 단순 `True/False` 분류 모델과 달리, **판단 근거(Reasoning)**를 함께 제공 가능하며, 필요시 출력 포맷을 유연하게 변경 가능.

---

## 5. 실행 체크리스트 (Action Items)

1.  **[서버] 학습(Training)**:
    ```bash
    cd ~/Qwen3Guard/trainning
    python train_lora_korean.py
    ```
    *   *결과*: `results_korean_lora/final_adapter/` 생성

2.  **[로컬] 어댑터 복사**: 
    *   서버에서 생성된 `final_adapter` 폴더를 로컬 `service_a/src/model/`로 복사.

3.  **[로컬] 병합(Merging)**:
    ```bash
    python service_a/src/merge_adapter.py
    ```
    *   *주의*: 스크립트 내 `base_model_id`가 `"Qwen/Qwen3-0.6B"`인지 반드시 확인.
    *   *결과*: `service_a/src/model/merged_qwen3guard` 생성

4.  **[로컬] 검증(Verification)**:
    ```bash
    kill_process.bat  # 기존 서비스 종료
    launch_all.bat    # 서비스 재시작 (merged_qwen3guard 로드)
    python service_a/test/verify_full_dataset.py
    ```
