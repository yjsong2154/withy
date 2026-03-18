import torch
import numpy as np
import argparse
import sys
import time

# 모델 임포트
# 모델 임포트
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from core.model import SASRec

# ==========================================
# 1. 가상 데이터 (Movie & Genre Metadata)
# ==========================================
# 영화 ID 매핑: {ID: (Title, Genes)}
# 장르 코드: 1=Action, 2=Romance, 3=Sci-Fi, 4=Animation, 5=Horror
GENRE_MAP = {1: "Action", 2: "Romance", 3: "Sci-Fi", 4: "Animation", 5: "Horror"}

MOVIES = {
    # Action Sequence
    1: ("매트릭스 (Matrix)", [1, 3, 0]),       # Action, Sci-Fi
    2: ("존 윅 (John Wick)", [1, 0, 0]),       # Action
    3: ("매드맥스 (Mad Max)", [1, 3, 0]),      # Action, Sci-Fi
    4: ("터미네이터 (Terminator)", [1, 3, 0]), # Action, Sci-Fi
    5: ("다이하드 (Die Hard)", [1, 0, 0]),     # Action
    
    # Romance Sequence
    6: ("노트북 (The Notebook)", [2, 0, 0]),   # Romance
    7: ("어바웃타임 (About Time)", [2, 3, 0]), # Romance, Sci-Fi
    8: ("타이타닉 (Titanic)", [2, 1, 0]),      # Romance, Action
    9: ("라라랜드 (La La Land)", [2, 0, 0]),   # Romance
    10: ("비포 선라이즈 (Before Sunrise)", [2, 0, 0]), # Romance

    # Animation / Kids
    11: ("토이스토리 (Toy Story)", [4, 0, 0]), # Animation
    12: ("라이온킹 (Lion King)", [4, 0, 0]),   # Animation
    13: ("겨울왕국 (Frozen)", [4, 2, 0]),      # Animation, Romance
    
    # Horror
    14: ("컨저링 (The Conjuring)", [5, 0, 0]), # Horror
    15: ("겟아웃 (Get Out)", [5, 0, 0]),       # Horror
}

# 역방향 매핑 (이름으로 ID 찾기)
NAME_TO_ID = {info[0].split('(')[0].strip(): id for id, info in MOVIES.items()}

# ==========================================
# 2. 모델 설정 및 초기화
# ==========================================
def get_args():
    parser = argparse.ArgumentParser()
    parser.add_argument('--hidden_units', type=int, default=64)
    parser.add_argument('--num_blocks', type=int, default=2)
    parser.add_argument('--num_heads', type=int, default=2)
    parser.add_argument('--dropout_rate', type=float, default=0.1)
    parser.add_argument('--maxlen', type=int, default=10) # 짧은 시퀀스 테스트
    parser.add_argument('--device', type=str, default='cpu')
    args = parser.parse_args(args=[]) # Jupyter/Interactive 환경 대응
    return args

def train_dummy_patterns(model, args):
    """
    모델이 바보가 되지 않도록 아주 간단한 패턴을 '속성 과외(Micro-Training)' 시킴
    패턴 1: Action(1~5) -> Action(1~5)
    패턴 2: Romance(6~10) -> Romance(6~10)
    """
    print("⚡ 모델 속성 과외 중 (Micro-Training)... ", end="")
    optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
    criterion = torch.nn.BCEWithLogitsLoss()
    
    model.train()
    for _ in range(50): # 50 Epoch만 빠르게
        # Random Action Sequence
        log_seq = [1, 2, 3] # Matrix -> John Wick -> Mad Max
        pos_seq = [2, 3, 4] # Next items
        neg_seq = [6, 7, 8] # Wrong items (Romance)
        
        # Batch 화
        log_seqs = torch.tensor([log_seq]).to(args.device)
        pos_seqs = torch.tensor([pos_seq]).to(args.device)
        neg_seqs = torch.tensor([neg_seq]).to(args.device)
        
        # Genre Seqs 생성
        genre_seqs = torch.tensor([[MOVIES[i][1] for i in log_seq]]).to(args.device) # [1, 3, 3]
        
        pos_logits, neg_logits = model(None, log_seqs, genre_seqs, pos_seqs, neg_seqs)
        pos_labels = torch.ones(pos_logits.shape, device=args.device)
        neg_labels = torch.zeros(neg_logits.shape, device=args.device)
        
        loss = criterion(pos_logits, pos_labels) + criterion(neg_logits, neg_labels)
        
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        
    print("완료! (이제 모델이 액션 영화 뒤엔 액션 영화가 온다는 걸 압니다)")

# ==========================================
# 3. 추천 로직
# ==========================================
def recommend(model, movie_history, args):
    model.eval()
    
    # 1. 입력 시퀀스 전처리
    seq_len = len(movie_history)
    log_seq = np.zeros(args.maxlen, dtype=np.int32)
    start_idx = max(0, args.maxlen - seq_len)
    log_seq[start_idx:] = movie_history[-args.maxlen:] # Padding handling
    
    # 2. 장르 시퀀스 생성
    genre_seq = np.zeros((args.maxlen, 3), dtype=np.int32)
    for i, movie_id in enumerate(movie_history[-args.maxlen:]):
        genre_seq[start_idx + i] = MOVIES[movie_id][1]
        
    # 3. 텐서 변환 (모델 내부에서 처리하도록 Numpy 그대로 전달 or as_tensor 사용)
    # Warning 방지: list of ndarray -> single ndarray -> tensor
    log_seqs = torch.as_tensor(np.array([log_seq]), device=args.device).long()     # [1, maxlen]
    genre_seqs = torch.as_tensor(np.array([genre_seq]), device=args.device).long() # [1, maxlen, 3]
    
    # 4. 모델 추론 (Logits 계산)
    with torch.no_grad():
        final_feat = model.log2feats(log_seqs, genre_seqs)[:, -1, :] # 마지막 시점의 User Vector [1, Hidden]
        
        item_embs = model.item_emb.weight # [Item_Num+1, Hidden]
        # [1, Hidden] x [Hidden, Item_Num+1] -> [1, Item_Num+1]
        logits = final_feat.matmul(item_embs.transpose(0, 1))
        logits = logits.squeeze(0) # [Item_Num+1] 로 플랫하게 변환
        
        # 이미 본 영화는 제외 (마스킹)
        for mid in movie_history:
            logits[mid] = -float('inf')
        logits[0] = -float('inf') # Padding token 제외
            
        # Top-3 추출
        scores, indices = torch.topk(logits, 3)
        return indices.cpu().numpy().tolist()

# ==========================================
# 4. 메인 실행 (Interactive)
# ==========================================
def main():
    args = get_args()
    
    # 모델 초기화
    user_num = 100
    item_num = 20 # 더미 데이터가 적으므로 작게 설정
    genre_num = 10
    
    model = SASRec(user_num, item_num, genre_num, args).to(args.device)
    
    # ⚡ 학습되지 않은 모델은 랜덤하므로, 간단한 패턴 주입
    train_dummy_patterns(model, args)
    
    # ==========================================
    # 5. 데모 시나리오 (자동 실행)
    # ==========================================
    print("\n" + "="*40)
    print("🧪 데모 시나리오 실행 (Interactive Input 생략)")
    print("="*40)

    # Scenario 1: Action Lover
    history1 = [1, 2] # Matrix, John Wick
    print(f"\nScenario 1: 유저가 {[MOVIES[m][0] for m in history1]} 봤음")
    recs1 = recommend(model, history1, args)
    print(f"👉 AI 추천: {[MOVIES.get(r, ('Unknown',))[0] for r in recs1]}")
    
    # Scenario 2: Romance -> Action Mix
    history2 = [6, 7] # Notebook, About Time
    print(f"\nScenario 2: 유저가 {[MOVIES[m][0] for m in history2]} 봤음")
    recs2 = recommend(model, history2, args)
    print(f"👉 AI 추천: {[MOVIES.get(r, ('Unknown',))[0] for r in recs2]}")

    print("\n✅ 테스트 완료!")

if __name__ == "__main__":
    main()
