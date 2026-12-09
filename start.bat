@echo off
REM Production startup script for SignalStreet (Windows)
REM This ensures NLTK data is downloaded before starting the server

echo Starting SignalStreet...

REM Run setup to ensure NLTK data and model are ready
python setup.py

REM Start the server
if "%1"=="production" (
    echo Starting in production mode with gunicorn...
    gunicorn -c gunicorn_config.py app:app
) else (
    echo Starting in development mode...
    python app.py
)
