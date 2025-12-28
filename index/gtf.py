from collections import Counter
import json
import os

class GlobalTokenFrequency:
    def __init__(self):
        self.token_counts = Counter()
        self.total_tokens_seen = 0
        self.sorted_tokens = [] # List of tokens sorted by frequency (asc) then token string
        self.rank_map = {} # token -> rank (0 is rarest)

    def fit(self, blocks):
        """
        scans all blocks to build frequency map.
        blocks: list of dicts with 'normalized_tokens'
        """
        self.token_counts = Counter()
        self.total_tokens_seen = 0
        
        for block in blocks:
            tokens = block.get('normalized_tokens', [])
            self.token_counts.update(tokens)
            self.total_tokens_seen += len(tokens)
        
        self._build_rank_map()

    def _build_rank_map(self):
        # Sort by count (asc), then by token string (asc) for stability
        # We want rarest tokens first for prefix filtering
        sorted_items = sorted(self.token_counts.items(), key=lambda x: (x[1], x[0]))
        self.sorted_tokens = [item[0] for item in sorted_items]
        self.rank_map = {token: rank for rank, token in enumerate(self.sorted_tokens)}

    def get_rank(self, token):
        # If unknown token, treat as unique/rare (rank -1 or 0? 0 is rarest)
        # However, for consistent sorting, if it wasn't seen in GTF, we might put it at the very beginning or end.
        # Let's put it at the generic beginning (rarest).
        return self.rank_map.get(token, -1)

    def sort_tokens_by_rarity(self, tokens):
        # Sort tokens based on their global rank.
        return sorted(tokens, key=lambda t: self.get_rank(t))

    def save(self, output_path):
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        data = {
            "token_counts": dict(self.token_counts),
            "sorted_tokens": self.sorted_tokens
        }
        with open(output_path, 'w') as f:
            json.dump(data, f)

    def load(self, input_path):
        with open(input_path, 'r') as f:
            data = json.load(f)
        self.token_counts = Counter(data['token_counts'])
        self.sorted_tokens = data['sorted_tokens']
        self.rank_map = {token: rank for rank, token in enumerate(self.sorted_tokens)}
