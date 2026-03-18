import os
import json
import time
import torch
import torch.nn as nn
import argparse
import pandas as pd
import numpy as np
from torch.utils.data import DataLoader, Dataset
from tqdm import tqdm

# 모델 정의 파일 가져오기
from model import SASRec
from utils import get_genre_mapping  # 기존 유틸 활용 (장르 매핑용)

# ==========================================
# 0. 설정
# ==========================================
DATA_DIR = "training/data"
SYNTHETIC_DATA_PATH = os.path.join(DATA_DIR, "synthetic_users.json")
MOVIELENS_DIR = os.path.join(DATA_DIR, "ml-latest-small")
MAPPING_PATH = os.path.join(DATA_DIR, "movielens_mapping.json")
PROJECT_MOVIES_PATH = "training/sasrec/data/movies.json" # ID 확인용

def get_args():
    parser = argparse.ArgumentParser()
    parser.add_argument('--batch_size', type=int, default=128)
    parser.add_argument('--lr', type=float, default=0.001)
    parser.add_argument('--maxlen', type=int, default=50)
    parser.add_argument('--hidden_units', type=int, default=64)
    parser.add_argument('--num_blocks', type=int, default=2)
    parser.add_argument('--num_heads', type=int, default=2) # 4 -> 2 (작은 모델)
    parser.add_argument('--dropout_rate', type=float, default=0.2)
    parser.add_argument('--num_epochs', type=int, default=50) # 충분히 학습
    parser.add_argument('--device', default='cuda' if torch.cuda.is_available() else 'cpu')
    parser.add_argument('--inference_only', action='store_true')
    return parser.parse_args(args=[]) # Jupyter 호환

# ==========================================
# 1. 데이터 로드 및 전처리 (Hybrid)
# ==========================================
def load_hybrid_data(maxlen):
    """
    1. 합성 데이터 로드
    2. MovieLens 데이터 로드 & 프로젝트 ID로 변환
    3. 두 데이터 병합하여 (User Sequence List) 반환
    """
    print("🔄 데이터 로딩 중...")
    
    # A. 합성 데이터 로드
    with open(SYNTHETIC_DATA_PATH, 'r', encoding='utf-8') as f:
        synthetic_users = json.load(f)
    
    sequences = []
    
    # 합성 데이터 -> 시퀀스 변환
    for u in synthetic_users:
        # timestamp 순으로 정렬되어 있다고 가정 (생성시 정렬함)
        seq = [interaction['movie_id'] for interaction in u['interactions']]
        if len(seq) > 3: # 너무 짧은 기록 제외
            sequences.append(seq)
    
    print(f"   - 합성 데이터 유저 수: {len(sequences)}")
    
    # B. MovieLens 데이터 로드 (파일이 있을 경우만)
    if os.path.exists(MAPPING_PATH) and os.path.exists(os.path.join(MOVIELENS_DIR, "ratings.csv")):
        with open(MAPPING_PATH, 'r') as f:
            # key(proj_id) -> val(ml_id)
            proj2ml = {int(k): int(v) for k, v in json.load(f).items()}
            # 역맵핑: ml_id -> proj_id
            ml2proj = {v: k for k, v in proj2ml.items()}
            
        ratings = pd.read_csv(os.path.join(MOVIELENS_DIR, "ratings.csv"))
        # 필요한 컬럼만
        ratings = ratings[['userId', 'movieId', 'timestamp']]
        
        # 프로젝트에 있는 영화(매핑된 영화)만 남기기
        ratings = ratings[ratings['movieId'].isin(ml2proj.keys())]
        
        # 유저별 그룹화 및 정렬
        grouped = ratings.sort_values('timestamp').groupby('userId')
        
        ml_sequences = []
        for user_id, group in grouped:
            # ML ID -> Project ID 변환
            seq = [ml2proj[mid] for mid in group['movieId'].tolist()]
            if len(seq) > 2: # 최소 2개 이상 본 유저만
                ml_sequences.append(seq)
                
        print(f"   - MovieLens 매칭 유저 수: {len(ml_sequences)}")
        sequences.extend(ml_sequences)
    else:
        print("⚠️ MovieLens 데이터 또는 매핑 파일이 없습니다. 합성 데이터만 사용합니다.")
        
    print(f"✅ 총 학습 시퀀스 수: {len(sequences)}")
    return sequences

# ==========================================
# 2. PyTorch Dataset & Utils
# ==========================================
class SASRecDataset(Dataset):
    def __init__(self, sequences, item_num, maxlen, genres_map):
        self.sequences = sequences
        self.item_num = item_num
        self.maxlen = maxlen
        self.genres_map = genres_map # item_id -> [g1, g2, g3]

    def __len__(self):
        return len(self.sequences)

    def __getitem__(self, idx):
        seq = self.sequences[idx]
        
        # Pos/Neg Sampling
        # [0, 1, 2, 3] -> Input: [0, 1, 2], Pos: [1, 2, 3]
        # 길이를 maxlen에 맞춤 (Truncate or Pad)
        
        # 학습을 위해 마지막 1개는 정답(Pos)으로 쓰고, 나머지는 Input으로 씀
        # SASRec Logseqs: [M1, M2, ..., Mn-1]
        # SASRec PosSeqs: [M2, M3, ..., Mn]
        
        # 시퀀스 자르기 (최근 maxlen개)
        seq = seq[-self.maxlen:]
        
        # 패딩 길이 계산
        pad_len = self.maxlen - len(seq)
        
        log_seq = [0] * pad_len + seq
        
        # 정답(Pos) 생성: log_seq를 한 칸 밈
        # 실제 구현에서는 전체 시퀀스에 대해 다 예측하므로,
        # log_seq: [0, A, B, C]
        # pos_seq: [A, B, C, D] (D는 다음 아이템... 근데 여기선 다음 아이템이 없으므로)
        
        # 보통 학습 시: [A, B, C, D] 리스트가 있으면
        # Input: [A, B, C]
        # Target: [B, C, D]
        # 이런 식으로 쌍을 만듭니다.
        
        # 여기서는 간단하게: 유저의 전체 시퀀스를 Input으로 넣고,
        # Self-Supervision으로 학습 (Masked/Next Token Prediction)
        # SASRec 원본 구현을 따름:
        
        # Input Sequnce (Padded)
        start_idx = len(log_seq) - len(seq) 
        
        ts_set = set(seq)
        pos_seq = np.zeros(self.maxlen, dtype=np.int32)
        neg_seq = np.zeros(self.maxlen, dtype=np.int32)
        
        for i, item_id in enumerate(seq):
            # Pos: 다음 아이템 (마지막 아이템은 예측용으로 남겨두거나, 그냥 자기지신?)
            # SASRec: Pos[t] is the item at t+1. 
            # If i is the last item, we don't have t+1 in this static seq. 
            # But usually we slice [:-1] for input and [1:] for pos.
            pass
            
        # 다시 작성: SASRec 학습용 데이터 포맷
        # Input: [p, p, A, B, C]
        # Pos:   [p, A, B, C, D]
        # Neg:   [p, N, N, N, N]
        
        # 데이터가 [A, B, C, D] 라면
        # Train Input: [A, B, C]
        # Train Pos:   [B, C, D]
        
        train_seq = seq[:-1]
        target_seq = seq[1:]
        
        pad_len = self.maxlen - len(train_seq)
        log_seq = [0] * pad_len + train_seq
        pos_seq = [0] * pad_len + target_seq
        
        # Negative Sampling
        neg_list = []
        for _ in range(self.maxlen):
            # 랜덤 영화 뽑기
            neg = np.random.randint(1, self.item_num + 1)
            while neg in ts_set: # 본 영화 제외
                neg = np.random.randint(1, self.item_num + 1)
            neg_list.append(neg)
        neg_seq = neg_list
        
        # Genre Sequence 생성
        genre_seq = []
        for item_id in log_seq:
            if item_id == 0:
                genre_seq.append([0, 0, 0])
            else:
                genre_seq.append(self.genres_map.get(item_id, [0, 0, 0])) # 없으면 0
        
        return (torch.tensor(log_seq, dtype=torch.long),
                torch.tensor(genre_seq, dtype=torch.long),
                torch.tensor(pos_seq, dtype=torch.long),
                torch.tensor(neg_seq, dtype=torch.long))

def get_real_item_genre_map(movies_path, genre_num):
    """실제 movies.json에서 아이템->장르 매핑 생성"""
    with open(movies_path, 'r', encoding='utf-8') as f:
        movies = json.load(f)
        
    item2genre = {}
    item_ids = []
    
    for mid, info in movies.items():
        mid = int(mid)
        item_ids.append(mid)
        g_ids = info.get('genre_ids', [])
        # 3개로 맞추기 (Padding or Truncate)
        g_ids = g_ids[:3] 
        while len(g_ids) < 3:
            g_ids.append(0)
        item2genre[mid] = g_ids
        
    # max item num 확인
    max_item_id = max(item_ids) if item_ids else 0
    item2genre[0] = [0, 0, 0] # Pad
    
    return item2genre, max_item_id

# ==========================================
# 3. 학습 루프
# ==========================================
def train():
    args = get_args()
    print("🚀 학습 시작...")
    
    # 1. 영화 메타데이터 로드
    # 실제 장르 갯수 확인 필요. 일단 대략 20개로 가정하거나 genres.json 카운트
    # 여기선 40까지 넉넉히 잡음 (장르 ID가 10765 같이 큰 수가 있을 수 있으므로 매핑 필요하지만, 
    # 현재 movies.json의 genre_ids는 TMDB ID일 가능성 높음. 
    # -> download_movielens 결과 보면 장르 ID가 큼. 
    # -> Embedding size를 크게 잡거나, ID를 압축(Re-indexing)해야 함.
    # -> 간편하게: ID 그대로 쓰고 Embedding Table을 크게 잡자 (최대 12000 정도)
    REAL_GENRE_MAX_ID = 12000 
    
    item2genre, item_num = get_real_item_genre_map(PROJECT_MOVIES_PATH, REAL_GENRE_MAX_ID)
    print(f"📦 총 영화 수: {item_num}")
    
    # 2. 데이터 로드
    sequences = load_hybrid_data(args.maxlen)
    
    # 3. 데이터셋 & 로더
    # 유저 수는 중요하지 않음 (임베딩 없음), 아이템 수만 중요
    dataset = SASRecDataset(sequences, item_num, args.maxlen, item2genre)
    dataloader = DataLoader(dataset, batch_size=args.batch_size, shuffle=True)
    
    # 4. 모델 초기화
    # 유저 임베딩 안씀 -> user_num=None or Dummy
    model = SASRec(user_num=10, item_num=item_num, genre_num=REAL_GENRE_MAX_ID, args=args).to(args.device)
    
    criterion = nn.BCEWithLogitsLoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=args.lr)
    
    # 5. Epoch Loop
    best_loss = float('inf')
    
    for epoch in range(1, args.num_epochs + 1):
        model.train()
        total_loss = 0
        
        # TQDM Progress Bar
        pbar = tqdm(dataloader, desc=f"Epoch {epoch}/{args.num_epochs}", unit="batch")
        
        for log_seqs, genre_seqs, pos_seqs, neg_seqs in pbar:
            log_seqs = log_seqs.to(args.device)
            genre_seqs = genre_seqs.to(args.device)
            pos_seqs = pos_seqs.to(args.device)
            neg_seqs = neg_seqs.to(args.device)
            
            # Forward
            pos_logits, neg_logits = model(None, log_seqs, genre_seqs, pos_seqs, neg_seqs)
            
            pos_labels = torch.ones_like(pos_logits)
            neg_labels = torch.zeros_like(neg_logits)
            
            loss = criterion(pos_logits, pos_labels) + criterion(neg_logits, neg_labels)
            
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            
            total_loss += loss.item()
            pbar.set_postfix({'loss': loss.item()})
            
        avg_loss = total_loss / len(dataloader)
        print(f"   Epoch {epoch} Done. Avg Loss: {avg_loss:.4f}")
        
        # Save Best Model
        if avg_loss < best_loss:
            best_loss = avg_loss
            save_path = "training/sasrec_best.pth"
            torch.save(model.state_dict(), save_path)
            # print(f"   💾 모델 저장됨: {save_path}")
            
    print(f"\n🎉 학습 완료! 최종 Best Loss: {best_loss:.4f}")

if __name__ == "__main__":
    train()
