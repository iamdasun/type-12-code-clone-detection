from collections import defaultdict
import math
import pickle
import os

class InvertedIndex:
    def __init__(self, gtf, similarity_threshold=0.8):
        self.gtf = gtf
        self.similarity_threshold = similarity_threshold
        self.index = defaultdict(list) # token -> list of (block_id, token_count_in_block) or just block_id?
                                       # Storing just block_id is simpler for now, or storing block metadata if needed.
                                       # For Jaccard, we need intersection size. 
                                       # Standard approach: Map token -> list of (block_id)
        self.blocks = {} # block_id -> block_data (for Verification/Jaccard)
    
    def add_blocks(self, blocks):
        """
        Indexes a list of blocks.
        """
        for block in blocks:
            self.add_block(block)

    def add_block(self, block):
        """
        Indexes a single block using prefix filtering.
        """
        block_id = block['block_id']
        self.blocks[block_id] = block
        
        tokens = block['normalized_tokens']
        if not tokens:
            return

        # Sort tokens by global rarity
        sorted_tokens = self.gtf.sort_tokens_by_rarity(tokens)
        
        # Calculate prefix length
        # Lp = |B| - ceil(theta * |B|) + 1
        b_len = len(tokens)
        calc_len = math.ceil(self.similarity_threshold * b_len)
        prefix_len = b_len - calc_len + 1
        
        # Clamp prefix len
        if prefix_len < 1: prefix_len = 1
        if prefix_len > b_len: prefix_len = b_len
        
        # Index the prefix tokens
        # We only need to see the block once per unique token in the prefix to find it as a candidate.
        # But for overlap counting, we might want to know distinct tokens.
        # Prefix filtering guarantees that if J(A, B) >= theta, they share at least one token in their prefixes.
        
        prefix_tokens = set(sorted_tokens[:prefix_len])
        
        for token in prefix_tokens:
            self.index[token].append(block_id)

    def retrieve_candidates(self, query_block):
        """
        Retrieves candidate block IDs for a query block.
        """
        tokens = query_block['normalized_tokens']
        if not tokens:
            return set()
            
        sorted_tokens = self.gtf.sort_tokens_by_rarity(tokens)
        b_len = len(tokens)
        
        # For query Q, we also need to generate a prefix.
        # The prefix filtering principle says we must index the prefix of B,
        # AND check the prefix of Q against the index.
        # Actually, for standard Jaccard, we check the prefix of Q against the index entries.
        
        calc_len = math.ceil(self.similarity_threshold * b_len)
        prefix_len = b_len - calc_len + 1
        
        if prefix_len < 1: prefix_len = 1
        if prefix_len > b_len: prefix_len = b_len
        
        prefix_tokens = set(sorted_tokens[:prefix_len])
        
        candidates = set()
        for token in prefix_tokens:
            if token in self.index:
                candidates.update(self.index[token])
                
        # Filter out self-match if needed (handled by caller typically)
        curr_id = query_block.get('block_id')
        if curr_id in candidates:
            candidates.remove(curr_id)
            
        return candidates

    def save(self, output_dir):
        os.makedirs(output_dir, exist_ok=True)
        # Pickle is easiest for list/dict structures but not language agnostic.
        # For POC it is fine.
        with open(os.path.join(output_dir, 'index.pkl'), 'wb') as f:
            pickle.dump(self.index, f)
        # We don't save self.blocks here to avoid duplication if blocks are stored elsewhere,
        # but for simplicity let's assume we might need them or the caller loads them.

    def load(self, input_dir):
        with open(os.path.join(input_dir, 'index.pkl'), 'rb') as f:
            self.index = pickle.load(f)
