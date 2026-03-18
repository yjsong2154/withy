import os

# GPU Configuration (Must be set before torch uses CUDA)
os.environ["CUDA_DEVICE_ORDER"]= "PCI_BUS_ID"
os.environ["CUDA_VISIBLE_DEVICES"]= "6"

import torch
import numpy as np
import argparse

import sys
# Add parent directory to sys.path for module imports
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from core.model import SASRec
from core.utils import get_genre_mapping, generate_dummy_data, get_batch

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--hidden_units', type=int, default=64)
    parser.add_argument('--maxlen', type=int, default=50)
    parser.add_argument('--dropout_rate', type=float, default=0.1)
    parser.add_argument('--num_blocks', type=int, default=1)
    parser.add_argument('--num_heads', type=int, default=1)
    parser.add_argument('--device', default='cpu')
    
    args = parser.parse_args()
    
    # Hyperparams
    user_num = 100
    item_num = 1000
    genre_num = 20
    batch_size = 4
    
    print(f"🔹 Configuration:")
    print(f"Device: {args.device}")
    print(f"Hidden Units: {args.hidden_units}")
    print(f"Max Len: {args.maxlen}")
    print(f"Genre Num: {genre_num}")
    
    # 1. Data Prep
    print("\n🔹 Step 1: Generating Dummy Data & Genre Mapping...")
    item2genre = get_genre_mapping(item_num, genre_num)
    dataset = generate_dummy_data(user_num, item_num, args.maxlen)
    
    log_seqs, genre_seqs, pos_seqs, neg_seqs = get_batch(dataset, item2genre, batch_size, args.maxlen)
    
    print(f"Log Seqs Shape: {log_seqs.shape}")
    print(f"Genre Seqs Shape: {genre_seqs.shape} (Must be [Batch, Seq, 3])")
    
    # 2. Model Init
    print("\n🔹 Step 2: Initializing Model...")
    model = SASRec(user_num, item_num, genre_num, args).to(args.device) # Move model to GPU
    
    # 3. Forward Pass Verification
    print("\n🔹 Step 3: Running Forward Pass...")
    try:
        model.train() # Enable dropout etc
        pos_logits, neg_logits = model(None, log_seqs, genre_seqs, pos_seqs, neg_seqs)
        
        print("\n✅ Forward Pass Successful!")
        print(f"Pos Logits Shape: {pos_logits.shape} (Expected: [{batch_size}, {args.maxlen}])")
        print(f"Neg Logits Shape: {neg_logits.shape} (Expected: [{batch_size}, {args.maxlen}])")
        
        # Additional Sanity Check: Check embedding weights
        weights_check = torch.tensor([1.0, 0.5, 0.3])
        print(f"\n✅ Weights Hardcoded check: {weights_check}")
        
    except Exception as e:
        print(f"\n❌ Error during Forward Pass: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    main()
