import sys
import json
import os
import csv

def main():
    if len(sys.argv) < 3:
        # It's possible to have no output if script failed, but we want to be silent usually or log to stderr
        sys.exit(0)

    clones_json_path = sys.argv[1]
    input_root = sys.argv[2]

    if not os.path.exists(clones_json_path):
        return

    with open(clones_json_path, 'r') as f:
        try:
            clones = json.load(f)
        except json.JSONDecodeError:
            return

    writer = csv.writer(sys.stdout)
    
    for clone in clones:
        f1 = clone['file1']
        f2 = clone['file2']
        
        def extract_fields(abspath):
            try:
                rel = os.path.relpath(abspath, input_root)
                parts = rel.split(os.sep)
                # Ensure we handle cases where file is directly in input_root (unlikely for BCE)
                if len(parts) >= 2:
                    # BCE structure: type/file.java
                    # we want 'type' as subdirectory
                    return parts[0], parts[-1] 
                return "unknown", os.path.basename(abspath)
            except ValueError:
                 return "unknown", os.path.basename(abspath)

        sub1, name1 = extract_fields(f1)
        sub2, name2 = extract_fields(f2)
        
        writer.writerow([
            sub1, name1, clone['start1'], clone['end1'],
            sub2, name2, clone['start2'], clone['end2']
        ])

if __name__ == "__main__":
    main()
