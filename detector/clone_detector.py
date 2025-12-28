from collections import Counter

class CloneDetector:
    def __init__(self, index, similarity_threshold=0.8):
        self.index = index
        self.similarity_threshold = similarity_threshold

    def detect_clones(self, blocks):
        """
        Detects clones within the provided blocks.
        Returns a list of clone pairs.
        """
        processed_pairs = set()

        for i, query_block in enumerate(blocks):
            candidates = self.index.retrieve_candidates(query_block)
            
            for candidate_id in candidates:
                # Avoid self-comparison and duplicates
                query_id = query_block['block_id']
                if query_id >= candidate_id:
                    continue
                
                pair_key = (query_id, candidate_id)
                if pair_key in processed_pairs:
                    continue
                processed_pairs.add(pair_key)

                candidate_block = self.index.blocks.get(candidate_id)
                if not candidate_block:
                    continue

                # Compute Similarity
                sim, intersection = self._compute_jaccard(query_block, candidate_block)
                
                if sim >= self.similarity_threshold:
                    # Classify
                    clone_type = self._classify_clone(query_block, candidate_block)
                    
                    yield {
                        "file1": query_block['file_path'],
                        "method1": query_block['method_name'],
                        "start1": query_block['start_line'],
                        "end1": query_block['end_line'],
                        "file2": candidate_block['file_path'],
                        "method2": candidate_block['method_name'],
                        "start2": candidate_block['start_line'],
                        "end2": candidate_block['end_line'],
                        "similarity": round(sim, 4),
                        "type": clone_type
                    }

    def _compute_jaccard(self, block1, block2):
        tokens1 = block1['normalized_tokens']
        tokens2 = block2['normalized_tokens']
        
        # Using Counter for multiset Jaccard
        c1 = Counter(tokens1)
        c2 = Counter(tokens2)
        
        all_tokens = set(c1.keys()) | set(c2.keys())
        intersection = sum((c1 & c2).values())
        union = sum(max(c1[t], c2[t]) for t in all_tokens)
        
        if union == 0:
            return 0.0, 0
            
        jaccard = intersection / union
        return jaccard, intersection

    def _classify_clone(self, block1, block2):
        # Type-1: Identical token sequences (ignoring whitespace/comments which are already gone)
        # Type-2: Syntactically identical after normalization (which is what we have)
        # So if normalized tokens are identical, it is at least Type-2. 
        # But stricly Type-1 means identifiers were SAME before normalization.
        
        # Check normalized equality first
        # Actually our "normalized_tokens" are Type-2 normalized.
        
        # To check Type-1, we need to compare RAW tokens (minus comments/whitespace).
        # We stored 'raw_tokens' in block data.
        
        if block1['raw_tokens'] == block2['raw_tokens']:
            return "Type-1"
        
        # If normalized tokens are identical (or very high sim), it's Type-2
        # Usually Type-2 includes Type-1, but we return the most specific type.
        
        return "Type-2"
