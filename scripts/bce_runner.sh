#!/bin/bash

INPUT_DIR=$1
# Optional debug output
DEBUG_LOG="/dev/null"

# Resolve absolute paths
PROJECT_ROOT=$(cd "$(dirname "$0")/.." && pwd)
INPUT_DIR_ABS=$(realpath "$INPUT_DIR")

# Temp dir for this run
RUN_ID=$(date +%s%N)
TEMP_DIR="/tmp/bce_run_$RUN_ID"
mkdir -p "$TEMP_DIR"

# Config file
CONFIG_FILE="$TEMP_DIR/config.yaml"

# Create a temporary config file override
cat <<EOF > "$CONFIG_FILE"
paths:
  data:
    raw: "$INPUT_DIR_ABS"
    processed: "$TEMP_DIR/processed"
    ground_truth: "data/ground_truth"
  index: "$TEMP_DIR/index"
  output: "$TEMP_DIR/output"

preprocessing:
  language: "java"
  min_tokens: 10
  remove_comments: true
  remove_whitespace: true

detection:
  similarity_threshold: 0.7
  index_prefix_length_adaptive: true

evaluation:
  benchmark_path: "data/ground_truth/BigCloneBench"
EOF

# Run detection
cd "$PROJECT_ROOT"
export PYTHONPATH="$PROJECT_ROOT"

# Run the full pipeline
# Suppress stdout/stderr to avoid polluting BCE output
python3 cli.py all --config "$CONFIG_FILE" > "$DEBUG_LOG" 2>&1

EXIT_CODE=$?

if [ $EXIT_CODE -eq 0 ]; then
    # Convert output and print to stdout
    python3 scripts/convert_results.py "$TEMP_DIR/output/clones.json" "$INPUT_DIR_ABS"
fi

# Cleanup
rm -rf "$TEMP_DIR"

exit $EXIT_CODE
