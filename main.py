import os
import sys
import logging
import yaml
import subprocess
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S"
)
logger = logging.getLogger(__name__)


def load_config():
    # Load config.yaml from root directory
    config_path = os.path.join(os.path.dirname(__file__), "config.yaml")
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


def print_banner(config):
    # Print startup banner with system info
    indian = config["watchlist"]["indian"]
    us = config["watchlist"]["us"]
    total = len(indian) + len(us)
    interval = config["scheduler"]["interval_minutes"]

    print("\n" + "=" * 45)
    print("       BUZZ SCANNER STARTING UP 📡")
    print("=" * 45)
    print(f"  Tickers loaded     : {total}")
    print(f"  Indian tickers     : {len(indian)}")
    print(f"  US tickers         : {len(us)}")
    print(f"  Scheduler interval : every {interval} minutes")
    print(f"  Telegram alerts    : ENABLED")
    print(f"  Dashboard          : http://localhost:8501")
    print("=" * 45 + "\n")


def main():
    # Load config
    config = load_config()

    # Print banner
    print_banner(config)

    # Step 1 — initialize database
    logger.info("Initializing database...")
    from src.database import init_db
    init_db()

    # Step 2 — load FinBERT model once
    logger.info("Loading FinBERT model — please wait, this may take 2-3 minutes on first run...")
    from src.sentiment import load_model
    load_model()
    logger.info("FinBERT ready.")

    # Step 3 — run pipeline immediately on startup
    logger.info("Running first pipeline scan now...")
    from src.scheduler import run_pipeline
    run_pipeline(config)

    # Step 4 — start scheduler for subsequent runs
    logger.info("Starting background scheduler...")
    from src.scheduler import start_scheduler
    scheduler = start_scheduler(config)

    # Step 5 — start Streamlit dashboard
    logger.info("Launching Streamlit dashboard...")
    print("\n✅ Everything is running!")
    print("📊 Open your dashboard at: http://localhost:8501")
    print("📱 Check your Telegram for alerts")
    print("🛑 Press CTRL+C to stop\n")

    try:
        subprocess.run([
            sys.executable, "-m", "streamlit", "run",
            os.path.join(os.path.dirname(__file__), "src", "dashboard.py"),
            "--server.port", "8501",
            "--server.headless", "true"
        ])
    except KeyboardInterrupt:
        logger.info("Shutting down...")
        scheduler.shutdown()
        logger.info("Buzz Scanner stopped.")


if __name__ == "__main__":
    main()