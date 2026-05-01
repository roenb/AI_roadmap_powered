class EmailClient:
    def __init__(self):
        self.active = True

    def send_email(self, to_email: str, subject: str, content: str):
        print(f"[SYSTEM] Dispatching neural update to {to_email}: {subject}")
        return {"status": "dispatched"}

# FIX: Instantiate the client so the scheduler can import it
email_client = EmailClient()