import logging
import httpx
from typing import Dict, Any, Optional, List

logger = logging.getLogger(__name__)

class NotificationService:
    def __init__(self):
        self.in_app_notifications: List[Dict[str, Any]] = []

    async def send_email(self, recipient: str, subject: str, body: str) -> bool:
        """
        Sends an email. In local mode, we log to stdout to keep it lightweight.
        """
        logger.info(f"Sending email notification to: {recipient}")
        logger.info(f"Subject: {subject}")
        logger.info(f"Body snippet: {body[:100]}...")
        # Simulate successful SMTP send
        return True

    def create_in_app_notification(self, user_id: int, message: str, type_: str = "info") -> Dict[str, Any]:
        """
        Adds a notification log in memory for dashboard display.
        """
        import datetime
        notification = {
            "id": len(self.in_app_notifications) + 1,
            "user_id": user_id,
            "message": message,
            "type": type_,
            "timestamp": datetime.datetime.now().isoformat(),
            "unread": True
        }
        self.in_app_notifications.append(notification)
        logger.info(f"Created in-app notification: {message}")
        return notification

    async def trigger_webhook(self, url: str, event: str, payload: Dict[str, Any]) -> bool:
        """
        Triggers an external webhook via POST request.
        """
        logger.info(f"Triggering Webhook: {event} -> {url}")
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.post(
                    url,
                    json={"event": event, "data": payload},
                    headers={"Content-Type": "application/json"}
                )
                if response.status_code in [200, 201, 202]:
                    logger.info("Webhook triggered successfully.")
                    return True
                else:
                    logger.warning(f"Webhook responded with code: {response.status_code}")
                    return False
        except Exception as e:
            logger.error(f"Error triggering webhook to {url}: {e}")
            return False

notification_service = NotificationService()
