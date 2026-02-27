#!/usr/bin/env bash
set -e

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

echo ""
echo "Setup complete. To start the app:"
echo "  source .venv/bin/activate"
echo "  cp .env.example .env   # then add your OPENAI_API_KEY"
echo "  python app.py"
