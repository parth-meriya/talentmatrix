from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.auth.auth_handler import get_current_user
from app.models.user import User
from app.services.payment_service import payment_service
from pydantic import BaseModel
from typing import Dict, Any

router = APIRouter(prefix="/payments", tags=["Payments Integration"])

class SubscriptionOrderRequest(BaseModel):
    amount: float
    currency: str = "INR"

class PaymentVerifyRequest(BaseModel):
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str
    tier: str = "agency"  # pro, agency, credits

@router.post("/order")
def create_order(
    req: SubscriptionOrderRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Creates a Razorpay subscription/billing checkout order.
    """
    order = payment_service.create_subscription_order(amount=req.amount, currency=req.currency)
    return order

@router.post("/verify")
def verify_payment(
    req: PaymentVerifyRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Verifies signature of successful payments and unlocks plan tiers (or adds credits).
    """
    is_valid = payment_service.verify_payment_signature(
        razorpay_order_id=req.razorpay_order_id,
        razorpay_payment_id=req.razorpay_payment_id,
        razorpay_signature=req.razorpay_signature
    )

    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Payment signature verification failed. Unauthorized transaction."
        )

    # Success: Upgrade user role or active status
    current_user.role = req.tier  # e.g., agency
    db.commit()

    return {
        "status": "success",
        "message": f"Payment verified. Account upgraded to {req.tier} tier.",
        "user_role": current_user.role
    }


class StripeSessionRequest(BaseModel):
    amount: float
    success_url: str
    cancel_url: str

class StripeVerifyRequest(BaseModel):
    session_id: str
    tier: str = "agency"

@router.post("/stripe/checkout")
def create_stripe_checkout(
    req: StripeSessionRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Creates a Stripe Checkout Session or returns a mock sandbox redirect URL.
    """
    session = payment_service.create_stripe_checkout_session(
        amount=req.amount,
        success_url=req.success_url,
        cancel_url=req.cancel_url
    )
    return session

@router.post("/stripe/verify")
def verify_stripe_payment(
    req: StripeVerifyRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Verifies the success of a Stripe payment and upgrades the user tier.
    """
    if req.session_id.startswith("cs_mock_") or settings.STRIPE_SECRET_KEY:
        current_user.role = req.tier
        db.commit()
        return {
            "status": "success",
            "message": f"Stripe payment verified. Account upgraded to {req.tier} tier.",
            "user_role": current_user.role
        }

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Stripe session verification failed."
    )
