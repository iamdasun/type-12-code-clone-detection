import os
import json
import glob
import yaml
from tqdm import tqdm

from tokenizer.java_tokenizer import JavaTokenizer
from normalizer.normalizer import Normalizer
from index.gtf import GlobalTokenFrequency
from index.inverted_index import InvertedIndex
from detector.clone_detector import CloneDetector

class PipelineRunner:
    def __init__(self, config_path):
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        self.data_dir = self.config['paths']['data']['raw']
        self.processed_dir = self.config['paths']['data']['processed']
        self.index_dir = self.config['paths']['index']
        self.output_dir = self.config['paths']['output']
        
        self.min_tokens = self.config['preprocessing'].get('min_tokens', 50)
        self.similarity_threshold = self.config['detection'].get('similarity_threshold', 0.8)

    def run_preprocessing(self):
        print("Starting Preprocessing...")
        tokenizer = JavaTokenizer()
        normalizer = Normalizer()
        
        # Find all java files
        java_files = glob.glob(os.path.join(self.data_dir, "**/*.java"), recursive=True)
        print(f"Found {len(java_files)} Java files.")
        
        all_blocks = []
        block_id_counter = 0
        
        for file_path in tqdm(java_files, desc="Tokenizing"):
            methods = tokenizer.tokenize_file(file_path)
            for method in methods:
                # Basic filtering
                if len(method['tokens']) < self.min_tokens:
                    continue
                
                # Normalize
                normalized_block = normalizer.normalize_block(method)
                normalized_block['block_id'] = block_id_counter
                block_id_counter += 1
                all_blocks.append(normalized_block)
        
        # Save processed blocks
        os.makedirs(self.processed_dir, exist_ok=True)
        output_path = os.path.join(self.processed_dir, "blocks.json")
        with open(output_path, 'w') as f:
            json.dump(all_blocks, f)
        
        print(f"Preprocessing complete. {len(all_blocks)} blocks saved to {output_path}")
        return all_blocks

    def run_indexing(self):
        print("Starting Indexing...")
        # Load blocks
        blocks_path = os.path.join(self.processed_dir, "blocks.json")
        if not os.path.exists(blocks_path):
            print("Blocks file not found. Run preprocessing first.")
            return

        with open(blocks_path, 'r') as f:
            blocks = json.load(f)
            
        # Global Token Frequency
        gtf = GlobalTokenFrequency()
        gtf.fit(blocks)
        gtf.save(os.path.join(self.index_dir, "gtf.json"))
        
        # Inverted Index
        index = InvertedIndex(gtf, similarity_threshold=self.similarity_threshold)
        index.add_blocks(blocks)
        index.save(self.index_dir)
        
        print("Indexing complete.")

    def run_detection(self):
        print("Starting Detection...")
        # Load blocks & Index
        blocks_path = os.path.join(self.processed_dir, "blocks.json")
        with open(blocks_path, 'r') as f:
            blocks = json.load(f)
            
        gtf = GlobalTokenFrequency()
        gtf.load(os.path.join(self.index_dir, "gtf.json"))
        
        index = InvertedIndex(gtf, similarity_threshold=self.similarity_threshold)
        # We need to reload the actual index structure (the dict)
        index.load(self.index_dir)
        # And we set the blocks map
        for b in blocks:
            index.blocks[b['block_id']] = b
            
        detector = CloneDetector(index, similarity_threshold=self.similarity_threshold)
        os.makedirs(self.output_dir, exist_ok=True)
        # Use JSONL for streaming output
        output_path = os.path.join(self.output_dir, "clones.jsonl")
        
        clone_count = 0
        with open(output_path, 'w') as f:
            for clone in detector.detect_clones(blocks):
                f.write(json.dumps(clone) + "\n")
                clone_count += 1
                if clone_count % 1000 == 0:
                     f.flush()
            
        print(f"Detection complete. Found {clone_count} clone pairs. Saved to {output_path}")

    def run_all(self):
        self.run_preprocessing()
        self.run_indexing()
        self.run_detection()
