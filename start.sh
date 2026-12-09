#!/bin/bash
# Production startup script for SignalStreet
# This ensures NLTK data is downloaded before starting the server

echo "Starting SignalStreet..."

# Run setup to ensure NLTK data and model are ready
python setup.py

# Start the server with gunicorn
if [ "$1" = "production" ]; then
    echo "Starting in production mode with gunicorn..."
    gunicorn -c gunicorn_config.py app:app
else
    echo "Starting in development mode..."
    python app.py
fi
