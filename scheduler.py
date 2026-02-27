"""
Scheduler for running the KPI workflow on a weekly basis.
"""

import os
import sys
from datetime import datetime
from pathlib import Path

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.utils import get_logger, load_config
from main import KPIWorkflowOrchestrator


def run_weekly_workflow():
    """Execute the weekly KPI workflow."""
    logger = get_logger("scheduler")
    
    logger.info("=" * 60)
    logger.info("Scheduled workflow triggered")
    logger.info(f"Execution time: {datetime.now()}")
    logger.info("=" * 60)
    
    try:
        orchestrator = KPIWorkflowOrchestrator()
        report = orchestrator.run()
        
        logger.info(f"Workflow completed successfully")
        logger.info(f"Report ID: {report.report_id}")
        logger.info(f"Alerts: {report.critical_alerts_count} critical, {report.warning_alerts_count} warning")
        
        return report
    
    except Exception as e:
        logger.error(f"Scheduled workflow failed: {e}")
        raise


def create_scheduler():
    """Create and configure the scheduler."""
    config = load_config()
    scheduler_config = config.get("scheduler", {})
    
    scheduler = BlockingScheduler()
    
    # Get schedule settings
    day_of_week = scheduler_config.get("day_of_week", "monday")
    hour = scheduler_config.get("hour", 9)
    minute = scheduler_config.get("minute", 0)
    timezone = scheduler_config.get("timezone", "America/Los_Angeles")
    
    # Create cron trigger
    trigger = CronTrigger(
        day_of_week=day_of_week,
        hour=hour,
        minute=minute,
        timezone=timezone
    )
    
    # Add job
    scheduler.add_job(
        run_weekly_workflow,
        trigger=trigger,
        id="weekly_kpi_workflow",
        name="Weekly KPI Workflow",
        replace_existing=True
    )
    
    return scheduler


def main():
    """Main entry point for the scheduler."""
    logger = get_logger("scheduler")
    
    print("\n" + "=" * 60)
    print("KPI Workflow Scheduler")
    print("=" * 60 + "\n")
    
    config = load_config()
    scheduler_config = config.get("scheduler", {})
    
    if not scheduler_config.get("enabled", True):
        print("Scheduler is disabled in config. Running workflow once...")
        run_weekly_workflow()
        return
    
    scheduler = create_scheduler()
    
    # Print schedule info
    day = scheduler_config.get("day_of_week", "monday")
    hour = scheduler_config.get("hour", 9)
    minute = scheduler_config.get("minute", 0)
    tz = scheduler_config.get("timezone", "America/Los_Angeles")
    
    print(f"Schedule: Every {day.capitalize()} at {hour:02d}:{minute:02d} ({tz})")
    print(f"Started at: {datetime.now()}")
    print("\nPress Ctrl+C to stop\n")
    
    try:
        logger.info("Scheduler started")
        scheduler.start()
    except KeyboardInterrupt:
        logger.info("Scheduler stopped by user")
        print("\nScheduler stopped.")
    except Exception as e:
        logger.error(f"Scheduler error: {e}")
        raise


if __name__ == "__main__":
    main()
