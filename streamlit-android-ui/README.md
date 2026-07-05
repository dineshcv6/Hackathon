# Streamlit UI for Android AI Automation

## Setup
1. Ensure API is running on http://localhost:8000
2. cp .env.example .env (only if API elsewhere)
3. chmod +x run.sh
4. ./run.sh

Browser opens at http://localhost:8501

## Manual install
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
