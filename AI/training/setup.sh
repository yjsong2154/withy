#!/bin/bash

# 0. Create requirements.txt if it doesn't exist
# This ensures the script works standalone on the server
cat <<EOF > requirements.txt
torch>=2.0.0
numpy
pandas
tqdm
EOF

# 1. Create virtual environment
python3 -m venv venv

# 2. Activate virtual environment
source venv/bin/activate

# 3. Upgrade pip
pip install --upgrade pip

# 4. Install dependencies
# Note: For specific CUDA versions, you might need to adjust the torch install command
# e.g., pip install torch --index-url https://download.pytorch.org/whl/cu118
pip install -r requirements.txt

echo "Virtual environment setup complete. Activate with: source venv/bin/activate"
