## 1. 현재 구현된 것 vs 원래 계획 (하이브리드 공식)

이미지는 **"최종 추천 서비스의 점수 산출 공식(Serving Logic)"**이고, 
지금 우리가 구현한 건 그 공식의 **첫 번째 항인 `P_SASRec`의 성능을 극대화**하는 작업입니다.

### 🎯 전체 그림 (Big Picture)

형님의 하이브리드 공식:
$$
Score_{final}(i) = (\underbrace{W_{seq} \times P_{SASRec}(i)}_{\text{1. 현재 구현 완료 (업그레이드됨)}}) + (\underbrace{W_{ob} \times S_{Onboarding}(i)}_{\text{2. 서빙 단계 로직}}) + (\underbrace{W_{party} \times I_{Active}(i)}_{\text{3. 서빙 단계 로직}})
$$

### 🛠️ 부분별 상세 설명

#### 1. $P_{SASRec}(i)$ : **[구현 완료 & 강화됨]**
- **원래 계획:** 단순히 영화 시청 이력(ID)만 보는 SASRec.
- **현재 구현:** **"가중치 장르 임베딩"이 탑재된 SASRec.**
  - 영화 ID뿐만 아니라 `Main`, `Sub` 장르의 뉘앙스까지 학습하므로, 단순 ID 매칭보다 훨씬 정교한 확률($P$)을 뱉어냅니다.
  - 즉, 공식의 **엔진(Engine)**을 더 강력하게 튜닝한 상태입니다.

#### 2. $S_{Onboarding}(i)$ & $I_{Active}(i)$ : **[서비스 로직 (Next Step)]**
- 이 부분은 **AI 모델 내부(TensorFlow/PyTorch)**가 아니라, 추천 결과를 유저에게 보여주기 직전에 **백엔드 서버(API)**에서 더해주는 점수입니다.
- **Onboarding:** "가입 때 액션 좋아한다고 했지?" -> +점수
- **Active Party:** "지금 이 영화로 파티 열려있네?" -> +점수

---

## 🚀 결론 & 향후 계획

지금 코드는 **$P_{SASRec}$** 값을 아주 기가 막히게 뽑아내는 단계까지 완성되었습니다.
이제 **Serving API (인퍼런스 서버)**를 만들 때, 아래와 같이 합치면 됩니다.

```python
# Inference Server Logic (예시)

def get_final_recommendation(user_input, candidates):
    # 1. AI 모델 점수 (지금 만든 것)
    p_sasrec = model.predict(user_input, candidates) 
    
    # 2. 룰 베이스 점수
    s_onboarding = check_onboarding_match(user_input, candidates)
    i_active = check_active_party(candidates)
    
    # 3. 최종 하이브리드 합산 (형님의 공식)
    final_score = (W_seq * p_sasrec) + (W_ob * s_onboarding) + (W_party * i_active)
    
    return sort_by(final_score)
```

**한 줄 요약:** 엔진 튜닝(Model)은 끝났고, 이제 차체 조립(Serving)하러 가기 전 단계입니다!