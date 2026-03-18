import numpy as np
import torch

def get_genre_mapping(item_num, genre_num):
    """
    Creates a dummy mapping of item_id -> [genre_id1, genre_id2, genre_id3]
    """
    item2genre = {}
    for i in range(1, item_num + 1):
        # Randomly assign 1 to 3 unique genres (replace=False)
        num_genres_for_item = np.random.randint(1, 4) 
        genres = np.random.choice(range(1, genre_num + 1), size=num_genres_for_item, replace=False).tolist()
        
        # Pad with 0 if less than 3
        while len(genres) < 3:
            genres.append(0)
            
        item2genre[i] = genres
        
    # Padding item (0) has [0, 0, 0] genres
    item2genre[0] = [0, 0, 0]
    return item2genre

def generate_dummy_data(user_num, item_num, maxlen):
    """
    Generates dummy user sequences for testing.
    """
    dataset = []
    for u in range(user_num):
        seq_len = np.random.randint(5, maxlen)
        seq = np.random.randint(1, item_num + 1, size=seq_len).tolist()
        dataset.append(seq)
    return dataset

def get_batch(dataset, item2genre, batch_size, maxlen, device='cpu'):
    """
    Returns a batch of (log_seqs, genre_seqs, pos_seqs, neg_seqs)
    """
    indices = np.random.choice(len(dataset), size=batch_size)
    
    log_seqs = []
    genre_seqs = []
    pos_seqs = []
    neg_seqs = []
    
    for idx in indices:
        seq = dataset[idx]
        
        # Create input (log_seqs) and target (pos_seqs)
        # Standard SASRec training: Input=[:-1], Target=[1:]
        # For simplicity in this verifiction, we'll just take last maxlen
        
        pad_len = maxlen - len(seq)
        if pad_len > 0:
            seq_padded = [0] * pad_len + seq
        else:
            seq_padded = seq[-maxlen:]
            
        # log_seqs (input history) - let's just use the sequence itself for shape test
        # In real training: inputs = seq[:-1], pos = seq[1:]
        # Here we just want to verify dimensions match
        
        curr_log_seq = seq_padded
        
        # Generate Genre Seqs corresponding to Item Seqs
        curr_genre_seq = [item2genre[item_id] for item_id in curr_log_seq]
        
        # Dummy Pos/Neg (for forward pass)
        curr_pos_seq = seq_padded # dummy
        curr_neg_seq = [1] * maxlen # dummy
        
        log_seqs.append(curr_log_seq)
        genre_seqs.append(curr_genre_seq)
        pos_seqs.append(curr_pos_seq)
        neg_seqs.append(curr_neg_seq)
        
    return (np.array(log_seqs), 
            np.array(genre_seqs), # [Batch, Seq, 3]
            np.array(pos_seqs),
            np.array(neg_seqs))
