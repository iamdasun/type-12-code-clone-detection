import sys
from tokenizer.java_tokenizer import JavaTokenizer
from normalizer.normalizer import Normalizer
from collections import Counter

def compute_jaccard(tokens1, tokens2):
    c1 = Counter(tokens1)
    c2 = Counter(tokens2)
    intersection = sum((c1 & c2).values())
    union = sum((c1 | c2).values())
    return intersection / union if union > 0 else 0.0

def compare_files(file1, file2):
    tokenizer = JavaTokenizer()
    normalizer = Normalizer()

    # Extract methods from both files
    methods1 = tokenizer.tokenize_file(file1)
    methods2 = tokenizer.tokenize_file(file2)

    print(f"--- Comparison: {file1} vs {file2} ---\n")

    for m1 in methods1:
        norm1 = normalizer.normalize_block(m1)
        dataset1 = norm1['normalized_tokens']
        
        for m2 in methods2:
            norm2 = normalizer.normalize_block(m2)
            dataset2 = norm2['normalized_tokens']
            
            sim = compute_jaccard(dataset1, dataset2)
            
            print(f"Method '{m1['method_name']}' vs '{m2['method_name']}':")
            print(f"  Similarity: {sim:.4f}")
            
            # Simple Type classification
            if m1['tokens'] == m2['tokens']:
                print("  Type: Type-1 (Exact Match)")
            elif sim >= 0.8: # Default threshold
                print("  Type: Type-2 (Renamed / High Similarity)")
            else:
                print("  Type: No Clone")
            print("-" * 30)

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python3 compare_files.py <file1> <file2>")
    else:
        compare_files(sys.argv[1], sys.argv[2])
