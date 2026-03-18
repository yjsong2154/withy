import torch
import numpy as np
import json
import os
import sys
from pathlib import Path

# 같은 폴더의 model.py에서 SASRec import
current_dir = Path(__file__).parent
sys.path.append(str(current_dir))

from model import SASRec

# ==========================================
# 0. 설정 및 데이터 로드
# ==========================================
MODEL_PATH = current_dir / "sasrec_best.pth"
MOVIES_PATH = current_dir / "data" / "movies.json"

# 전역 변수
model = None
item2genre = {} 
movie_metadata = {} 
ITEM_NUM = 0
GENRE_NUM = 12000

class Args:
    hidden_units = 64
    num_blocks = 2
    num_heads = 2
    dropout_rate = 0.2
    maxlen = 50
    device = 'cpu' # 간단한 테스트는 CPU로

ARGS = Args()

def load_resources():
    global model, item2genre, movie_metadata, ITEM_NUM
    
    print("🚀 리소스 로딩 시작...")
    
    if not os.path.exists(MOVIES_PATH):
        print(f"❌ Error: {MOVIES_PATH} 파일이 없습니다.")
        return False

    if not os.path.exists(MODEL_PATH):
        print(f"❌ Error: {MODEL_PATH} 파일이 없습니다. 먼저 학습을 진행하세요.")
        return False

    # 1. 영화 메타데이터 로드
    with open(MOVIES_PATH, 'r', encoding='utf-8') as f:
        movies = json.load(f)
        
    max_mid = 0
    for mid, info in movies.items():
        mid = int(mid)
        max_mid = max(max_mid, mid)
        movie_metadata[mid] = info
        
        # 장르 ID 매핑 (최대 3개, 패딩)
        g_ids = info.get('genre_ids', [])[:3]
        while len(g_ids) < 3: g_ids.append(0)
        item2genre[mid] = g_ids
        
    ITEM_NUM = max_mid + 1
    print(f"✅ 메타데이터 로드 완료 (Items: {ITEM_NUM})")
    
    # 2. 모델 생성 및 로드
    model = SASRec(user_num=None, item_num=ITEM_NUM, genre_num=GENRE_NUM, args=ARGS)
    
    try:
        state_dict = torch.load(MODEL_PATH, map_location=ARGS.device)
        model.load_state_dict(state_dict)
        model.eval()
        print(f"✅ 모델 가중치 로드 완료: {MODEL_PATH}")
    except Exception as e:
        print(f"❌ 모델 로드 중 에러 발생: {e}")
        return False
        
    return True

def get_recommendations(user_history, top_k=10):
    if model is None:
        print("Model not loaded.")
        return

    print(f"\n🔍 입력 히스토리 (최근 {len(user_history)}개):")
    for mid in user_history:
        title = movie_metadata.get(mid, {}).get('title', 'Unknown')
        print(f"  - [{mid}] {title}")
        
    # 1. Input 처리
    seq = user_history[-ARGS.maxlen:]
    pad_len = ARGS.maxlen - len(seq)
    log_seq = [0] * pad_len + seq
    
    log_seq_tensor = torch.tensor([log_seq], dtype=torch.long, device=ARGS.device)
    
    genre_seq = []
    for mid in log_seq:
        genre_seq.append(item2genre.get(mid, [0, 0, 0]))
    genre_seq_tensor = torch.tensor([genre_seq], dtype=torch.long, device=ARGS.device)
    
    # 2. Inference
    with torch.no_grad():
        log_feats = model.log2feats(log_seq_tensor, genre_seq_tensor)
        final_feat = log_feats[:, -1, :] 
        item_embs = model.item_emb.weight 
        logits = final_feat.matmul(item_embs.t()).squeeze(0)
        
    # 3. Filtering & Scoring
    watched_set = set(user_history)
    candidate_ids = []
    candidate_scores = []
    
    # 메타데이터에 있는 영화만 추천 대상으로
    # (학습 때 사용된 ID 범위 내에서)
    for mid in movie_metadata.keys():
        if mid not in watched_set and mid < len(logits):
            score = logits[mid].item()
            candidate_ids.append(mid)
            candidate_scores.append(score)
            
    # 4. Top-K
    candidate_ids = np.array(candidate_ids)
    candidate_scores = np.array(candidate_scores)
    
    top_indices = np.argsort(candidate_scores)[::-1][:top_k]
    
    print(f"\n✨ AI 추천 결과 (Top {top_k}):")
    for idx in top_indices:
        mid = candidate_ids[idx]
        score = candidate_scores[idx]
        info = movie_metadata.get(mid, {})
        print(f"  [{mid}] {info.get('title')} (점수: {score:.4f}) - {info.get('genres')}")

if __name__ == "__main__":
    if load_resources():
        # 테스트 케이스 1: 액션 영화를 많이 본 유저
        # 예: 1(더 립), 6(메이즈 러너), 13(어메이징 스파이더맨) - 가정
        # 실제 ID 확인 필요. movies.json 덤프 기반으로 임의 설정.
        # ID 6: 메이즈 러너 (코미디, 음악...?) -> 뭔가 장르 매핑이 이상하지만 일단 있는걸로 테스트
        # ID 34: 베놈 (엔터테인먼트, 스릴러)
        
        test_history = [34, 46, 50] # 베놈, 수퍼 소닉, 서울의 봄
        get_recommendations(test_history)
