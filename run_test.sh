#!/bin/bash

# Run zendriver visa test
echo "🚀 Starting zendriver visa test..."
cd "$(dirname "$0")"
source venv/bin/activate
python zendriver_single_test.py
