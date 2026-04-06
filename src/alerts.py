import logging
from datetime import datetime
import os
from dotenv import load_dotenv
import requests


load_dotenv()
logger = logging.getLogger(__name__)

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")


def send_telegram_message(message):
    # Send a plain text message to Telegram chat using requests directly
    try:
        
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        payload = {
            "chat_id": TELEGRAM_CHAT_ID,
            "text": message,
            "parse_mode": "HTML"
        }
        response = requests.post(url, json=payload)
        if response.status_code == 200:
            logger.info("Telegram message sent successfully.")
        else:
            logger.error(f"Telegram error: {response.text}")
    except Exception as e:
        logger.error(f"Failed to send Telegram message: {e}")

def format_sentiment_label(score):
    # Convert numeric sentiment score to human readable label
    if score > 0.2:
        return "Positive"
    elif score < -0.2:
        return "Negative"
    else:
        return "Neutral"


def format_price_change(change_pct):
    # Format price change with arrow emoji
    if change_pct is None:
        return "N/A"
    if change_pct >= 0:
        return f"📈 +{change_pct}%"
    else:
        return f"📉 {change_pct}%"


def send_buzz_alert(buzz_results, threshold=1.5, min_mentions=2):
    # Send alert for tickers that cross the buzz threshold
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        logger.warning("Telegram credentials not set — skipping alert.")
        return

    # Filter tickers that cross threshold
    triggered = [
        r for r in buzz_results
        if abs(r["buzz_score"]) >= threshold
        and r["mention_count"] >= min_mentions
    ]

    if not triggered:
        logger.info("No tickers crossed buzz threshold — no alert sent.")
        return

    now = datetime.now().strftime("%I:%M %p IST")

    message = f"<b>🔥 Buzz Scanner Alert</b>\n\n"
    message += f"<b>Top buzzing stocks right now:</b>\n\n"

    for i, result in enumerate(triggered[:5], 1):
        ticker = result["ticker"]
        buzz = round(result["buzz_score"], 2)
        mentions = result["mention_count"]
        sentiment = format_sentiment_label(result["avg_sentiment"])
        price_str = format_price_change(result["price_change_pct"])
        price = result["price"] if result["price"] else "N/A"

        message += (
            f"{i}. <b>{ticker}</b>\n"
            f"   Buzz Score: {buzz}\n"
            f"   Price: {price} ({price_str})\n"
            f"   Sentiment: {sentiment}\n"
            f"   Mentions: {mentions}\n\n"
        )

    message += f"⏱ Updated: {now}"
    send_telegram_message(message)


def send_morning_digest(buzz_results):
    # Send morning digest with top 5 tickers regardless of threshold
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        logger.warning("Telegram credentials not set — skipping digest.")
        return

    if not buzz_results:
        logger.info("No buzz results for morning digest.")
        return

    today = datetime.now().strftime("%d %b %Y")
    message = f"<b>☀️ Good Morning! Buzz Scanner Digest</b>\n"
    message += f"<b>{today}</b>\n\n"
    message += f"<b>Top 5 stocks to watch today:</b>\n\n"

    for i, result in enumerate(buzz_results[:5], 1):
        ticker = result["ticker"]
        buzz = round(result["buzz_score"], 2)
        mentions = result["mention_count"]
        sentiment = format_sentiment_label(result["avg_sentiment"])
        price_str = format_price_change(result["price_change_pct"])

        message += (
            f"{i}. <b>{ticker}</b>\n"
            f"   Buzz Score: {buzz} | {price_str}\n"
            f"   Sentiment: {sentiment} | Mentions: {mentions}\n\n"
        )

    message += "Have a great trading day! 📊"
    send_telegram_message(message)