"""
Scheduled Jobs for FinanceiraAI

This module contains all scheduled background jobs including:
- Daily anomaly detection scan
- Market intelligence monitoring
- Other periodic maintenance tasks
"""

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from datetime import datetime, timedelta
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global scheduler instance
scheduler = None


def run_daily_anomaly_scan():
    """
    Runs daily anomaly detection for all users.
    Scheduled to run at 6:00 AM daily.
    """
    from app import app
    from database import db
    from models import Usuario, Despesa, SpendingAnomaly
    from services import SpendingAnomalyDetector

    logger.info(f"[{datetime.now()}] Starting daily anomaly scan...")

    with app.app_context():
        try:
            detector = SpendingAnomalyDetector()

            # Get all active users
            users = Usuario.query.filter_by(ativo=True).all()
            total_anomalies = 0
            users_processed = 0

            for user in users:
                try:
                    # Get user's expenses
                    despesas = Despesa.query.filter_by(
                        usuario_id=user.id,
                        ativo=True
                    ).all()

                    if not despesas:
                        continue

                    despesas_data = [d.to_dict() for d in despesas]

                    # Run anomaly detection
                    detected = detector.analyze_user_spending(despesas_data, dias=90)

                    # Save new anomalies
                    saved = 0
                    for anomaly in detected:
                        # Avoid duplicates - check for similar recent anomalies
                        existing = None
                        if anomaly.expense_id:
                            existing = SpendingAnomaly.query.filter_by(
                                user_id=user.id,
                                expense_id=anomaly.expense_id,
                                tipo=anomaly.tipo
                            ).first()

                        if not existing:
                            new_anomaly = SpendingAnomaly(
                                user_id=user.id,
                                expense_id=anomaly.expense_id,
                                tipo=anomaly.tipo,
                                severidade=anomaly.severidade,
                                descricao=anomaly.descricao,
                                valor_esperado=anomaly.valor_esperado,
                                valor_real=anomaly.valor_real,
                                categoria=anomaly.categoria,
                                desvio_percentual=anomaly.desvio_percentual
                            )
                            db.session.add(new_anomaly)
                            saved += 1

                    if saved > 0:
                        db.session.commit()
                        total_anomalies += saved
                        logger.info(f"  User {user.id}: {saved} new anomalies detected")

                    users_processed += 1

                except Exception as e:
                    logger.error(f"  Error processing user {user.id}: {e}")
                    db.session.rollback()
                    continue

            logger.info(
                f"[{datetime.now()}] Daily anomaly scan completed. "
                f"Processed {users_processed} users, found {total_anomalies} new anomalies."
            )

        except Exception as e:
            logger.error(f"Error in daily anomaly scan: {e}")


def run_market_monitoring():
    """
    Runs market monitoring for all users with active monitoring.
    Scheduled to run every 5 minutes.
    """
    from app import app
    from database import db
    from models import MonitoringStatus
    from services import MarketIntelligenceAgent

    logger.info(f"[{datetime.now()}] Starting market monitoring check...")

    with app.app_context():
        try:
            agent = MarketIntelligenceAgent()
            now = datetime.utcnow()

            # Get users with active monitoring that need checking
            usuarios_pendentes = MonitoringStatus.query.filter(
                MonitoringStatus.is_active == True,
                MonitoringStatus.next_check <= now
            ).all()

            if not usuarios_pendentes:
                logger.debug("No users pending market check")
                return

            logger.info(f"Running market check for {len(usuarios_pendentes)} users")

            total_alerts = 0
            for status in usuarios_pendentes:
                try:
                    # Run monitoring
                    resultado = agent.monitorar_carteira(status.user_id)
                    alerts_count = resultado.get('alertas_gerados', 0)
                    total_alerts += alerts_count

                    # Update next check time
                    status.last_check = now
                    status.next_check = now + timedelta(minutes=status.interval_minutes)

                    if alerts_count > 0:
                        logger.info(f"  User {status.user_id}: {alerts_count} alerts generated")

                except Exception as e:
                    logger.error(f"  Error monitoring user {status.user_id}: {e}")
                    continue

            db.session.commit()

            logger.info(
                f"[{datetime.now()}] Market monitoring completed. "
                f"Checked {len(usuarios_pendentes)} users, generated {total_alerts} alerts."
            )

        except Exception as e:
            logger.error(f"Error in market monitoring: {e}")
            db.session.rollback()


def cleanup_old_alerts():
    """
    Cleanup old market alerts to keep the database clean.
    Removes read alerts older than 30 days.
    """
    from app import app
    from database import db
    from models import MarketAlert

    logger.info(f"[{datetime.now()}] Starting market alerts cleanup...")

    with app.app_context():
        try:
            cutoff = datetime.utcnow() - timedelta(days=30)

            # Delete old read alerts
            deleted = MarketAlert.query.filter(
                MarketAlert.was_read == True,
                MarketAlert.created_at < cutoff
            ).delete(synchronize_session=False)

            db.session.commit()

            logger.info(f"[{datetime.now()}] Market alerts cleanup completed. Removed {deleted} old alerts.")

        except Exception as e:
            logger.error(f"Error in market alerts cleanup: {e}")
            db.session.rollback()


def cleanup_old_anomalies():
    """
    Cleanup old reviewed anomalies to keep the database clean.
    Removes reviewed anomalies older than 90 days.
    """
    from app import app
    from database import db
    from models import SpendingAnomaly

    logger.info(f"[{datetime.now()}] Starting old anomaly cleanup...")

    with app.app_context():
        try:
            cutoff = datetime.utcnow() - timedelta(days=90)

            # Delete old reviewed anomalies
            deleted = SpendingAnomaly.query.filter(
                SpendingAnomaly.was_reviewed == True,
                SpendingAnomaly.created_at < cutoff
            ).delete(synchronize_session=False)

            db.session.commit()

            logger.info(f"[{datetime.now()}] Cleanup completed. Removed {deleted} old anomalies.")

        except Exception as e:
            logger.error(f"Error in anomaly cleanup: {e}")
            db.session.rollback()


def init_scheduler(app):
    """
    Initialize and start the background scheduler.

    Args:
        app: Flask application instance
    """
    global scheduler

    if scheduler is not None:
        logger.info("Scheduler already initialized")
        return scheduler

    scheduler = BackgroundScheduler(
        timezone='America/Sao_Paulo',
        job_defaults={
            'coalesce': True,
            'max_instances': 1,
            'misfire_grace_time': 3600
        }
    )

    # Schedule daily anomaly scan at 6:00 AM (Brasilia time)
    scheduler.add_job(
        run_daily_anomaly_scan,
        trigger=CronTrigger(hour=6, minute=0),
        id='daily_anomaly_scan',
        name='Daily Spending Anomaly Detection',
        replace_existing=True
    )

    # Schedule weekly cleanup on Sundays at 3:00 AM
    scheduler.add_job(
        cleanup_old_anomalies,
        trigger=CronTrigger(day_of_week='sun', hour=3, minute=0),
        id='weekly_anomaly_cleanup',
        name='Weekly Anomaly Cleanup',
        replace_existing=True
    )

    # Schedule market monitoring every 5 minutes (during trading hours)
    scheduler.add_job(
        run_market_monitoring,
        trigger=IntervalTrigger(minutes=5),
        id='market_monitoring',
        name='Market Intelligence Monitoring',
        replace_existing=True
    )

    # Schedule weekly market alerts cleanup on Saturdays at 4:00 AM
    scheduler.add_job(
        cleanup_old_alerts,
        trigger=CronTrigger(day_of_week='sat', hour=4, minute=0),
        id='weekly_alerts_cleanup',
        name='Weekly Market Alerts Cleanup',
        replace_existing=True
    )

    # Start the scheduler
    scheduler.start()
    logger.info("Background scheduler started successfully")

    return scheduler


def shutdown_scheduler():
    """Gracefully shutdown the scheduler."""
    global scheduler

    if scheduler is not None:
        scheduler.shutdown(wait=False)
        logger.info("Background scheduler shut down")
        scheduler = None


def get_scheduler_status():
    """Get the current status of scheduled jobs."""
    global scheduler

    if scheduler is None:
        return {"status": "not_initialized", "jobs": []}

    jobs = []
    for job in scheduler.get_jobs():
        jobs.append({
            "id": job.id,
            "name": job.name,
            "next_run": job.next_run_time.isoformat() if job.next_run_time else None,
            "trigger": str(job.trigger)
        })

    return {
        "status": "running" if scheduler.running else "stopped",
        "jobs": jobs
    }


# Manual trigger functions for testing/admin purposes
def trigger_anomaly_scan_now():
    """Manually trigger an anomaly scan (useful for testing)."""
    run_daily_anomaly_scan()


def trigger_cleanup_now():
    """Manually trigger cleanup (useful for testing)."""
    cleanup_old_anomalies()


def trigger_market_monitoring_now():
    """Manually trigger market monitoring (useful for testing)."""
    run_market_monitoring()


def trigger_alerts_cleanup_now():
    """Manually trigger market alerts cleanup (useful for testing)."""
    cleanup_old_alerts()
