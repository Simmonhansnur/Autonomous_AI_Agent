"""
Email Tools
Real implementation of SMTP (Gmail) for sending summaries.
"""
import ssl
import smtplib
import logging
from typing import List, Dict, Any
from email.message import EmailMessage

from app.core.config import get_settings

logger = logging.getLogger(__name__)

def send_email(to_addresses: List[str], subject: str, body: str) -> Dict[str, Any]:
    """
    Send an email to a list of participants via Gmail SMTP.
    """
    settings = get_settings()
    sender_email = settings.EMAIL_USER
    sender_password = settings.EMAIL_PASSWORD

    logger.info("📧 Preparing to send email: '%s' to %s", subject, to_addresses)

    if not sender_email or not sender_password:
        return {
            "success": False,
            "error": "EMAIL_USER or EMAIL_PASSWORD is not set in the environment variables."
        }

    # Don't try sending if list is empty
    if not to_addresses:
        return {
            "success": False,
            "error": "No valid recipients provided."
        }

    # Construct the message
    msg = EmailMessage()
    msg.set_content(body)
    msg["Subject"] = subject
    msg["From"] = sender_email
    msg["To"] = ", ".join(to_addresses)

    # Sending via SMTP
    try:
        context = ssl.create_default_context()
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context) as server:
            server.login(sender_email, sender_password)
            server.send_message(msg)
            
        logger.info("✅ 📧 Email sent successfully to %d recipients!", len(to_addresses))
        return {
            "success": True,
            "recipients": to_addresses
        }
        
    except smtplib.SMTPAuthenticationError:
        error_msg = "SMTP Auth Error: The EMAIL_PASSWORD is invalid. Please ensure it is a 16-character Google App Password."
        logger.error(f"❌ {error_msg}")
        return {"success": False, "error": error_msg}
    except Exception as exc:
        error_msg = f"SMTP Failure: {str(exc)}"
        logger.error(f"❌ {error_msg}")
        return {"success": False, "error": error_msg}
