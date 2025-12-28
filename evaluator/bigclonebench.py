import os
import sys
import yaml
import json
import csv
import subprocess
import shutil
from pathlib import Path

# Add project root to sys.path to allow imports
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(current_dir)
if project_root not in sys.path:
    sys.path.append(project_root)

# Import the pipeline runner
# Since scripts/run_pipeline.py is not a module, we might need to import the class by loading source or moving the file.
# However, run_pipeline.py imports from tokenizer, etc. 
# We will try to import PipelineRunner if it's available in scripts (as a package) or by dynamic import.
# Actually, the file is `scripts/run_pipeline.py`. `scripts` is a dir. check if `__init__.py` exists? 
# Probably not. I will use SourceFileLoader or just copy the class.
# But it's better to just invoke the script via subprocess or import it properly.
# Let's try dynamic import.

import importlib.util
pipeline_spec = importlib.util.spec_from_file_location("PipelineRunner", os.path.join(project_root, "scripts", "run_pipeline.py"))
pipeline_module = importlib.util.module_from_spec(pipeline_spec)
sys.modules["PipelineRunner"] = pipeline_module
pipeline_spec.loader.exec_module(pipeline_module)
PipelineRunner = pipeline_module.PipelineRunner

class BigCloneEvaluator:
    def __init__(self, bcb_path, tool_path, output_dir):
        self.bcb_path = os.path.abspath(bcb_path)
        self.tool_path = os.path.abspath(tool_path)
        self.output_dir = os.path.abspath(output_dir)
        self.ijadataset_path = os.path.join(self.bcb_path, "ijadataset")
        self.commands_path = os.path.join(self.bcb_path, "commands")
        
    def setup_config(self):
        """Creates a temporary config file for the pipeline runner."""
        config = {
            'paths': {
                'data': {
                    # Use 'bcb_reduced' for full evaluation (may take time). Use 'bcb_reduced/2' for a subset.
                    'raw': os.path.join(self.ijadataset_path, "bcb_reduced/2/default"), 
                    'processed': os.path.join(self.output_dir, "processed")
                },
                'index': os.path.join(self.output_dir, "index"),
                'output': self.output_dir
            },
            'preprocessing': {
                'min_tokens': 50
            },
            'detection': {
                'similarity_threshold': 0.7 # Using 0.7 to capture Type-3 as well, consistent with BCB defaults
            }
        }
        
        os.makedirs(self.output_dir, exist_ok=True)
        config_path = os.path.join(self.output_dir, "bcb_eval_config.yaml")
        with open(config_path, 'w') as f:
            yaml.dump(config, f)
            
        return config_path

    def run_pipeline(self):
        """Runs the clone detection pipeline."""
        config_path = self.setup_config()
        print(f"Running pipeline with config: {config_path}")
        
        runner = PipelineRunner(config_path)
        runner.run_all()
        
        return os.path.join(self.output_dir, "clones.jsonl")

    def convert_to_bcb_csv(self, clones_json_path):
        """Converts clones.jsonl to BCB import format CSV."""
        print("Converting clones to BCB CSV format...")
        
        csv_path = os.path.join(self.output_dir, "clones.csv")
        
        # Determine the base path for relative path calculation
        # If 'bcb_reduced' is in the path, we might need to be relative to it
        # or relative to ijadataset depending on how it's mounted.
        # But based on the issue, BCB expects paths starting with the ID (e.g. 2/default/...)
        # and our paths are ijadataset/bcb_reduced/2/default/...
        
        # We will try to anchor to 'bcb_reduced' if it exists
        bcb_reduced_path = os.path.join(self.ijadataset_path, "bcb_reduced")
        base_path = self.ijadataset_path
        if os.path.exists(bcb_reduced_path):
            base_path = bcb_reduced_path
            print(f"Using {base_path} as base for relative paths.")

        with open(csv_path, 'w', newline='') as csv_f:
            writer = csv.writer(csv_f)
            
            with open(clones_json_path, 'r') as f:
                for line in f:
                    clone = json.loads(line)
                    
                    # File paths are absolute
                    f1 = clone['file1']
                    f2 = clone['file2']
                    
                    try:
                        rel1 = os.path.relpath(f1, base_path)
                        rel2 = os.path.relpath(f2, base_path)
                    except ValueError:
                         # Fallback or skip if path is not relative
                         print(f"Warning: Could not make path relative: {f1}")
                         continue
                    
                    dir1, name1 = os.path.split(rel1)
                    dir2, name2 = os.path.split(rel2)
                    
                    row = [
                        dir1, name1, clone['start1'], clone['end1'],
                        dir2, name2, clone['start2'], clone['end2']
                    ]
                    writer.writerow(row)
                
        print(f"Saved BCB CSV to {csv_path}")
        return csv_path

    def run_bcb_commands(self, csv_path):
        """Executes BCB commands to evaluate."""
        print("Executing BCB commands...")
        
        # 0. Init (Optional, maybe specific flag to force?)
        # We assume BCB is set up. Only init if needed?
        # subprocess.run(["./bcb", "init"], cwd=self.commands_path)
        
        # 1. Register Tool
        print("Registering tool...")
        cmd_register = ["./bcb", "registerTool", "-n", "MyCodeCloneDetector", "-d", "Automated Evaluation"]
        result = subprocess.run(cmd_register, cwd=self.commands_path, capture_output=True, text=True)
        print(result.stdout)
        
        # Extract Tool ID. It is usually the last line or just the number on a line.
        # Example output: "2"
        tool_id = result.stdout.strip().split('\n')[-1].strip()
        if not tool_id.isdigit():
             # fallback, try to parse
             for line in reversed(result.stdout.split('\n')):
                 if line.strip().isdigit():
                     tool_id = line.strip()
                     break
        
        print(f"Tool Registered with ID: {tool_id}")
        if not tool_id.isdigit():
            print("Failed to get Tool ID")
            return

        try:
            # 2. Import Clones
            print("Importing clones...")
            cmd_import = ["./bcb", "importClones", "-t", tool_id, "-c", csv_path]
            subprocess.run(cmd_import, cwd=self.commands_path, check=True)
            
            # 3. Evaluate
            print("Evaluating...")
            report_path = os.path.join(self.output_dir, "evaluation_report.txt")
            # Using recommended settings
            cmd_eval = [
                "./bcb", "evaluateTool", 
                "-t", tool_id, 
                "-o", report_path,
                "--st", "BOTH",
                "-m", "CoverageMatcher 0.7",
                "-s", "50",
                "--mil", "6",
                "--mip", "6",
                "--mit", "50"
            ]
            subprocess.run(cmd_eval, cwd=self.commands_path, check=True)
            
            print(f"Evaluation complete. Report saved to {report_path}")
            
            with open(report_path, 'r') as f:
                print(f.read())
                
        finally:
            # Cleanup tool?
            # subprocess.run(["./bcb", "deleteTool", "-t", tool_id], cwd=self.commands_path)
            pass

    def run(self):
        clones_json = self.run_pipeline()
        csv_path = self.convert_to_bcb_csv(clones_json)
        self.run_bcb_commands(csv_path)

if __name__ == "__main__":
    bcb_path = "/home/iamdasun/SLIIT/Research/Datasets/BigCloneEval"
    tool_path = "/home/iamdasun/SLIIT/Research/Code Clone Detection/type-12-code-clone-detection/code-clone-detector"
    output_dir = os.path.join(tool_path, "evaluation_results")
    
    evaluator = BigCloneEvaluator(bcb_path, tool_path, output_dir)
    evaluator.run()
