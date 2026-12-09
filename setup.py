#!/usr/bin/env python3
"""
Setup script to initialize NLTK data and train the sentiment model.
Run this before deploying to production.
"""
import nltk
import logging
from sentiment_model import train_model, load_model
from preprocess import clean_text

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def setup():
    """Download NLTK data and ensure model exists."""
    logger.info("Setting up SignalStreet...")
    
    # Download NLTK data
    logger.info("Downloading NLTK data...")
    nltk_data = ['punkt', 'stopwords', 'punkt_tab']
    for data in nltk_data:
        try:
            nltk.download(data, quiet=True)
            logger.info(f"Downloaded {data}")
        except Exception as e:
            logger.error(f"Failed to download {data}: {e}")
    
    # Ensure model is trained
    logger.info("Ensuring sentiment model exists...")
    try:
        model, vectorizer = load_model()
        logger.info("Model loaded successfully")
    except Exception as e:
        logger.info(f"Model not found, training new model: {e}")
        X_train = [
            "stocks rally", "market gains", "shares surge", "stock price rises", "market up",
            "earnings beat expectations", "revenue growth", "profit increase", "positive outlook",
            "bullish market", "stock jumps", "price climbs", "market advances", "gains momentum",
            "stocks fall", "market drops", "shares decline", "stock price falls", "market down",
            "earnings miss", "revenue decline", "profit decrease", "negative outlook",
            "bearish market", "stock plunges", "price drops", "market retreats", "loses momentum",
            "stocks stable", "market steady", "shares unchanged", "stock price stable", "market flat",
            "earnings in line", "revenue stable", "profit steady", "neutral outlook",
        ]
        y_train = (
            ["rise"] * 15 + 
            ["fall"] * 15 + 
            ["stable"] * 10
        )
        train_model(X_train, y_train)
        logger.info("Model trained successfully")
    
    # Test preprocessing
    logger.info("Testing preprocessing...")
    test_text = "Stocks rally as Fed signals rate pause!"
    try:
        cleaned = clean_text(test_text)
        logger.info(f"Preprocessing test passed: '{cleaned}'")
    except Exception as e:
        logger.error(f"Preprocessing test failed: {e}")
    
    logger.info("Setup complete!")

if __name__ == "__main__":
    setup()
