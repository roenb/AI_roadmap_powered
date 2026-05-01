from fastapi import APIRouter, HTTPException, Header, Request
from pydantic import BaseModel
from ..services.persistence import db
import os

# import stripe # Uncomment in prod

router = APIRouter()

# stripe.api_key = os.getenv("STRIPE_SECRET_KEY")

class CheckoutRequest(BaseModel):
    price_id: str # e.g., "price_H5ggY..."
    success_url: str
    cancel_url: str
    email: str

@router.post("/create-checkout-session")
def create_checkout_session(req: CheckoutRequest):
    """
    Creates a Stripe Checkout session for the 'Sovereign Membership'.
    """
    try:
        # session = stripe.checkout.Session.create(
        #     payment_method_types=['card'],
        #     line_items=[{'price': req.price_id, 'quantity': 1}],
        #     mode='subscription',
        #     success_url=req.success_url,
        #     cancel_url=req.cancel_url,
        #     customer_email=req.email,
        # )
        # return {"url": session.url}
        
        # Mock Response
        print(f"[Stripe] Creating checkout for {req.email}")
        return {"url": f"{req.success_url}?session_id=mock_stripe_session_123"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/webhook")
async def stripe_webhook(request: Request):
    """
    Handles 'invoice.payment_succeeded' to unlock the user's account.
    """
    payload = await request.body()
    # sig_header = request.headers.get('stripe-signature')
    
    # In prod: Verify signature, parse event.
    # event = stripe.Webhook.construct_event(payload, sig_header, endpoint_secret)
    
    # Mock Logic: Unlock user
    print("[Stripe] Webhook received: Payment Succeeded.")
    # Logic to find user by email and set 'is_premium': True in db
    return {"status": "success"}