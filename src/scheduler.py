import logging
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime
import pytz


logger = logging.getLogger(__name__)


def run_pipeline(config):
    # Main pipeline — scrape, extract, score, save, alert
    logger.info(f"Pipeline started at {datetime.now().strftime('%H:%M:%S')}")

    try:
        from src.scraper import scrape_all
        from src.extractor import extract_tickers
        from src.sentiment import compute_buzz_scores
        from src.database import save_buzz_scores, purge_old_data
        from src.alerts import send_buzz_alert

        # Step 1 — scrape news
        logger.info("Step 1: Scraping news feeds...")
        articles = scrape_all(
            max_articles_per_feed=config["scraping"]["max_articles_per_feed"]
        )

        if not articles:
            logger.warning("No articles scraped — skipping this run.")
            return

        # Step 2 — extract ticker mentions
        logger.info("Step 2: Extracting ticker mentions...")
        watchlist = config["watchlist"]
        extracted = extract_tickers(articles, watchlist)

        if not extracted:
            logger.warning("No ticker mentions found — skipping this run.")
            return

        # Step 3 — compute buzz scores with FinBERT
        logger.info("Step 3: Computing buzz scores with FinBERT...")
        buzz_results = compute_buzz_scores(extracted)

        if not buzz_results:
            logger.warning("No buzz scores computed — skipping save.")
            return

        # Step 4 — save to database
        logger.info("Step 4: Saving to database...")
        save_buzz_scores(buzz_results)

        # Step 5 — send Telegram alert
        logger.info("Step 5: Sending Telegram alert...")
        threshold = config["alerts"]["buzz_threshold"]
        min_mentions = config["alerts"]["min_mentions_to_alert"]
        send_buzz_alert(buzz_results, threshold, min_mentions)

        # Step 6 — purge old data
        purge_old_data(days=30)

        logger.info(f"Pipeline completed successfully. Top ticker: {buzz_results[0]['ticker']}")

    except Exception as e:
        logger.error(f"Pipeline failed: {e}", exc_info=True)


def send_morning_digest_job(config):
    # Morning digest job — sends top 5 tickers at 9am IST
    try:
        from src.database import get_latest_buzz_scores
        from src.alerts import send_morning_digest

        buzz_results = get_latest_buzz_scores(limit=5)
        send_morning_digest(buzz_results)
        logger.info("Morning digest sent.")
    except Exception as e:
        logger.error(f"Morning digest failed: {e}")

def start_scheduler(config):
    # Start APScheduler with pipeline + morning digest jobs
    
    ist = pytz.timezone(config["scheduler"]["timezone"])
    scheduler = BackgroundScheduler(timezone=ist)

    # Run pipeline every 30 minutes
    interval = config["scheduler"]["interval_minutes"]
    scheduler.add_job(
        run_pipeline,
        "interval",
        minutes=interval,
        args=[config],
        id="pipeline_job",
        name="Buzz Pipeline"
    )

    # Morning digest at 9:00 AM IST
    digest_time = config["scheduler"]["morning_digest_time"].split(":")
    scheduler.add_job(
        send_morning_digest_job,
        CronTrigger(
            hour=int(digest_time[0]),
            minute=int(digest_time[1]),
            timezone=ist
        ),
        args=[config],
        id="morning_digest",
        name="Morning Digest"
    )

    scheduler.start()
    logger.info(f"Scheduler started — pipeline runs every {interval} minutes.")
    return scheduler