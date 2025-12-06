#!/bin/bash

set -e

echo "Universal Web Scraper - Setup and Run"
echo "======================================"

if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

echo "Activating virtual environment..."
source venv/bin/activate

echo "Installing Python dependencies..."
pip install -q --upgrade pip
pip install -q -r requirements.txt

echo "Installing Playwright browsers..."
playwright install chromium

echo "Building frontend..."
npm install
npm run build

echo "Starting server on http://localhost:8000..."
echo "Press Ctrl+C to stop"
echo ""

cd backend && python main.py
