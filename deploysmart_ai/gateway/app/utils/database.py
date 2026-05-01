import sqlite3
import os
import hashlib
from typing import Dict, Any, List

# Database configuration uses environment variables to abstract between SQLite (local dev) 
# and PostgreSQL (production/Aurora).
DB_TYPE = os.getenv("DB_TYPE", "sqlite").lower()
DB_NAME = os.getenv("DB_NAME", "gateway.db")

# NOTE: Production configuration would require: DB_HOST, DB_PORT, DB_USER, DB_PASS

# --- Local SQLite Implementation ---
DB_PATH = os.getenv("DB_PATH", f"./data/{DB_NAME}")
if not os.path.exists(os.path.dirname(DB_PATH)):
    os.makedirs(os.path.dirname(DB_PATH))


def get_db_connection():
    if DB_TYPE == "sqlite":
        return sqlite3.connect(DB_PATH)
    
    # NOTE: In a production environment with PostgreSQL, this block would establish a connection pool.
    # For local simplicity, we stick to SQLite.
    print("WARNING: Using SQLite mock database for non-SQLite DB_TYPE.")
    return sqlite3.connect(DB_PATH)


def create_tables():
    conn = get_db_connection()
    cursor = conn.cursor()

    # Table for follow-up emails
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS follow_up_emails (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_email TEXT NOT NULL,
            company TEXT,
            score INTEGER,
            subject TEXT,
            body TEXT,
            raw_llm_response TEXT,
            status TEXT DEFAULT 'pending',
            journey_step INTEGER DEFAULT 1,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            sent_at DATETIME,
            hubspot_email_id TEXT,
            approved INTEGER DEFAULT 0,
            scheduled_send DATETIME
        )
    """)

    # Table for payment transactions (Records successful sales)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_email TEXT NOT NULL,
            plan_id TEXT NOT NULL,
            amount_total INTEGER,
            stripe_session_id TEXT UNIQUE NOT NULL,
            stripe_payment_intent_id TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Table for admins (secure login)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Table for upsell offers
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS upsell_offers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slug TEXT UNIQUE NOT NULL,
            title TEXT NOT NULL,
            price_usd INTEGER,
            duration TEXT,
            description TEXT,
            calendly_url TEXT,
            stripe_price_id TEXT UNIQUE NOT NULL,
            is_active BOOLEAN DEFAULT 1
        )
    """)

    # Seed the initial offers if table is empty
    cursor.execute("SELECT COUNT(*) FROM upsell_offers")
    if cursor.fetchone()[0] == 0:
        offers_to_seed = [
            ('free-call', 'Free 15-Minute AI Strategy Call', 0, '15 minutes', 'We review your report live and give you 3 immediate wins.', 'https://calendly.com/yourname/15min', 'price_free_0'),
            ('workshop', '2-Hour AI Manifest Workshop', 500, '2 hours', 'We turn your readiness report into a full AI execution plan — with tools, budget, and 90-day roadmap.', 'https://calendly.com/yourname/2hr-workshop', os.getenv("STRIPE_PRICE_WORKSHOP", 'price_workshop_500')),
            ('sprint', '3-Day Private LLM MVP Sprint', 5000, '3 days', 'We build and deploy your first self-hosted AI use case (e.g. internal chatbot, document QA, or automation agent). Fully on-prem. 3 use cases = $10k.', 'https://calendly.com/yourname/3-day-sprint', os.getenv("STRIPE_PRICE_SPRINT", 'price_sprint_5000'))
        ]
        for offer in offers_to_seed:
            cursor.execute(
                "INSERT INTO upsell_offers (slug, title, price_usd, duration, description, calendly_url, stripe_price_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
                offer
            )

    conn.commit()
    conn.close()

# Function to seed the initial mock admin user (if not exists)
def seed_admin_user():
    import hashlib
    conn = get_db_connection()
    cursor = conn.cursor()

    # Check if admin exists
    cursor.execute("SELECT COUNT(*) FROM admins WHERE username = 'admin'")
    if cursor.fetchone()[0] == 0:
        # Default password is 'admin123'. Hash it for storage.
        default_password = "admin123"
        password_hash = hashlib.sha256(default_password.encode()).hexdigest()
        cursor.execute("INSERT INTO admins (username, password_hash) VALUES (?, ?)", ('admin', password_hash))
        conn.commit()
        print("--- WARNING: Default admin user created (Username: admin, Password: admin123). Change immediately! ---")
    
    conn.close()

# Function for Stripe fulfillment (Database Record)
def record_transaction_in_db(user_email: str, plan_id: str, amount_total: int, payment_intent_id: str, session_id: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Ensure stripe_session_id is unique before insertion
    cursor.execute(
        "INSERT INTO transactions (user_email, plan_id, amount_total, stripe_payment_intent_id, stripe_session_id) VALUES (?, ?, ?, ?, ?)",
        (user_email, plan_id, amount_total, payment_intent_id, session_id)
    )
    conn.commit()
    conn.close()
    

# Ensure tables are created and seeded on import
create_tables()
seed_admin_user()

def get_all_upsell_offers():
    conn = get_db_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM upsell_offers WHERE is_active = 1")
    offers = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return offers
