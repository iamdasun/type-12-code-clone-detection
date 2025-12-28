import argparse
import sys
import os

from scripts.run_pipeline import PipelineRunner

def main():
    parser = argparse.ArgumentParser(description="Code Clone Detector CLI")
    subparsers = parser.add_subparsers(dest="command", help="Command to run")

    # Command: preprocess
    parser_preprocess = subparsers.add_parser("preprocess", help="Preprocess source code")
    parser_preprocess.add_argument("--config", default="config/config.yaml", help="Path to config file")

    # Command: index
    parser_index = subparsers.add_parser("index", help="Build inverted index")
    parser_index.add_argument("--config", default="config/config.yaml", help="Path to config file")

    # Command: detect
    parser_detect = subparsers.add_parser("detect", help="Run clone detection")
    parser_detect.add_argument("--config", default="config/config.yaml", help="Path to config file")

    # Command: all
    parser_all = subparsers.add_parser("all", help="Run full pipeline")
    parser_all.add_argument("--config", default="config/config.yaml", help="Path to config file")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
        
    config_path = args.config
    if not os.path.exists(config_path):
        print(f"Error: Config file not found at {config_path}")
        sys.exit(1)

    runner = PipelineRunner(config_path)

    if args.command == "preprocess":
        runner.run_preprocessing()
    elif args.command == "index":
        runner.run_indexing()
    elif args.command == "detect":
        runner.run_detection()
    elif args.command == "all":
        runner.run_all()

if __name__ == "__main__":
    main()
