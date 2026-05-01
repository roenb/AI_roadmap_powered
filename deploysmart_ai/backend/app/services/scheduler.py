from apscheduler.schedulers.background import BackgroundScheduler
from .ai_engine import ai_bot
from .persistence import db
from .email import email_client
from ..core.logging import logger

def run_weekly_newsletter_job():
    """Generates and sends the weekly AI survival guide."""
    logger.info("[Cron] Starting Weekly Newsletter Generation...")
    
    # In a real DB, this would be a paginated query of active subscribers
    # For now, we simulate iterating the subscriber list
    # subscribers = db.get_active_subscribers() 
    
    # Demo: Send to a test user
    demo_users = [{"email": "user@example.com", "industry": "Construction"}]
    
    for user in demo_users:
        industry = user["industry"]
        
        # 1. Generate Content
        content = ai_bot.generate_weekly_newsletter(industry)
        
        # 2. Send Email
        email_client.send_email(
            to_address=user["email"],
            subject=f"[DeploySmart] The Agentic Shift in {industry}",
            body_html=f"<pre>{content}</pre>"
        )
        
    logger.info("[Cron] Newsletter Job Complete.")

def start_scheduler():
    scheduler = BackgroundScheduler()
    # Run every minute for DEMO purposes (Change to 'cron' for prod)
    scheduler.add_job(run_weekly_newsletter_job, 'interval', minutes=60)
    scheduler.start()
    logger.info("[System] Scheduler active.")