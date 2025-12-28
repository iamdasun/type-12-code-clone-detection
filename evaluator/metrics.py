def calculate_metrics(detected_pairs, ground_truth_pairs):
    """
    Calculates Precision, Recall, and F1.
    
    detected_pairs: set of tuples (id1, id2) or other unique identifiers
    ground_truth_pairs: set of tuples (id1, id2)
    """
    # Ensure pairs are sorted/normalized
    detected_normalized = {tuple(sorted(p)) for p in detected_pairs}
    ground_truth_normalized = {tuple(sorted(p)) for p in ground_truth_pairs}
    
    true_positives = len(detected_normalized.intersection(ground_truth_normalized))
    false_positives = len(detected_normalized - ground_truth_normalized)
    false_negatives = len(ground_truth_normalized - detected_normalized)
    
    precision = true_positives / (true_positives + false_positives) if (true_positives + false_positives) > 0 else 0
    recall = true_positives / (true_positives + false_negatives) if (true_positives + false_negatives) > 0 else 0
    f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
    
    return {
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "tp": true_positives,
        "fp": false_positives,
        "fn": false_negatives
    }
