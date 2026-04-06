import sqlite3
import logging
from datetime import datetime, timedelta
import os

logger = logging.getLogger(__name__)

# Database file path
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "buzz.db")


def get_connection():
    # Get a connection to the SQLite database
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    # Create tables if they don't exist — safe to call multiple times
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS buzz_scores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL,
            buzz_score REAL,
            mention_count INTEGER,
            avg_sentiment REAL,
            price REAL,
            price_change_pct REAL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS mentions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL,
            source TEXT,
            text_snippet TEXT,
            sentiment REAL,
            confidence REAL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()
    logger.info("Database initialized successfully.")


def save_buzz_scores(buzz_results):
    # Save list of buzz score results to database
    conn = get_connection()
    cursor = conn.cursor()

    for result in buzz_results:
        cursor.execute("""
            INSERT INTO buzz_scores
            (ticker, buzz_score, mention_count, avg_sentiment, price, price_change_pct, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            result["ticker"],
            result["buzz_score"],
            result["mention_count"],
            result["avg_sentiment"],
            result["price"],
            result["price_change_pct"],
            datetime.now()
        ))

        # Save individual mentions
        for mention in result.get("mention_details", []):
            cursor.execute("""
                INSERT INTO mentions
                (ticker, source, text_snippet, sentiment, confidence, timestamp)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                mention["ticker"],
                mention["source"],
                mention["text_snippet"],
                mention["sentiment"],
                mention["confidence"],
                mention["timestamp"]
            ))

    conn.commit()
    conn.close()
    logger.info(f"Saved {len(buzz_results)} buzz scores to database.")


def get_latest_buzz_scores(limit=20):
    # Get the most recent buzz score for each ticker
    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            SELECT ticker, buzz_score, mention_count, avg_sentiment,
                   price, price_change_pct, timestamp
            FROM buzz_scores
            WHERE timestamp = (
                SELECT MAX(timestamp) FROM buzz_scores b2
                WHERE b2.ticker = buzz_scores.ticker
            )
            ORDER BY ABS(buzz_score) DESC
            LIMIT ?
        """, (limit,))
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    except Exception as e:
        logger.warning(f"Could not fetch buzz scores: {e}")
        return []
    finally:
        conn.close()


def get_buzz_history(ticker, hours=24):
    # Get buzz score history for a specific ticker over last N hours
    conn = get_connection()
    cursor = conn.cursor()

    try:
        since = datetime.now() - timedelta(hours=hours)
        cursor.execute("""
            SELECT ticker, buzz_score, mention_count, avg_sentiment, timestamp
            FROM buzz_scores
            WHERE ticker = ? AND timestamp >= ?
            ORDER BY timestamp ASC
        """, (ticker, since))
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    except Exception as e:
        logger.warning(f"Could not fetch history for {ticker}: {e}")
        return []
    finally:
        conn.close()


def get_recent_mentions(limit=50):
    # Get most recent mentions across all tickers
    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            SELECT ticker, source, text_snippet, sentiment, confidence, timestamp
            FROM mentions
            ORDER BY timestamp DESC
            LIMIT ?
        """, (limit,))
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    except Exception as e:
        logger.warning(f"Could not fetch mentions: {e}")
        return []
    finally:
        conn.close()


def get_alerts_today():
    # Count how many tickers triggered alerts today
    conn = get_connection()
    cursor = conn.cursor()

    try:
        today = datetime.now().date()
        cursor.execute("""
            SELECT COUNT(DISTINCT ticker) FROM buzz_scores
            WHERE DATE(timestamp) = ?
            AND ABS(buzz_score) >= 1.5
        """, (str(today),))
        count = cursor.fetchone()[0]
        return count
    except Exception as e:
        logger.warning(f"Could not count alerts: {e}")
        return 0
    finally:
        conn.close()


def purge_old_data(days=30):
    # Delete records older than N days to keep DB clean
    conn = get_connection()
    cursor = conn.cursor()

    cutoff = datetime.now() - timedelta(days=days)
    cursor.execute("DELETE FROM buzz_scores WHERE timestamp < ?", (cutoff,))
    cursor.execute("DELETE FROM mentions WHERE timestamp < ?", (cutoff,))
    conn.commit()
    conn.close()
    logger.info(f"Purged data older than {days} days.")