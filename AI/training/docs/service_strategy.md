# 🚀 개인화 서비스 아키텍처 및 데이터 관리 전략

모델(`SASRec`)이 아무리 똑똑해도, 이를 실제 서비스에 녹여내는 건 시스템 디자인의 영역입니다. 
"개인화된 경험"을 끊김 없이 제공하기 위한 **데이터 흐름(Data Flow)**과 **관리 전략**을 정리합니다.

## 1. 데이터 관리 전략 (Data Management)

사용자의 행동 데이터는 실시간성과 영속성을 모두 고려하여 **Hot & Cold Storage**로 나누어 관리해야 합니다.

### A. 실시간 행동 추적 (Redis - Hot Storage)
유저가 앱에서 클릭하거나 시청하는 순간, 가장 빠른 응답을 위해 **Redis**에 즉시 기록합니다.
- **Key**: `user:{user_id}:history` (List 구조)
- **Value**: `[movie_id_101, movie_id_102, ...]` (최신 50~100개만 유지)
- **역할**: 추론 서버(Inference Server)가 모델에 넣을 입력값(`log_seqs`)을 0.01초 만에 꺼내오는 곳입니다.
- **TTL**: 최근 1주일~1달 데이터만 유지 (오래된 건 DB로).

### B. 영구 보관 (MySQL/PostgreSQL - Cold Storage)
분석 및 모델 재학습(Re-training)을 위해 모든 로그를 DB에 안전하게 저장합니다.
- **Table**: `user_interaction_logs`
- **Columns**: `user_id`, `movie_id`, `action_type`, `timestamp`, `duration`
- **역할**: 매일 밤 배치(Batch) 작업으로 데이터를 덤프해서 **모델을 더 똑똑하게 재학습**시키는 재료로 씁니다.

---

## 2. 서비스 아키텍처 (Service Architecture)

유저가 앱을 켜면 어떤 일이 벌어지는지 단계별로 설명합니다.

### Step 1: 로그인 & 홈 화면 진입 (Real-time Inference)
1. **App**: 유저 ID와 함께 홈 화면 요청.
2. **API Server**: 
   - Redis에서 해당 유저의 최근 시청 기록(`[A, B, C]`)을 가져옴.
   - **Inference Server (AI)**에 이 리스트를 던짐.
3. **AI Model**: 
   - 순서(`A->B->C`)를 보고 "다음에 볼 영화는 D일 확률 80%, E일 확률 15%"라고 계산.
   - Top-K 추천 리스트 반환.
4. **API Server**: 
   - 추천된 리스트에 **Onboarding 정보**(가입 때 선택한 장르)를 살짝 섞어 보정(Hybrid).
   - 최종 JSON을 앱에 전달.

### Step 2: 실시간 피드백 반영 (Live Update)
1. **User**: 추천된 영화 **D**를 클릭해서 시청 시작.
2. **API Server**: 
   - Redis의 `user:{id}:history` 리스트 맨 뒤에 **D**를 추가 (`push`).
3. **Next Request**: 
   - 유저가 다음 화면으로 가면 모델은 이제 `[A, B, C, D]`를 보고 **F**를 추천함.
   - **즉각적인 개인화 완성!** (새로고침만 해도 추천이 바뀜)

---

## 3. 콜드 스타트 (Cold Start) 처리
"방금 가입해서 시청 기록이 하나도 없는 유저(New User)"는 어떻게 할까?

1. **온보딩 활용**: 가입 시 선택한 태그("액션", "SF")를 기반으로 **인기 영화(Popularity)**를 먼저 보여줌.
2. **첫 클릭의 마법**: 유저가 아무 영화나 **딱 하나**라도 클릭하는 순간, 그 정보가 Redis에 들어가고 즉시 SASRec 모델이 가동되어 개인화가 시작됨.

---

## 4. 모델 업데이트 주기 (Re-training Cycle)
- **Daily Batch**: 매일 새벽 3시, 어제 쌓인 모든 로그를 DB에서 긁어와 모델을 미세 조정(Fine-tuning)함.
  - 어제 새로 생긴 신작 영화나 트렌드를 학습하기 위함.
- **Weekly Full**: 매주 일요일, 전체 데이터로 처음부터 다시 학습하여 가중치 초기화 방지.

## 📝 한 줄 요약
> **"Redis로 0.1초 만에 최근 기록을 읽어 실시간 추천을 쏘고, DB에는 영구 기록하여 밤마다 모델을 성장시킨다."**
