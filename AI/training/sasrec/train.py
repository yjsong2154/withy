import os
import json
import time
import torch
import torch.nn as nn
import argparse
import numpy as np
from torch.utils.data import DataLoader, Dataset
from tqdm import tqdm
import sys
from pathlib import Path

# 현재 스크립트 위치(training/sasrec)를 시스템 경로에 추가
current_dir = Path(__file__).parent
sys.path.append(str(current_dir))

# 모델 정의 파일 가져오기 (같은 폴더)
from model import SASRec

# ==========================================
# 0. 설정
# ==========================================
# 현재 파일(train.py) 기준 경로 설정
current_dir = Path(__file__).parent
DATA_DIR = current_dir / "data" 
FINAL_DATA_PATH = DATA_DIR / "final_train_data.pt"
PROJECT_MOVIES_PATH = DATA_DIR / "movies.json" 

def get_args():
    parser = argparse.ArgumentParser()
    parser.add_argument('--batch_size', type=int, default=128)
    parser.add_argument('--lr', type=float, default=0.001)
    parser.add_argument('--maxlen', type=int, default=50) # 시퀀스 최대 길이
    parser.add_argument('--hidden_units', type=int, default=64)
    parser.add_argument('--num_blocks', type=int, default=2)
    parser.add_argument('--num_heads', type=int, default=2) 
    parser.add_argument('--dropout_rate', type=float, default=0.2)
    parser.add_argument('--num_epochs', type=int, default=100) # 데이터가 적으니 Epoch을 늘림
    parser.add_argument('--device', default='cuda' if torch.cuda.is_available() else 'cpu')
    parser.add_argument('--inference_only', action='store_true')
    return parser.parse_args(args=[]) 

# ==========================================
# 1. Dataset Class
# ==========================================
class SASRecDataset(Dataset):
    def __init__(self, sequences, item_num, maxlen, genres_map):
        self.sequences = sequences
        self.item_num = item_num
        self.maxlen = maxlen
        self.genres_map = genres_map 

    def __len__(self):
        return len(self.sequences)

    def __getitem__(self, idx):
        # 원본 시퀀스 (예: [1, 2, 3, 4])
        seq = self.sequences[idx]
        
        # 학습용 데이터 생성
        # Input: [1, 2, 3] -> Target: [2, 3, 4]
        
        # 길이가 1개면 학습 불가 (최소 2개)
        if len(seq) < 2:
            return self.__getitem__(np.random.randint(0, len(self.sequences)))

        # Maxlen에 맞춰 자르기 (가장 최근 데이터 유지)
        if len(seq) > self.maxlen + 1:
             seq = seq[-(self.maxlen + 1):]
        
        # Input / Target 분리
        # seq: [A, B, C, D] -> input: [A, B, C], target: [B, C, D]
        # 길이를 맞추기 위해 패딩
        
        # 더 간단한 방식:
        # 전체 시퀀스를 그냥 maxlen만큼 채우고,
        # 모델 내부에서 Masking으로 처리? (SASRec 원본 방식)
        
        # 여기서는 원본 LogSeq와 PosSeq/NegSeq를 미리 만듭니다.
        
        # 1. Truncate
        seq = seq[-self.maxlen:]
        
        # 2. Pad
        pad_len = self.maxlen - len(seq)
        log_seq = [0] * pad_len + seq
        
        # 3. Pos/Neg Sampling
        pos_seq = np.zeros(self.maxlen, dtype=np.int32)
        neg_seq = np.zeros(self.maxlen, dtype=np.int32)
        
        ts_set = set(seq)
        
        for i in range(len(seq)): 
            # item: log_seq에서 0이 아닌 부분
            # 실제 seq의 index i
            
            # Pos Item: 다음 아이템
            if i < len(seq) - 1:
                pos_seq[pad_len + i] = seq[i + 1]
            else:
                # 마지막 아이템의 다음은? 
                # 학습 땐 보통 마지막 예측은 제외하거나, 자기 자신으로 두기도 함.
                # 엄밀히는 log_seq=[A,B,C] -> pos_seq=[B,C,D] (Next Item)
                # 현재 seq가 [A,B,C]라면, input=[A,B], pos=[B,C]
                pass
        
        # 재수정:
        # Data: [1, 2, 3, 4, 5]
        # Train Input: [1, 2, 3, 4]
        # Train Target: [2, 3, 4, 5]
        
        train_seq = seq[:-1]
        target_seq = seq[1:]
        
        pad_len_train = self.maxlen - len(train_seq)
        
        log_seq = [0] * pad_len_train + train_seq
        pos_seq = [0] * pad_len_train + target_seq
        
        # Negative Sampling
        for i in range(self.maxlen):
            neg = np.random.randint(1, self.item_num + 1)
            while neg in ts_set:
                neg = np.random.randint(1, self.item_num + 1)
            neg_seq[i] = neg
            
        # Genre Mapping
        genre_seq = []
        for item_id in log_seq:
            if item_id == 0:
                genre_seq.append([0, 0, 0])
            else:
                genre_seq.append(self.genres_map.get(item_id, [0, 0, 0]))
                
        return (torch.tensor(log_seq, dtype=torch.long),
                torch.tensor(genre_seq, dtype=torch.long),
                torch.tensor(pos_seq, dtype=torch.long),
                torch.tensor(neg_seq, dtype=torch.long))

# ==========================================
# 2. Helper Functions
# ==========================================
def load_final_data():
    if not FINAL_DATA_PATH.exists():
        raise FileNotFoundError(f"데이터 파일이 없습니다: {FINAL_DATA_PATH}\n 'python prepare_data.py'를 먼저 실행하세요.")
    return torch.load(FINAL_DATA_PATH)

def get_item2genre(movies_path, max_item_id=12000):
    with open(movies_path, 'r', encoding='utf-8') as f:
        movies = json.load(f)
    
    item2genre = {}
    item2genre[0] = [0, 0, 0]
    
    for mid, info in movies.items():
        mid = int(mid)
        # 3개로 맞춤
        g_ids = info.get('genre_ids', [])[:3]
        while len(g_ids) < 3:
            g_ids.append(0)
        item2genre[mid] = g_ids
        
    return item2genre

# ==========================================
# 3. Training Loop
# ==========================================
def train():
    args = get_args()
    print(f"🚀 학습 시작 (Device: {args.device})")
    print(f"📂 데이터 로드: {FINAL_DATA_PATH}")
    
    # 데이터 로드
    sequences = load_final_data()
    print(f"📊 총 학습 시퀀스: {len(sequences)}")
    
    # 메타데이터 로드
    # 아이템 ID는 MovieLens가 섞여서 큼 -> 넉넉하게 잡음 or 매핑 정보 활용
    # 안전하게 15000 정도로 설정 (ml-small max movieId가 190000대..?? 아님, default는 movieId 그대로 씀)
    # 확인: prepare_data.py에서 re-indexing 안함. 그냥 movieId 씀.
    # MovieLens movieId는 최대 193609. Embedding Table 터짐.
    # -> prepare_data.py에서 re-indexing이 필요했음.
    # -> 또는 여기서 max(sequence) 확인해서 설정.
    
    # Max Item ID 확인
    max_item_id = 0
    for seq in sequences:
        if seq:
            max_item_id = max(max_item_id, max(seq))
    print(f"🔢 최대 Item ID: {max_item_id}")
    
    # 충분한 크기로 설정 (Pad + 1)
    ITEM_NUM = max_item_id + 1
    GENRE_NUM = 12000 # 장르는 그대로
    
    item2genre = get_item2genre(PROJECT_MOVIES_PATH)
    
    # Dataset
    dataset = SASRecDataset(sequences, ITEM_NUM, args.maxlen, item2genre)
    dataloader = DataLoader(dataset, batch_size=args.batch_size, shuffle=True)
    
    # Model
    model = SASRec(user_num=None, item_num=ITEM_NUM, genre_num=GENRE_NUM, args=args).to(args.device)
    
    criterion = nn.BCEWithLogitsLoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=args.lr)
    
    best_loss = float('inf')
    
    for epoch in range(1, args.num_epochs + 1):
        model.train()
        total_loss = 0
        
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
            
            # Loss: Pos는 1로, Neg는 0으로
            loss = criterion(pos_logits, pos_labels) + criterion(neg_logits, neg_labels)
            
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            
            total_loss += loss.item()
            pbar.set_postfix({'loss': loss.item()})
        
        avg_loss = total_loss / len(dataloader)
        
        # Save Best Model
        if avg_loss < best_loss:
            best_loss = avg_loss
            # 상위 폴더(sasrec/)에 저장
            save_path = current_dir / "sasrec_best.pth"
            torch.save(model.state_dict(), save_path)
            
    print(f"\n🎉 학습 완료! Best Loss: {best_loss:.4f}")
    print(f"💾 모델 저장됨: {save_path}")

if __name__ == '__main__':
    train()
