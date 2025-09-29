from __future__ import annotations

from datetime import date
from apscheduler.schedulers.background import BackgroundScheduler

from .services.allocation import run_allocation_for_date
from .services.deferment import rollover_deferred_orders


def _job():
    today = date.today()
    rollover_deferred_orders(today)
    run_allocation_for_date(today)


def start_scheduler(app):
    scheduler = BackgroundScheduler(timezone="UTC")
    # 07:00 local may differ; using 07:00 UTC for simplicity. Adjust via env if needed.
    scheduler.add_job(_job, "cron", hour=7, minute=0, id="daily_allocation")
    scheduler.start()
    print("Scheduler started. Press Ctrl+C to exit.")
    try:
        # Run Flask app if desired, otherwise keep scheduler running
        import time
        while True:
            time.sleep(3600)
    except (KeyboardInterrupt, SystemExit):
        scheduler.shutdown()


