# SASRec 합성 데이터 학습 및 서비스화 구현 계획

## 1. 개요 (Overview)
본 문서는 현재 랜덤 더미 데이터로만 동작하는 SASRec 모델을 **LLM 기반 페르소나 데이터**로 고도화하고, 학습된 모델을 실제 서비스 가능한 상태로 만드는 실행 계획입니다.

## 2. 작업 단계 (Milestones)

### Phase 1: 합성 데이터 생성 파이프라인 구축 (Data Generation)
**목적**: 랜덤이 아닌, 영화적 취향(Persona)이 반영된 학습 데이터를 확보합니다.
- [ ] **Task 1.1**: `generate_llm_data.py` 스크립트 작성
    - GMS(OpenAI) API 연동.
    - 7가지 핵심 페르소나(Horror, Romance, SF 등) 정의.
    - 출력 포맷: `data/movies.json` (메타정보), `data/interactions.json` (시청기록).
- [ ] **Task 1.2**: 데이터 생성 실행
    - 목표: 유저 500명, 인당 15~20개 시퀀스 (약 10,000건).
    - 비용 관리: `gpt-4o-mini` 모델 사용하여 효율성 확보.

### Phase 2: 학습 파이프라인 개선 (Training Pipeline Refactor)
**목적**: 생성된 JSON 데이터를 읽어와 모델을 학습시킵니다.
- [ ] **Task 2.1**: `training/utils.py` 리팩토링
    - 기존 `generate_dummy_data` -> `load_data_from_json` 함수로 교체.
    - `interaction.json`을 파싱하여 `(log_seqs, genre_seqs)` 텐서로 변환하는 로직 구현.
    - Movie ID, Genre ID 매핑(Mapping) 관리 로직 추가.
- [ ] **Task 2.2**: `training/train.py` 수정
    - 체크포인트 저장 경로 체계화 (`checkpoints/sasrec_best.pth`).
    - Loss 및 HitRate 로그 출력 강화.

### Phase 3: 추론 및 검증 로직 구현 (Inference & Verification)
**목적**: 학습된 모델이 의도한(페르소나)대로 동작하는지 정성적으로 검증합니다.
- [ ] **Task 3.1**: `inference_test.py` 작성
    - CLI 형태로 구현하여, 특정 영화 시퀀스 입력 시 다음 영화 추천 결과 확인.
    - 예: "인터스텔라", "마션" 입력 -> "듄" 추천 여부 확인.
- [ ] **Task 3.2**: 정량/정성 평가 리포트 작성.

### Phase 4: 프로젝트 통합 준비 (Service Integration Prep)
**목적**: `Service A` 또는 백엔드에서 호출 가능한 구조로 만듭니다.
- [ ] **Task 4.1**: `Predictor` 클래스 캡슐화
    - 학습 코드 의존성을 제거하고, `load_model()`과 `predict(seq)` 메서드만 노출하는 Wrapper 클래스 작성.
    - 백엔드 서버에서 Import 가능한 구조로 정리.

## 3. 검증 전략 (Verification Strategy)
1. **데이터 검증**: 생성된 `interactions.json`의 다양성 및 페르소나 일관성 샘플링 확인.
2. **학습 안정성**: Loss가 0.6 -> 0.1 수준으로 수렴하는지 확인.
3. **추론 타당성**: SF 매니아에게 로맨스 영화가 추천되지 않는지 `Top-5` 리스트 확인.

## 4. 사이드 이펙트 관리 (Risk Management)
- 기존 `train.py`가 더미 데이터 기반이므로, 리팩토링 시 **기존 실행 로직이 깨질 수 있음**. -> 기존 함수는 `_deprecated`로 보존하거나 버전 분리.
- 데이터 생성 시 API 비용/속도 이슈 -> 배치 처리 및 진행률 표시(tqdm) 적용.
