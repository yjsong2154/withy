import torch
import numpy as np
import argparse
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from core.model import SASRec

def verify():
    parser = argparse.ArgumentParser()
    parser.add_argument('--hidden_units', type=int, default=50)
    parser.add_argument('--dropout_rate', type=float, default=0.2)
    parser.add_argument('--maxlen', type=int, default=200)
    parser.add_argument('--num_blocks', type=int, default=2)
    parser.add_argument('--num_heads', type=int, default=2) # 2 heads to test MHA dimensions
    parser.add_argument('--device', type=str, default='cpu')
    args = parser.parse_args()

    user_num = 100
    item_num = 100
    genre_num = 10

    print("Initializing model...")
    model = SASRec(user_num, item_num, genre_num, args)
    
    # Check if genre_weights are learnable parameters
    print("Checking genre_weights...")
    has_weights = False
    for name, param in model.named_parameters():
        if 'genre_weights' in name and param.requires_grad:
            has_weights = True
            print(f"✅ Found learnable genre_weights: {param.data}")
            break
    
    if not has_weights:
        print("❌ genre_weights not found or not learnable!")
        sys.exit(1)

    # Dummy input
    batch_size = 4
    seq_len = 50
    # Create dummy data
    log_seqs = torch.randint(1, item_num, (batch_size, seq_len))
    # Pad some values to 0 to test masking logic implicitly
    log_seqs[:, 40:] = 0 
    
    genre_seqs = torch.randint(1, genre_num, (batch_size, seq_len, 3))
    pos_seqs = torch.randint(1, item_num, (batch_size, seq_len))
    neg_seqs = torch.randint(1, item_num, (batch_size, seq_len))

    print("Running forward pass...")
    try:
        pos_logits, neg_logits = model(None, log_seqs, genre_seqs, pos_seqs, neg_seqs)
        print(f"✅ Forward pass successful.")
        print(f"Output shapes: pos_logits={pos_logits.shape}, neg_logits={neg_logits.shape}")
        
        expected_shape = (batch_size, seq_len)
        if pos_logits.shape == expected_shape and neg_logits.shape == expected_shape:
             print("✅ Output shapes match expected shapes.")
        else:
             print(f"❌ Shape mismatch! Expected {expected_shape}")
             sys.exit(1)

    except Exception as e:
        print(f"❌ Forward pass failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    verify()
