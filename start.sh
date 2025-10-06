#!/bin/bash

# CC Reel Aggregator Startup Script

echo "Starting CC Reel Aggregator..."

# Check if .env file exists
if [ ! -f .env ]; then
    echo "Creating .env file from template..."
    cp env.example .env
    echo "Please edit .env file with your configuration before running again."
    exit 1
fi

# Start Redis (if not running)
if ! pgrep -x "redis-server" > /dev/null; then
    echo "Starting Redis..."
    redis-server --daemonize yes
fi

# Start PostgreSQL (if not running)
if ! pgrep -x "postgres" > /dev/null; then
    echo "Please start PostgreSQL before running the application."
    echo "On macOS: brew services start postgresql"
    echo "On Ubuntu: sudo systemctl start postgresql"
    exit 1
fi

# Install dependencies
echo "Installing dependencies..."
poetry install

# Start the application
echo "Starting FastAPI server..."
poetry run python run.py
