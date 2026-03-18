import os

# GPU Configuration
os.environ["CUDA_DEVICE_ORDER"]= "PCI_BUS_ID"
os.environ["CUDA_VISIBLE_DEVICES"]= "6"

import time
import torch
import argparse
import numpy as np

# 현재 스크립트(run/)의 상위 폴더(training/)를 sys.path에 추가
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from core.model import SASRec
from core.utils import get_genre_mapping, generate_dummy_data, get_batch
from tqdm import tqdm

def train(model, dataset, item2genre, args):
    criterion = torch.nn.BCEWithLogitsLoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=args.lr, betas=(0.9, 0.98))
    
    num_batch = len(dataset) // args.batch_size
    
    for epoch in range(1, args.num_epochs + 1):
        model.train()
        epoch_loss = 0.0
        
        # Shuffle dataset
        np.random.shuffle(dataset)
        
        tqdm_bar = tqdm(range(num_batch), desc=f"Epoch {epoch}/{args.num_epochs}")
        for step in tqdm_bar:
            # Get Batch
            # NOTE: For real data, you'd want a more robust DataLoader
            # Here we manually batch the list for simplicity as per prototype plan
            indices = np.random.choice(len(dataset), size=args.batch_size) 
            
            # Using get_batch verify generic batch generation
            # Real implementation might need sequential slicing for deterministic epochs
            log_seqs, genre_seqs, pos_seqs, neg_seqs = get_batch(dataset, item2genre, args.batch_size, args.maxlen)
            
            # Helper to generate logits
            # model forward returns (pos_logits, neg_logits)
            pos_logits, neg_logits = model(None, log_seqs, genre_seqs, pos_seqs, neg_seqs)
            
            # Labels
            pos_labels = torch.ones(pos_logits.shape, device=args.device)
            neg_labels = torch.zeros(neg_logits.shape, device=args.device)
            
            # Optimization
            optimizer.zero_grad()
            indices = np.where(pos_seqs != 0)
            
            loss = criterion(pos_logits[indices], pos_labels[indices])
            loss += criterion(neg_logits[indices], neg_labels[indices])
            
            loss.backward()
            optimizer.step()
            
            epoch_loss += loss.item()
            tqdm_bar.set_postfix(loss=loss.item())
            
        print(f"Epoch {epoch} complete. Avg Loss: {epoch_loss / num_batch:.4f}")
        
        # Save checkpoint every 5 epochs
        if epoch % 5 == 0:
            save_path = os.path.join(os.path.dirname(__file__), '..', 'checkpoints', f"sasrec_epoch_{epoch}.pth")
            torch.save(model.state_dict(), save_path)
            print(f"Model saved to {save_path}")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--hidden_units', type=int, default=64)
    parser.add_argument('--maxlen', type=int, default=50)
    parser.add_argument('--dropout_rate', type=float, default=0.1)
    parser.add_argument('--num_blocks', type=int, default=2)
    parser.add_argument('--num_heads', type=int, default=1)
    parser.add_argument('--batch_size', type=int, default=128)
    parser.add_argument('--lr', type=float, default=0.001)
    parser.add_argument('--num_epochs', type=int, default=20)
    parser.add_argument('--device', default='cuda' if torch.cuda.is_available() else 'cpu')
    
    args = parser.parse_args()
    
    print(f"Training on {args.device}")
    
    # 1. Data Setup (Using Dummy Data for now)
    # TODO: Replace with Real Data Loading
    user_num = 1000
    item_num = 5000
    genre_num = 20
    
    item2genre = get_genre_mapping(item_num, genre_num)
    dataset = generate_dummy_data(user_num, item_num, args.maxlen)
    
    print(f"Dataset Size: {len(dataset)}")
    
    # 2. Model Setup
    model = SASRec(user_num, item_num, genre_num, args).to(args.device)
    
    # 3. Start Training
    train(model, dataset, item2genre, args)

if __name__ == '__main__':
    main()
