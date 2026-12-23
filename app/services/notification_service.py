import logging
from flask import current_app
from app.repositories import notification_repo

logger = logging.getLogger("laundryapp.notifications")


def dispatch_order_notification(user_id, order_id, order_code, customer_phone, title, message, include_external=False, conn=None):
    """
    Create an in-app notification and optionally dispatch WhatsApp & Email hooks.
    Uses configurable adapter (`local_mock` logs locally & stores sent_status='sent').
    """
    notification_repo.create_notification(
        user_id=user_id,
        order_id=order_id,
        channel="in_app",
        title=title,
        message=message,
        sent_status="sent",
        conn=conn,
    )

    if include_external:
        adapter = current_app.config.get("NOTIFICATION_ADAPTER", "local_mock")
        # WhatsApp hook
        wa_status = _send_whatsapp_hook(adapter, customer_phone, order_code, title, message)
        notification_repo.create_notification(
            user_id=user_id,
            order_id=order_id,
            channel="whatsapp",
            title=f"[WA] {title}",
            message=f"To {customer_phone}: {message}",
            sent_status=wa_status,
            conn=conn,
        )
        # Email hook
        email_status = _send_email_hook(adapter, order_code, title, message)
        notification_repo.create_notification(
            user_id=user_id,
            order_id=order_id,
            channel="email",
            title=f"[Email] {title}",
            message=message,
            sent_status=email_status,
            conn=conn,
        )


def _send_whatsapp_hook(adapter, phone, order_code, title, message):
    logger.info("WhatsApp notification (%s) -> %s [%s]: %s - %s", adapter, phone, order_code, title, message)
    return "sent"


def _send_email_hook(adapter, order_code, title, message):
    logger.info("Email notification (%s) -> [%s]: %s - %s", adapter, order_code, title, message)
    return "sent"
