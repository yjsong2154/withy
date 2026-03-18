import torch
import numpy as np
import json
import logging
import sys
from pathlib import Path
from typing import List, Dict, Tuple

# Add current dir to sys.path for model.py import
current_dir = Path(__file__).parent
sys.path.append(str(current_dir))

from model import SASRec

logger = logging.getLogger("SASRecService")

class SASRecService:
    def __init__(self):
        self.model = None
        self.item2genre = {} 
        self.movie_metadata = {} 
        self.ITEM_NUM = 0
        self.GENRE_NUM = 12000
        self.ARGS = None
        self.device = 'cpu' # 추론용

        self.MODEL_PATH = current_dir / "sasrec_best.pth"
        self.MOVIES_PATH = current_dir / ".." / "data" / "movies.json"

    def load_resources(self):
        """
        Load metadata and model weights.
        """
        logger.info("🚀 Loading SASRec Resources...")
        
        # 1. Load Metadata
        if not self.MOVIES_PATH.exists():
            logger.error(f"❌ Movies data not found at {self.MOVIES_PATH}")
            return

        with open(self.MOVIES_PATH, 'r', encoding='utf-8') as f:
            movies = json.load(f)
            
        max_mid = 0
        for mid, info in movies.items():
            mid = int(mid)
            max_mid = max(max_mid, mid)
            self.movie_metadata[mid] = info
            
            # Map genres to IDs (max 3, padding with 0)
            g_ids = info.get('genre_ids', [])[:3]
            while len(g_ids) < 3: g_ids.append(0)
            self.item2genre[mid] = g_ids
            
        self.ITEM_NUM = max_mid + 1
        logger.info(f"✅ Metadata Loaded (Items: {len(movies)}, MaxID: {max_mid})")
        
        # 2. Initialize Model
        # Using a simple class to mimic argparse args
        class Args:
            hidden_units = 64
            num_blocks = 2
            num_heads = 2
            dropout_rate = 0.2
            maxlen = 50
            device = 'cpu' 
            
        self.ARGS = Args()
        self.model = SASRec(user_num=None, item_num=self.ITEM_NUM, genre_num=self.GENRE_NUM, args=self.ARGS)
        
        # 3. Load Weights
        if self.MODEL_PATH.exists():
            state_dict = torch.load(self.MODEL_PATH, map_location=self.ARGS.device)
            self.model.load_state_dict(state_dict)
            self.model.eval()
            logger.info(f"✅ SASRec Weights Loaded: {self.MODEL_PATH}")
        else:
            logger.warning(f"⚠️ SASRec Weights NOT FOUND ({self.MODEL_PATH}). Using random weights.")

    def _calculate_hybrid_score(self, sasrec_logits, candidate_ids, onboarding_genres, active_party_movies, history_len):
        """
        Calculate final score combining SASRec, Onboarding, and Party activity.
        """
        # A. Dynamic Weighting
        if history_len < 5:
            W_SEQ, W_OB, W_PARTY = 0.15, 0.35, 0.5
        else:
            W_SEQ, W_OB, W_PARTY = 0.4, 0.1, 0.5
            
        # B. SASRec Score (Sigmoid)
        p_sasrec = torch.sigmoid(sasrec_logits).detach().numpy()
        
        # C. Onboarding Score
        s_onboarding = []
        user_genre_set = set(g.lower() for g in onboarding_genres)
        
        for mid in candidate_ids:
            info = self.movie_metadata.get(mid, {})
            movie_genre_names = set(g.lower() for g in info.get('genres', []))
            score = 1.0 if user_genre_set & movie_genre_names else 0.0
            s_onboarding.append(score)
            
        s_onboarding = np.array(s_onboarding)
        
        # D. Active Party Score
        active_set = set(active_party_movies)
        i_active = np.array([1.0 if mid in active_set else 0.0 for mid in candidate_ids])
        
        # E. Final Weighted Sum
        final_scores = (W_SEQ * p_sasrec) + (W_OB * s_onboarding) + (W_PARTY * i_active)
        
        return final_scores, (p_sasrec, s_onboarding, i_active)

    def recommend(self, user_history: List[int], onboarding_genres: List[str], active_party_movies: List[int], top_k: int = 10) -> List[Dict]:
        """
        Perform recommendation inference.
        """
        if self.model is None:
            raise RuntimeError("Model outdated or not loaded")
            
        # 1. Input Processing
        # Filter unknown items to prevent "index out of range"
        valid_history = [mid for mid in user_history if mid < self.ITEM_NUM]
        if len(user_history) != len(valid_history):
            logger.warning(f"Filtered out {len(user_history) - len(valid_history)} items from history that exceed item_num {self.ITEM_NUM}")

        seq = valid_history[-self.ARGS.maxlen:]
        pad_len = self.ARGS.maxlen - len(seq)
        log_seq = [0] * pad_len + seq
        
        log_seq_tensor = torch.tensor([log_seq], dtype=torch.long, device=self.ARGS.device)
        
        genre_seq = []
        for mid in log_seq:
            # Use get() with default [0,0,0] for unknown items
            genre_seq.append(self.item2genre.get(mid, [0, 0, 0]))
        genre_seq_tensor = torch.tensor([genre_seq], dtype=torch.long, device=self.ARGS.device)
        
        # 2. Model Inference
        with torch.no_grad():
            log_feats = self.model.log2feats(log_seq_tensor, genre_seq_tensor)
            final_feat = log_feats[:, -1, :]
            item_embs = self.model.item_emb.weight 
            logits = final_feat.matmul(item_embs.t()).squeeze(0)
            
        # 3. Filtering
        watched_set = set(user_history)
        if active_party_movies:
            # [Modified] Only recommend movies that have active parties
            # Use set to remove duplicates and check existence in metadata
            candidate_ids = [mid for mid in set(active_party_movies) if mid in self.movie_metadata]
        else:
            candidate_ids = [] # No active parties -> No recommendations
        candidate_indices = []
        
        # Ensure we don't access out of bounds if model size mismatch happens (safety check)
        max_model_idx = logits.shape[0]
        
        for mid in candidate_ids:
            if mid not in watched_set and mid < max_model_idx:
                candidate_indices.append(mid)
                
        candidate_indices_tensor = torch.tensor(candidate_indices, dtype=torch.long)
        candidate_logits = logits[candidate_indices_tensor]
        
        # 4. Hybrid Scoring
        final_scores, details = self._calculate_hybrid_score(
            candidate_logits, 
            candidate_indices, 
            onboarding_genres, 
            active_party_movies, 
            len(user_history)
        )
        
        # 5. Sorting & Formatting
        top_indices = np.argsort(final_scores)[::-1][:top_k]
        
        recommendations = []
        for idx in top_indices:
            mid = candidate_indices[idx]
            score = float(final_scores[idx])
            
            p_score = float(details[0][idx])
            o_score = float(details[1][idx])
            a_score = float(details[2][idx])
            
            recommendations.append({
                "movie_id": mid,
                "title": self.movie_metadata[mid]['title'],
                "genres": self.movie_metadata[mid]['genres'],
                "total_score": round(score, 4),
                "breakdown": {
                    "ai_score": round(p_score, 4),
                    "onboarding_score": round(o_score, 4),
                    "party_score": round(a_score, 4)
                }
            })
            
        return recommendations

    def is_loaded(self):
        return self.model is not None
