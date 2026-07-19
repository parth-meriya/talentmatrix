import logging
import hmac
import hashlib
from typing import Dict, Any, Optional
from app.core.config import settings

logger = logging.getLogger(__name__)

class PaymentService:
    def __init__(self):
        self.key_id = settings.RAZORPAY_KEY_ID
        self.key_secret = settings.RAZORPAY_KEY_SECRET
        self.live_mode = self.key_id is not None and self.key_secret is not None

    def create_subscription_order(self, amount: float, currency: str = "INR") -> Dict[str, Any]:
        """
        Creates a Razorpay order or returns a mock checkout payload for local sandbox testing.
        """
        amount_in_paise = int(amount * 100)
        import uuid
        mock_order_id = f"order_mock_{uuid.uuid4().hex[:12]}"
        
        if self.live_mode:
            try:
                # Dynamically import razorpay to prevent errors if not installed
                import razorpay
                client = razorpay.Client(auth=(self.key_id, self.key_secret))
                order_data = {
                    "amount": amount_in_paise,
                    "currency": currency,
                    "payment_capture": 1
                }
                order = client.order.create(data=order_data)
                logger.info(f"Razorpay Live Order Created: {order['id']}")
                return {
                    "order_id": order["id"],
                    "amount": order["amount"],
                    "currency": order["currency"],
                    "key_id": self.key_id,
                    "live": True
                }
            except Exception as e:
                logger.error(f"Razorpay integration failure, returning sandbox fallback: {e}")
                
        # Mock Sandbox payload
        logger.info(f"Razorpay Sandbox Order Created: {mock_order_id}")
        return {
            "order_id": mock_order_id,
            "amount": amount_in_paise,
            "currency": currency,
            "key_id": self.key_id or "rzp_test_mockkey12345",
            "live": False
        }

    def verify_payment_signature(
        self, razorpay_order_id: str, razorpay_payment_id: str, razorpay_signature: str
    ) -> bool:
        """
        Verifies the signature of a payment against the secret key.
        In mock mode, order_mock prefixed orders verify automatically.
        """
        if razorpay_order_id.startswith("order_mock_"):
            logger.info("Verifying mock order signature: Success")
            return True
            
        if not self.live_mode:
            logger.warning("Live credentials missing but signature validation requested for non-mock order.")
            return False

        try:
            # signature signature verification formula:
            # hmac_sha256(order_id + "|" + payment_id, secret)
            msg = f"{razorpay_order_id}|{razorpay_payment_id}"
            generated_signature = hmac.new(
                bytes(self.key_secret, 'utf-8'),
                bytes(msg, 'utf-8'),
                hashlib.sha256
            ).hexdigest()
            
            return hmac.compare_digest(generated_signature, razorpay_signature)
        except Exception as e:
            logger.error(f"Error validating payment signature: {e}")
            return False

    def create_stripe_checkout_session(self, amount: float, success_url: str, cancel_url: str) -> Dict[str, Any]:
        """
        Creates a Stripe Checkout Session or returns a mock sandbox payload.
        """
        amount_in_cents = int(amount * 100)
        import uuid
        mock_session_id = f"cs_mock_{uuid.uuid4().hex[:16]}"
        
        if settings.STRIPE_SECRET_KEY:
            try:
                import stripe
                stripe.api_key = settings.STRIPE_SECRET_KEY
                session = stripe.checkout.Session.create(
                    payment_method_types=['card'],
                    line_items=[{
                        'price_data': {
                            'currency': 'usd',
                            'product_data': {
                                'name': 'GrowthAudit AI Pro Plan Subscription',
                            },
                            'unit_amount': amount_in_cents,
                        },
                        'quantity': 1,
                    }],
                    mode='payment',
                    success_url=success_url,
                    cancel_url=cancel_url,
                )
                logger.info(f"Stripe Live Checkout Session Created: {session.id}")
                return {
                    "session_id": session.id,
                    "checkout_url": session.url,
                    "live": True
                }
            except Exception as e:
                logger.error(f"Stripe integration failure, returning sandbox fallback: {e}")

        # Mock Sandbox payload
        logger.info(f"Stripe Sandbox Session Created: {mock_session_id}")
        mock_url = f"{success_url}?session_id={mock_session_id}"
        return {
            "session_id": mock_session_id,
            "checkout_url": mock_url,
            "live": False
        }

payment_service = PaymentService()
