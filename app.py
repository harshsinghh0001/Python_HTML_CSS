from flask import Flask, render_template, request, jsonify
from scraper import fetch_headlines
from preprocess import clean_text
from simple_preprocess import simple_clean_text
from sentiment_model import predict_sentiment
from stock_analyzer import analyze_headline_impact
import pandas as pd
from datetime import datetime
import json
import nltk
import logging

app = Flask(__name__)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize NLTK data and model on startup
def initialize_app():
    """Initialize required NLTK data and sentiment model on startup."""
    try:
        logger.info("Downloading NLTK data...")
        nltk.download('punkt', quiet=True)
        nltk.download('stopwords', quiet=True)
        nltk.download('punkt_tab', quiet=True)
        logger.info("NLTK data downloaded successfully")
    except Exception as e:
        logger.warning(f"NLTK download warning: {e}")
    
    try:
        logger.info("Loading sentiment model...")
        from sentiment_model import load_model
        load_model()
        logger.info("Sentiment model loaded successfully")
    except Exception as e:
        logger.error(f"Model loading error: {e}")

# Initialize on import
initialize_app()

@app.route('/')
def index():
    """Main page with form for stock analysis"""
    return render_template('index.html')

@app.route('/analyze', methods=['GET', 'POST'])
def analyze():
    """Analyze news headlines and return results"""
    try:
        # Get user input from form (POST) or query string (GET)
        if request.method == 'POST':
            stock_ticker = request.form.get('stock_ticker', '').upper().strip()
        else:
            stock_ticker = request.args.get('stock_ticker', '').upper().strip()
        
        # Fetch headlines
        logger.info("Fetching headlines...")
        headlines = fetch_headlines()
        
        if not headlines:
            # Fallback to sample data
            headlines = [
                "Apple stock surges on strong iPhone sales",
                "Tech sector faces volatility amid AI concerns", 
                "Oil prices decline affecting energy stocks",
                "Market rally continues as Fed signals rate cuts",
                "Tesla reports record quarterly earnings"
            ]
        
        # Process headlines
        cleaned = []
        for h in headlines:
            try:
                cleaned_text = clean_text(h)
            except:
                cleaned_text = simple_clean_text(h)
            cleaned.append(cleaned_text)
        
        sentiments = predict_sentiment(cleaned)
        
        # Analyze each headline
        all_analyses = []
        for headline, sentiment in zip(headlines, sentiments):
            analysis = analyze_headline_impact(headline, sentiment)
            all_analyses.append(analysis)
        
        # Filter by stock ticker if specified
        if stock_ticker:
            filtered_analyses = []
            for analysis in all_analyses:
                affected_stocks = [stock.get('ticker', '') for stock in analysis.get('affected_stocks', [])]
                if stock_ticker in affected_stocks:
                    filtered_analyses.append(analysis)
            all_analyses = filtered_analyses
        
        # Prepare summary statistics
        stock_impacts = {}
        sector_impacts = {}
        
        for analysis in all_analyses:
            sentiment = analysis.get('sentiment', '')
            
            # Count stock impacts
            for stock in analysis.get('affected_stocks', []):
                ticker = stock.get('ticker', '')
                if ticker and ticker != 'MARKET':  # Skip general market indicators
                    if ticker not in stock_impacts:
                        stock_impacts[ticker] = {'rise': 0, 'fall': 0, 'stable': 0}
                    
                    if 'rise' in sentiment.lower() or 'positive' in sentiment.lower():
                        stock_impacts[ticker]['rise'] += 1
                    elif 'fall' in sentiment.lower() or 'negative' in sentiment.lower():
                        stock_impacts[ticker]['fall'] += 1
                    else:
                        stock_impacts[ticker]['stable'] += 1
            
            # Count sector impacts
            for sector in analysis.get('affected_sectors', []):
                if sector not in sector_impacts:
                    sector_impacts[sector] = {'rise': 0, 'fall': 0, 'stable': 0}
                
                if 'rise' in sentiment.lower() or 'positive' in sentiment.lower():
                    sector_impacts[sector]['rise'] += 1
                elif 'fall' in sentiment.lower() or 'negative' in sentiment.lower():
                    sector_impacts[sector]['fall'] += 1
                else:
                    sector_impacts[sector]['stable'] += 1
        
        # Overall market sentiment
        mapped_trends = []
        for sentiment in sentiments:
            s = sentiment.lower()
            if 'positive' in s or 'rise' in s:
                mapped_trends.append('rise')
            elif 'negative' in s or 'fall' in s:
                mapped_trends.append('fall')
            elif 'neutral' in s or 'stable' in s:
                mapped_trends.append('stable')
            else:
                mapped_trends.append('unknown')

        rise_count = mapped_trends.count('rise')
        fall_count = mapped_trends.count('fall')
        stable_count = mapped_trends.count('stable')
        
        # Determine overall market sentiment
        if rise_count > fall_count and rise_count > stable_count:
            overall_sentiment = "BULLISH - More positive news suggests market may rise"
        elif fall_count > rise_count and fall_count > stable_count:
            overall_sentiment = "BEARISH - More negative news suggests market may fall"
        else:
            overall_sentiment = "NEUTRAL - Mixed signals suggest market may remain stable"
        
        return render_template('results.html',
                             analyses=all_analyses,
                             stock_impacts=stock_impacts,
                             sector_impacts=sector_impacts,
                             overall_sentiment=overall_sentiment,
                             rise_count=rise_count,
                             fall_count=fall_count,
                             stable_count=stable_count,
                             stock_ticker=stock_ticker,
                             analysis_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    
    except Exception as e:
        logger.error(f"Error in analyze route: {str(e)}", exc_info=True)
        return render_template('error.html', error=str(e))

@app.route('/api/analyze', methods=['GET'])
def api_analyze():
    """API endpoint for programmatic access"""
    try:
        stock_ticker = request.args.get('ticker', '').upper().strip()
        
        # Fetch and analyze headlines (same logic as above)
        headlines = fetch_headlines()
        
        if not headlines:
            headlines = [
                "Apple stock surges on strong iPhone sales",
                "Tech sector faces volatility amid AI concerns", 
                "Oil prices decline affecting energy stocks",
                "Market rally continues as Fed signals rate cuts",
                "Tesla reports record quarterly earnings"
            ]
        
        # Process headlines
        cleaned = []
        for h in headlines:
            try:
                cleaned_text = clean_text(h)
            except:
                cleaned_text = simple_clean_text(h)
            cleaned.append(cleaned_text)
        
        sentiments = predict_sentiment(cleaned)
        
        # Analyze headlines
        all_analyses = []
        for headline, sentiment in zip(headlines, sentiments):
            analysis = analyze_headline_impact(headline, sentiment)
            all_analyses.append(analysis)
        
        # Filter by ticker if specified
        if stock_ticker:
            filtered_analyses = []
            for analysis in all_analyses:
                affected_stocks = [stock.get('ticker', '') for stock in analysis.get('affected_stocks', [])]
                if stock_ticker in affected_stocks:
                    filtered_analyses.append(analysis)
            all_analyses = filtered_analyses
        
        return jsonify({
            'status': 'success',
            'timestamp': datetime.now().isoformat(),
            'stock_ticker': stock_ticker,
            'headlines_analyzed': len(all_analyses),
            'analyses': all_analyses
        })
    
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/feed')
def api_feed():
    """Homepage news feed — returns sentiment-tagged headlines + trending stocks."""
    try:
        from stock_analyzer import STOCK_DATABASE

        headlines = fetch_headlines()
        if not headlines:
            headlines = [
                "Apple stock surges on strong iPhone sales",
                "Tech sector faces volatility amid AI concerns",
                "Oil prices decline affecting energy stocks",
                "Market rally continues as Fed signals rate cuts",
                "Tesla reports record quarterly earnings",
                "Microsoft Azure revenue beats Wall Street estimates",
                "Amazon AWS growth accelerates in Q3",
                "NVIDIA chips power new AI data center expansion",
            ]

        cleaned = []
        for h in headlines:
            try:
                cleaned_text = clean_text(h)
            except Exception:
                cleaned_text = simple_clean_text(h)
            cleaned.append(cleaned_text)

        sentiments = predict_sentiment(cleaned)

        feed_items = []
        stock_sentiments = {}   # ticker -> {rise, fall, stable, total, company}

        for i, (headline, sentiment) in enumerate(zip(headlines, sentiments)):
            analysis = analyze_headline_impact(headline, sentiment)

            s = sentiment.lower()
            if 'rise' in s or 'positive' in s:
                label = 'bullish'
            elif 'fall' in s or 'negative' in s:
                label = 'bearish'
            else:
                label = 'neutral'

            tickers = [
                st['ticker'] for st in analysis.get('affected_stocks', [])
                if st.get('ticker') and st['ticker'] != 'MARKET'
            ][:3]

            sectors = analysis.get('affected_sectors', [])[:2]

            # Build a short summary from the analysis list (strip emoji prefix)
            summary_parts = []
            for part in analysis.get('analysis', [])[:2]:
                clean = part.lstrip('📊📈🏭🌐 ').strip()
                if clean:
                    summary_parts.append(clean)
            summary = ' · '.join(summary_parts) if summary_parts else ''

            feed_items.append({
                'headline': headline,
                'sentiment': sentiment,
                'sentiment_label': label,
                'tickers': tickers,
                'sectors': sectors,
                'summary': summary,
                'minutes_ago': i * 3       # visual stagger
            })

            for ticker in tickers:
                company = STOCK_DATABASE.get(ticker, ticker)
                if ticker not in stock_sentiments:
                    stock_sentiments[ticker] = {
                        'rise': 0, 'fall': 0, 'stable': 0,
                        'total': 0, 'company': company
                    }
                if label == 'bullish':
                    stock_sentiments[ticker]['rise'] += 1
                elif label == 'bearish':
                    stock_sentiments[ticker]['fall'] += 1
                else:
                    stock_sentiments[ticker]['stable'] += 1
                stock_sentiments[ticker]['total'] += 1

        # Sort by total mentions
        sorted_stocks = sorted(
            stock_sentiments.items(),
            key=lambda x: x[1]['total'], reverse=True
        )[:6]

        trending = []
        for ticker, counts in sorted_stocks:
            total = max(counts['total'], 1)
            if counts['rise'] >= counts['fall'] and counts['rise'] >= counts['stable']:
                dominant = 'bullish'
                pct = round(counts['rise'] / total * 100)
                score = f"+{pct}%"
            elif counts['fall'] > counts['rise'] and counts['fall'] >= counts['stable']:
                dominant = 'bearish'
                pct = round(counts['fall'] / total * 100)
                score = f"-{pct}%"
            else:
                dominant = 'neutral'
                pct = round(counts['stable'] / total * 100)
                score = f"~{pct}%"

            trending.append({
                'ticker': ticker,
                'company': counts['company'],
                'dominant': dominant,
                'score': score,
                'rise': counts['rise'],
                'fall': counts['fall'],
                'stable': counts['stable'],
                'total': counts['total'],
            })

        # Overall insight text
        total_all = len(sentiments)
        rise_all = sum(1 for s in sentiments if 'rise' in s.lower() or 'positive' in s.lower())
        fall_all = sum(1 for s in sentiments if 'fall' in s.lower() or 'negative' in s.lower())
        bull_pct = round(rise_all / max(total_all, 1) * 100)
        bear_pct = round(fall_all / max(total_all, 1) * 100)

        if bull_pct > 55:
            insight = (f"With {bull_pct}% of headlines carrying a bullish tone, our aggregate "
                       "sentiment index signals a <strong>risk-on environment</strong>. "
                       "Large-cap tech and financials remain the primary beneficiaries.")
        elif bear_pct > 55:
            insight = (f"With {bear_pct}% of headlines tilting negative, our engine detects "
                       "a <strong>risk-off rotation</strong>. Defensive sectors and commodities "
                       "may outperform in the near term.")
        else:
            insight = ("Despite the volatility in small-cap sectors, our aggregate sentiment "
                       "index suggests a <strong>rotation into value stocks</strong> as "
                       "long-term yields stabilize. Large-cap tech remains the primary "
                       "defensive anchor.")

        return jsonify({
            'status': 'success',
            'feed': feed_items[:9],
            'trending': trending,
            'insight': insight,
            'analysis_time': datetime.now().strftime('%H:%M'),
        })

    except Exception as e:
        logger.error(f"Feed API error: {e}", exc_info=True)
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/stocks')
def api_stocks():
    """API endpoint to get list of stocks mentioned in recent news"""
    try:
        headlines = fetch_headlines()
        
        if not headlines:
            headlines = [
                "Apple stock surges on strong iPhone sales",
                "Tech sector faces volatility amid AI concerns", 
                "Oil prices decline affecting energy stocks",
                "Market rally continues as Fed signals rate cuts",
                "Tesla reports record quarterly earnings"
            ]
        
        # Process headlines
        cleaned = []
        for h in headlines:
            try:
                cleaned_text = clean_text(h)
            except:
                cleaned_text = simple_clean_text(h)
            cleaned.append(cleaned_text)
        
        sentiments = predict_sentiment(cleaned)
        
        # Get all mentioned stocks
        all_stocks = set()
        for headline, sentiment in zip(headlines, sentiments):
            analysis = analyze_headline_impact(headline, sentiment)
            for stock in analysis.get('affected_stocks', []):
                ticker = stock.get('ticker', '')
                if ticker and ticker != 'MARKET':  # Skip general market indicators
                    all_stocks.add(ticker)
        
        return jsonify({
            'status': 'success',
            'stocks': list(all_stocks),
            'count': len(all_stocks)
        })
    
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)

# © [current year] Praveen Kumar. All rights reserved. 