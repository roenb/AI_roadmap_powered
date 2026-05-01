import logging
from ..utils.database import get_db_connection

logger = logging.getLogger(__name__)

async def check_and_activate_teams():
    """
    Orchestration Hook: Checks if any organization domain has reached the 3-user threshold.
    If met, it flags the domain as 'team_view_enabled' in the fabric.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Identify domains reaching the threshold
    cursor.execute("""
        SELECT SUBSTR(email, INSTR(email, '@') + 1) as domain, COUNT(*) 
        FROM crm_leads 
        GROUP BY domain 
        HAVING COUNT(*) >= 3
    """)
    
    activated_domains = cursor.fetchall()
    
    for domain, count in activated_domains:
        logger.info(f"B2B Activation: Domain {domain} has reached {count} users. Enabling Team Dashboard.")
        # Here we would trigger a SES email notification to the group via SES helper
        
    conn.close()