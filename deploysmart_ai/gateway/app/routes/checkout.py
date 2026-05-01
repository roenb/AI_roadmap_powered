from fastapi import APIRouter, HTTPException
import stripe
import os
import logging
from typing import Dict, Any

router = APIRouter(prefix="/api/checkout", tags=["checkout"])
logger = logging.getLogger(__name__)

# CRITICAL: Stripe key loaded from environment
STRIPE_SECRET_KEY = os.getenv("STRIPE_SECRET_KEY")
if STRIPE_SECRET_KEY:
    stripe.api_key = STRIPE_SECRET_KEY
else:
    logger.error("STRIPE_SECRET_KEY environment variable not set. Checkout will fail.")

@router.post("/create-session")
async def create_checkout(payload: Dict[str, Any]):
    """Creates a Stripe Checkout session for a given price ID and user email."""
    if not STRIPE_SECRET_KEY:
        raise HTTPException(status_code=500, detail="Stripe integration is not configured.")

    price_id = payload.get("priceId")
    user_email = payload.get("email")

    if not price_id or not user_email:
        raise HTTPException(status_code=400, detail="priceId and email are required.")

    try:
        session = stripe.checkout.Session.create(
            payment_method_types=["card"],
            line_items=[{"price": price_id, "quantity": 1}],
            mode="payment",
            success_url=os.getenv("BASE_URL", "http://localhost:8002") + "/thanks?session_id={CHECKOUT_SESSION_ID}",
            cancel_url=os.getenv("BASE_URL", "http://localhost:8002") + "/upsell",
            customer_email=user_email,
            client_reference_id=user_email # Tag the user for post-purchase CRM sync
        )
        logger.info(f"Stripe checkout session created for {user_email} with price {price_id}")
        return {"url": session.url}
    except stripe.error.StripeError as e:
        logger.error(f"Stripe API error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Stripe payment failed: {e.user_message}")
    except Exception as e:
        logger.error(f"Unexpected error during checkout: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error during checkout.")
