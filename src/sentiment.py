import logging
from datetime import datetime, timedelta
import yfinance as yf

logger = logging.getLogger(__name__)

# Global model variable — loaded once at startup, reused forever
finbert_pipeline = None


def load_model():
    # Load FinBERT model once and store globally — call this at startup only
    global finbert_pipeline
    try:
        from transformers import pipeline
        logger.info("Loading FinBERT model — this may take a few minutes on first run...")
        finbert_pipeline = pipeline(
            "text-classification",
            model="ProsusAI/finbert",
            tokenizer="ProsusAI/finbert",
            top_k=None
        )
        logger.info("FinBERT model loaded successfully.")
    except Exception as e:
        logger.error(f"Failed to load FinBERT: {e}")
        finbert_pipeline = None


def get_sentiment_score(text):
    # Score a single text using FinBERT — returns weighted score between -1 and +1
    global finbert_pipeline

    if finbert_pipeline is None:
        return 0.0

    try:
        # Truncate text to 512 chars — FinBERT limit
        text = text[:512]
        results = finbert_pipeline(text)

        # results is a list of list of dicts
        scores = results[0] if isinstance(results[0], list) else results

        score = 0.0
        for item in scores:
            label = item["label"].lower()
            confidence = item["score"]
            if label == "positive":
                score += confidence * 1.0
            elif label == "negative":
                score += confidence * -1.0
            elif label == "neutral":
                score += confidence * 0.0

        return round(score, 4)

    except Exception as e:
        logger.warning(f"Sentiment scoring failed: {e}")
        return 0.0


def get_recency_weight(timestamp):
    # Return decay weight based on how recent the article is
    now = datetime.now()
    age = now - timestamp

    if age <= timedelta(hours=1):
        return 1.0
    elif age <= timedelta(hours=6):
        return 0.7
    elif age <= timedelta(hours=24):
        return 0.4
    else:
        return 0.1


def get_price_info(ticker):
    # Fetch current price and day % change from yfinance
    # Indian stocks need .NS suffix for NSE
    INDIAN_TICKERS = [
        "RELIANCE", "TCS", "HDFCBANK", "INFY", "WIPRO", "ICICIBANK",
        "SBIN", "BAJFINANCE", "ADANIENT", "HINDUNILVR", "TATAMOTORS",
        "MARUTI", "ZOMATO", "PAYTM", "NYKAA"
    ]
    try:
        symbol = ticker + ".NS" if ticker in INDIAN_TICKERS else ticker
        stock = yf.Ticker(symbol)
        info = stock.fast_info
        price = round(info.last_price, 2)
        prev_close = round(info.previous_close, 2)
        change_pct = round(((price - prev_close) / prev_close) * 100, 2)
        return price, change_pct
    except Exception as e:
        logger.warning(f"Could not fetch price for {ticker}: {e}")
        return None, None


def compute_buzz_scores(extracted_tickers):
    # Compute buzz score for each ticker based on mentions, sentiment and recency
    buzz_results = []

    for ticker, data in extracted_tickers.items():
        mention_count = data["mention_count"]
        matched_texts = data["matched_texts"]

        if mention_count == 0:
            continue

        # Score each mention
        weighted_scores = []
        mention_details = []

        for match in matched_texts:
            text = match["text"]
            timestamp = match["timestamp"]
            source = match["source"]

            sentiment_score = get_sentiment_score(text)
            recency_weight = get_recency_weight(timestamp)
            weighted_scores.append(sentiment_score * recency_weight)

            mention_details.append({
                "ticker": ticker,
                "source": source,
                "text_snippet": text[:200],
                "sentiment": sentiment_score,
                "confidence": abs(sentiment_score),
                "timestamp": timestamp
            })

        # Average weighted sentiment
        avg_sentiment = round(sum(weighted_scores) / len(weighted_scores), 4) if weighted_scores else 0.0

        # Buzz score formula
        buzz_score = round(mention_count * avg_sentiment * (1 + len(weighted_scores) * 0.1), 4)

        # Get live price
        price, price_change_pct = get_price_info(ticker)

        buzz_results.append({
            "ticker": ticker,
            "buzz_score": buzz_score,
            "mention_count": mention_count,
            "avg_sentiment": avg_sentiment,
            "price": price,
            "price_change_pct": price_change_pct,
            "mention_details": mention_details
        })

    # Sort by absolute buzz score
    buzz_results.sort(key=lambda x: abs(x["buzz_score"]), reverse=True)
    logger.info(f"Buzz scores computed for {len(buzz_results)} tickers")
    return buzz_results