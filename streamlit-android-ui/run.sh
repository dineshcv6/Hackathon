#!/usr/bin/env bash
set -e

if [ ! -d "venv" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv venv
fi

source venv/bin/activate
pip install -q --upgrade pip
pip install -q -r requirements.txt

echo ""
echo "======================================================================"
echo "Starting Streamlit UI on http://localhost:8501"
echo "======================================================================"
echo ""

exec streamlit run app.py --server.address 0.0.0.0 --server.port 8501
