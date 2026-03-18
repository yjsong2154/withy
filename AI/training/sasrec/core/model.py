import numpy as np
import torch
import torch.nn as nn

class PointWiseFeedForward(torch.nn.Module):
    def __init__(self, hidden_units, dropout_rate):
        super(PointWiseFeedForward, self).__init__()
        # 1D Convolution -> Linear (Modernization)
        self.linear1 = torch.nn.Linear(hidden_units, hidden_units)
        self.dropout1 = torch.nn.Dropout(p=dropout_rate)
        # ReLU -> GELU (Modernization)
        self.act = torch.nn.GELU()
        self.linear2 = torch.nn.Linear(hidden_units, hidden_units)
        self.dropout2 = torch.nn.Dropout(p=dropout_rate)

    def forward(self, inputs):
        # inputs: [Batch, Seq_Len, Hidden] 
        # No transpose needed for Linear
        x = self.linear1(inputs)
        x = self.dropout1(x)
        x = self.act(x)
        x = self.linear2(x)
        x = self.dropout2(x)
        
        # Residual connection is handled in TransformerBlock now
        return x

class TransformerBlock(torch.nn.Module):
    def __init__(self, hidden_units, num_heads, dropout_rate):
        super(TransformerBlock, self).__init__()
        
        self.ln1 = torch.nn.LayerNorm(hidden_units, eps=1e-8)
        self.ln2 = torch.nn.LayerNorm(hidden_units, eps=1e-8)
        
        # batch_first=True makes handling dimensions easier [Batch, Seq, Feature]
        self.mha = torch.nn.MultiheadAttention(hidden_units, num_heads, dropout_rate, batch_first=True)
        self.ffn = PointWiseFeedForward(hidden_units, dropout_rate)

    def forward(self, seqs, attention_mask):
        # Pre-LayerNorm Architecture:
        # x = x + Attention(LayerNorm(x))
        # x = x + FFN(LayerNorm(x))
        
        # 1. Self-Attention Block
        norm_seqs = self.ln1(seqs)
        mha_outputs, _ = self.mha(norm_seqs, norm_seqs, norm_seqs, attn_mask=attention_mask, need_weights=False)
        seqs = seqs + mha_outputs # Residual
        
        # 2. Feed-Forward Block
        norm_seqs = self.ln2(seqs)
        ffn_outputs = self.ffn(norm_seqs)
        seqs = seqs + ffn_outputs # Residual
        
        return seqs

class SASRec(nn.Module):
    def __init__(self, user_num, item_num, genre_num, args):
        super(SASRec, self).__init__()
        
        self.user_num = user_num
        self.item_num = item_num
        self.genre_num = genre_num
        self.dev = args.device

        # 1. Item Embedding
        self.item_emb = nn.Embedding(self.item_num + 1, args.hidden_units, padding_idx=0)
        
        # 2. Genre Embedding
        self.genre_emb = nn.Embedding(self.genre_num + 1, args.hidden_units, padding_idx=0)
        
        # ✅ [핵심 변경] Learnable Genre Weights
        # Initialize with specific values but make them trainable
        self.genre_weights = nn.Parameter(torch.tensor([1.0, 0.5, 0.3]), requires_grad=True)
        
        # 3. Position Embedding
        self.pos_emb = nn.Embedding(args.maxlen, args.hidden_units)
        
        self.emb_dropout = nn.Dropout(args.dropout_rate)

        # Transformer Blocks (Modularized)
        self.blocks = nn.ModuleList([
            TransformerBlock(args.hidden_units, args.num_heads, args.dropout_rate)
            for _ in range(args.num_blocks)
        ])

        self.last_layernorm = torch.nn.LayerNorm(args.hidden_units, eps=1e-8)

    def log2feats(self, log_seqs, genre_seqs):
        # log_seqs: [Batch, Seq_Len]
        # genre_seqs: [Batch, Seq_Len, 3]

        seqs = self.item_emb(torch.as_tensor(log_seqs, device=self.dev).long())
        seqs *= self.item_emb.embedding_dim ** 0.5
        
        # ---------------------------------------------------------
        # ✅ [핵심 변경] Genre Embedding with Learnable Weights
        # ---------------------------------------------------------
        # 1. 장르 임베딩 뽑기 -> [Batch, Seq, 3, Hidden]
        genre_vectors = self.genre_emb(torch.as_tensor(genre_seqs, device=self.dev).long())
        
        # 2. 중요도 가중치 (Broadcasting & Learnable)
        # self.genre_weights: [3] -> [1, 1, 3, 1] for broadcasting
        # Weights are now learnable parameters
        weights = self.genre_weights.view(1, 1, -1, 1)
        
        # 3. 가중치 곱하기
        weighted_genres = genre_vectors * weights 
        
        # 4. 합치기 (Sum Pooling) -> [Batch, Seq, Hidden]
        genre_combined = weighted_genres.sum(dim=2)
        
        # 5. 최종 결합: Item + Genre + Position
        seqs += genre_combined
        
        positions = np.tile(np.array(range(log_seqs.shape[1])), [log_seqs.shape[0], 1])
        seqs += self.pos_emb(torch.LongTensor(positions).to(self.dev))
        
        seqs = self.emb_dropout(seqs)

        # Causality Masking
        tl = seqs.shape[1]
        attention_mask = ~torch.tril(torch.ones((tl, tl), dtype=torch.bool, device=self.dev))
        
        # Timeline Masking (Padding Masking)
        timeline_mask = torch.BoolTensor(log_seqs == 0).to(self.dev)
        # Expand for broadcasting in Transformer blocks if needed, 
        # but usually MHA key_padding_mask handles this.
        # In original SASRec, they manually multiplied masking.
        # With Pre-LayerNorm and standard MHA, we can stick to the original SASRec logic of "zeroing out" padded items 
        # at the end of block, or trust the attention mask. 
        # The key_padding_mask argument in MHA is better for standard implementation, 
        # but let's replicate the original "zeroing out" behavior to be safe if that was intended for FFN too.
        # However, improved masking is cleaner. let's keep it simple and consistent with new MHA.
        # Just passing the causal mask to MHA is usually enough for the attention part.
        # For the FFN part, we might want to mask zero-padded items zero again to avoid noise accumulation, 
        # though LayerNorm usually handles it.
        
        # Let's apply the masking logic as a post-processing step for the padding explicitly 
        # if we want to mimic the original strict zeroing. 
        # Original: seqs *= ~timeline_mask.unsqueeze(-1) inside the loop.
        
        for block in self.blocks:
            seqs = block(seqs, attention_mask)
            # Re-apply padding mask to keep padded positions zero (Strict SASRec style)
            seqs *= ~timeline_mask.unsqueeze(-1)

        log_feats = self.last_layernorm(seqs) # (Batch, Seq, Hidden)

        return log_feats

    def forward(self, user_ids, log_seqs, genre_seqs, pos_seqs, neg_seqs):
        # Training logic
        log_feats = self.log2feats(log_seqs, genre_seqs) # (Batch, Seq, Hidden)

        pos_embs = self.item_emb(torch.LongTensor(pos_seqs).to(self.dev))
        neg_embs = self.item_emb(torch.LongTensor(neg_seqs).to(self.dev))

        # (Batch, Seq, Hidden) * (Batch, Seq, Hidden) -> (Batch, Seq)
        pos_logits = (log_feats * pos_embs).sum(dim=-1)
        neg_logits = (log_feats * neg_embs).sum(dim=-1)

        return pos_logits, neg_logits
