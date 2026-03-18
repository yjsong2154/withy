import numpy as np
import torch
import torch.nn as nn

class PointWiseFeedForward(torch.nn.Module):
    def __init__(self, hidden_units, dropout_rate):

        super(PointWiseFeedForward, self).__init__()

        self.conv1 = torch.nn.Conv1d(hidden_units, hidden_units, kernel_size=1)
        self.dropout1 = torch.nn.Dropout(p=dropout_rate)
        self.relu = torch.nn.ReLU()
        self.conv2 = torch.nn.Conv1d(hidden_units, hidden_units, kernel_size=1)
        self.dropout2 = torch.nn.Dropout(p=dropout_rate)

    def forward(self, inputs):
        outputs = self.dropout2(self.conv2(self.relu(self.dropout1(self.conv1(inputs.transpose(-1, -2))))))
        outputs = outputs.transpose(-1, -2) # as Conv1D requires (N, C, Length)
        outputs += inputs
        return outputs

class SASRec(nn.Module):
    def __init__(self, user_num, item_num, genre_num, args):
        super(SASRec, self).__init__()
        
        self.user_num = user_num
        self.item_num = item_num
        self.genre_num = genre_num
        self.dev = args.device

        # 1. Item Embedding
        self.item_emb = nn.Embedding(self.item_num + 1, args.hidden_units, padding_idx=0)
        
        # 2. Genre Embedding (Weighted)
        self.genre_emb = nn.Embedding(self.genre_num + 1, args.hidden_units, padding_idx=0)
        
        # 3. Position Embedding
        self.pos_emb = nn.Embedding(args.maxlen, args.hidden_units)
        
        self.emb_dropout = nn.Dropout(args.dropout_rate)

        # Transformer Blocks (Simplified for this example, usually multiple layers)
        self.attention_layernorms = torch.nn.ModuleList() # to be Q for self-attention
        self.attention_layers = torch.nn.ModuleList()
        self.forward_layernorms = torch.nn.ModuleList()
        self.forward_layers = torch.nn.ModuleList()

        self.last_layernorm = torch.nn.LayerNorm(args.hidden_units, eps=1e-8)

        for _ in range(args.num_blocks):
            new_attn_layernorm = torch.nn.LayerNorm(args.hidden_units, eps=1e-8)
            self.attention_layernorms.append(new_attn_layernorm)

            new_attn_layer =  torch.nn.MultiheadAttention(args.hidden_units,
                                                            args.num_heads,
                                                            args.dropout_rate)
            self.attention_layers.append(new_attn_layer)

            new_fwd_layernorm = torch.nn.LayerNorm(args.hidden_units, eps=1e-8)
            self.forward_layernorms.append(new_fwd_layernorm)

            new_fwd_layer = PointWiseFeedForward(args.hidden_units, args.dropout_rate)
            self.forward_layers.append(new_fwd_layer)

    def log2feats(self, log_seqs, genre_seqs):
        # log_seqs: [Batch, Seq_Len]
        # genre_seqs: [Batch, Seq_Len, 3]

        seqs = self.item_emb(torch.as_tensor(log_seqs, device=self.dev, dtype=torch.long))
        seqs *= self.item_emb.embedding_dim ** 0.5
        
        # ---------------------------------------------------------
        # ✅ [핵심 변경] Genre Embedding with Weights
        # ---------------------------------------------------------
        # 1. 장르 임베딩 뽑기 -> [Batch, Seq, 3, Hidden]
        genre_vectors = self.genre_emb(torch.as_tensor(genre_seqs, device=self.dev, dtype=torch.long))
        
        # 2. 중요도 가중치 (Broadcasting)
        # 1순위=1.0, 2순위=0.5, 3순위=0.3
        weights = torch.tensor([1.0, 0.5, 0.3]).to(self.dev)
        weights = weights.view(1, 1, -1, 1) # [1, 1, 3, 1]
        
        # 3. 가중치 곱하기
        weighted_genres = genre_vectors * weights 
        
        # 4. 합치기 (Sum Pooling) -> [Batch, Seq, Hidden]
        genre_combined = weighted_genres.sum(dim=2)
        
        # 5. 최종 결합: Item + Genre + Position
        seqs += genre_combined
        
        positions = np.tile(np.array(range(log_seqs.shape[1])), [log_seqs.shape[0], 1])
        seqs += self.pos_emb(torch.LongTensor(positions).to(self.dev))
        
        seqs = self.emb_dropout(seqs)

        timeline_mask = (log_seqs == 0).bool()
        seqs *= ~timeline_mask.unsqueeze(-1) # broadcast in last dim

        tl = seqs.shape[1]
        attention_mask = ~torch.tril(torch.ones((tl, tl), dtype=torch.bool, device=self.dev))

        for i in range(len(self.attention_layers)):
            seqs = torch.transpose(seqs, 0, 1)
            Q = self.attention_layernorms[i](seqs)
            mha_outputs, _ = self.attention_layers[i](Q, seqs, seqs, 
                                            attn_mask=attention_mask)
            seqs = Q + mha_outputs
            seqs = torch.transpose(seqs, 0, 1)

            seqs = self.forward_layernorms[i](seqs)
            seqs = self.forward_layers[i](seqs)
            seqs *=  ~timeline_mask.unsqueeze(-1)

        log_feats = self.last_layernorm(seqs) # (U, T, C) -> (U, -1, C)

        return log_feats

    def forward(self, user_ids, log_seqs, genre_seqs, pos_seqs, neg_seqs):
        # Training logic
        log_feats = self.log2feats(log_seqs, genre_seqs) # (Batch, Seq, Hidden)

        pos_embs = self.item_emb(torch.as_tensor(pos_seqs, device=self.dev, dtype=torch.long))
        neg_embs = self.item_emb(torch.as_tensor(neg_seqs, device=self.dev, dtype=torch.long))

        # (Batch, Seq, Hidden) * (Batch, Seq, Hidden) -> (Batch, Seq)
        pos_logits = (log_feats * pos_embs).sum(dim=-1)
        neg_logits = (log_feats * neg_embs).sum(dim=-1)

        return pos_logits, neg_logits
