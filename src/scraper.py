import feedparser
import requests
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# All RSS feeds to scrape
RSS_FEEDS = [
    {"name": "Economic Times",    "url": "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms"},
    {"name": "Moneycontrol",      "url": "https://www.moneycontrol.com/rss/MCtopnews.xml"},
    {"name": "Reuters",           "url": "https://feeds.reuters.com/reuters/businessNews"},
    {"name": "Yahoo Finance",     "url": "https://finance.yahoo.com/news/rssindex"},
    {"name": "ET Tech",           "url": "https://economictimes.indiatimes.com/tech/rssfeeds/13357270.cms"},
    {"name": "BS Markets",        "url": "https://www.business-standard.com/rss/markets-106.rss"},
    {"name": "Livemint Markets",  "url": "https://www.livemint.com/rss/markets"},
    {"name": "NDTV Profit",       "url": "https://feeds.feedburner.com/ndtvprofit-latest"},
]

def parse_feed(feed_info, max_articles=50):
    # Parse a single RSS feed and return list of articles
    articles = []
    try:
        feed = feedparser.parse(feed_info["url"])
        for entry in feed.entries[:max_articles]:
            text = ""
            if hasattr(entry, "title"):
                text += entry.title + " "
            if hasattr(entry, "summary"):
                text += entry.summary

            published = datetime.now()
            if hasattr(entry, "published_parsed") and entry.published_parsed:
                published = datetime(*entry.published_parsed[:6])

            articles.append({
                "source": feed_info["name"],
                "text": text.strip(),
                "timestamp": published,
                "url": entry.link if hasattr(entry, "link") else ""
            })

        logger.info(f"Scraped {len(articles)} articles from {feed_info['name']}")

    except Exception as e:
        logger.warning(f"Failed to scrape {feed_info['name']}: {e}")

    return articles


def scrape_all(max_articles_per_feed=50):
    # Scrape all RSS feeds and return combined list of articles
    all_articles = []
    for feed in RSS_FEEDS:
        articles = parse_feed(feed, max_articles_per_feed)
        all_articles.extend(articles)

    logger.info(f"Total articles scraped: {len(all_articles)}")
    return all_articles